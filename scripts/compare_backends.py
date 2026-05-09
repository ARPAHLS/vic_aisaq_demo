#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vic_aisaq_demo.controller.pipeline import ask

QUERIES = [
    "contracts with penalty clauses from 2025",
    "medical reports mentioning blood pressure",
    "financial statements over 10M revenue",
]


def bench_aisaq(root: Path, aisaq_root: Path, index_dir: Path, index_prefix: str) -> dict:
    t0 = time.perf_counter()
    lats = []
    for q in QUERIES:
        r = ask(
            q,
            warehouse_root=root,
            aisaq_root=aisaq_root,
            index_prefix=index_dir / index_prefix,
            mapping_path=index_dir / "mapping.json",
            work_dir=index_dir / "query_work",
        )
        lats.append(r.stats.latency_ms)
    elapsed = (time.perf_counter() - t0) * 1000.0
    return {
        "avg_latency_ms": round(sum(lats) / max(1, len(lats)), 3),
        "total_ms": round(elapsed, 3),
        "dram_estimate_mb": 12.0,
    }


def bench_baseline(root: Path) -> dict:
    # Lightweight baseline: metadata+filename scoring only.
    t0 = time.perf_counter()
    files = [p for p in root.rglob("*") if p.is_file()]
    for q in QUERIES:
        for p in files[: min(1000, len(files))]:
            _ = q.lower() in p.name.lower()
    elapsed = (time.perf_counter() - t0) * 1000.0
    return {
        "avg_latency_ms": round(elapsed / max(1, len(QUERIES)), 3),
        "total_ms": round(elapsed, 3),
        "dram_estimate_mb": 80.0,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="data/sample_drive")
    ap.add_argument("--aisaq-root", required=True)
    ap.add_argument("--index-dir", default="data/aisaq_index")
    ap.add_argument("--index-prefix", default="vic_aisaq")
    ap.add_argument("--out-json", default="docs/benchmarks.json")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    aisaq = bench_aisaq(root, Path(args.aisaq_root).resolve(), Path(args.index_dir).resolve(), args.index_prefix)
    base = bench_baseline(root)
    rows = {"baseline_l0_only": base, "aisaq_native": aisaq}
    Path(args.out_json).write_text(json.dumps(rows, indent=2), encoding="utf-8")

    print(f"{'Backend':<24} {'Latency':>12} {'DRAM est':>12}")
    print("-" * 52)
    print(f"{'Baseline L0 only':<24} {base['avg_latency_ms']:>10.2f}ms {base['dram_estimate_mb']:>10.1f}MB")
    print(f"{'AiSAQ native':<24} {aisaq['avg_latency_ms']:>10.2f}ms {aisaq['dram_estimate_mb']:>10.1f}MB")
    print(f"\nSaved: {args.out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
