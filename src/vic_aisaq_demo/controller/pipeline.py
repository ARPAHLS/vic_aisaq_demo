from __future__ import annotations

import json
import os
import time
from pathlib import Path

from vic_aisaq_demo.backends.aisaq_native import (
    AiSAQNativeBackend,
    embed_text_ollama,
    write_dummy_gt,
    write_fvecs,
)
from vic_aisaq_demo.librarian.ollama_planner import plan_query
from vic_aisaq_demo.schemas import AskResponse, ResponseStats, SearchHit
from vic_aisaq_demo.tiers.l0_meta import apply_l0_filters, scan_files
from vic_aisaq_demo.tiers.l2_skills import extract_evidence_excerpt


def _keyword_score(path: Path, query: str) -> float:
    name = path.name.lower()
    words = [w.strip().lower() for w in query.split() if w.strip()]
    if not words:
        return 0.0
    hit = sum(1 for w in words if w in name)
    return hit / max(1, len(words))


def ask(
    query: str,
    *,
    warehouse_root: Path,
    aisaq_root: Path,
    index_prefix: Path,
    mapping_path: Path,
    work_dir: Path,
) -> AskResponse:
    t0 = time.perf_counter()
    warnings: list[str] = []

    privacy_mode = os.environ.get("VIC_PRIVACY_MODE", "local_only")
    qp = plan_query(query, privacy_mode=privacy_mode)
    all_files = scan_files(warehouse_root)
    l0 = apply_l0_filters(all_files, qp.l0_filters)

    backend = AiSAQNativeBackend(aisaq_root=aisaq_root, index_prefix=index_prefix)
    mapping = json.loads(mapping_path.read_text(encoding="utf-8")) if mapping_path.exists() else {}
    id_to_path = {int(k): v for k, v in mapping.get("row_to_path", {}).items()}

    l1_rows: list[dict] = []
    try:
        qvec = embed_text_ollama(qp.l1_query_text)
        qbin = work_dir / "query.fvecs"
        gtbin = work_dir / "dummy.gt"
        out = work_dir / "search_result"
        write_fvecs(qbin, [qvec])
        write_dummy_gt(gtbin, nq=1, k=max(qp.l2_top_k, 10))
        l1_rows = backend.search_topk(qbin, gtbin, out, top_k=max(qp.l2_top_k, 10))
    except Exception as exc:
        warnings.append(f"AiSAQ query path unavailable; fallback ranking used ({exc}).")

    hits: list[SearchHit] = []
    if l1_rows:
        for row in l1_rows:
            rid = int(row.get("id", -1))
            path_str = id_to_path.get(rid)
            if not path_str:
                continue
            p = Path(path_str)
            if p not in [r.path for r in l0]:
                continue
            dist = float(row.get("distance", 999.0))
            score = 1.0 / (1.0 + dist)
            if score < qp.l1_threshold:
                continue
            hits.append(
                SearchHit(
                    path=str(p),
                    score=score,
                    tier="L1",
                    layers=["L0", "L1"],
                    excerpt="",
                    metadata={"distance": dist},
                    reasoning="L1 flash ANN hit via native AiSAQ search.",
                )
            )
    if not hits:
        # Deterministic fallback for local development or mapping edge-cases.
        if l1_rows:
            warnings.append("L1 rows returned but no resolvable hits; using L0 ranking fallback.")
        for rec in l0:
            s = _keyword_score(rec.path, query)
            if s <= 0:
                continue
            hits.append(
                SearchHit(
                    path=str(rec.path),
                    score=s,
                    tier="L0",
                    layers=["L0"],
                    excerpt="",
                    metadata={},
                    reasoning="L0 metadata/name ranking fallback.",
                )
            )

    hits.sort(key=lambda h: -h.score)
    hits = hits[: max(1, qp.l2_top_k)]

    l2_count = 0
    if qp.requires_l2:
        for h in hits:
            ex = extract_evidence_excerpt(Path(h.path), query)
            if ex:
                h.excerpt = ex
                h.tier = "L2"
                h.layers = ["L0", "L1", "L2"] if "L1" in h.layers else ["L0", "L2"]
                h.reasoning = "L2 deep-read evidence extraction over top-ranked candidate."
                l2_count += 1

    elapsed = (time.perf_counter() - t0) * 1000.0
    stats = ResponseStats(
        pipeline="tiered",
        latency_ms=round(elapsed, 3),
        l0_candidates=len(l0),
        l1_candidates=len(l1_rows),
        l2_files_parsed=l2_count,
        index_size_mb=backend.index_size_mb(),
        index_dram_estimate_mb=12.0,
    )
    summary = (
        f"Tiered retrieval done. L0={len(l0)} candidates, "
        f"L1={len(l1_rows)} ANN rows, L2={l2_count} deep parses."
    )
    return AskResponse(
        query_plan=qp,
        hits=hits,
        answer_summary=summary,
        warnings=warnings,
        stats=stats,
    )
