#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vic_aisaq_demo.controller.pipeline import ask


def main() -> int:
    ap = argparse.ArgumentParser(description="Run single VIC+AiSAQ query.")
    ap.add_argument("query", help="Natural language question")
    ap.add_argument("--root", default="data/sample_drive")
    ap.add_argument("--aisaq-root", required=True)
    ap.add_argument("--index-dir", default="data/aisaq_index")
    ap.add_argument("--index-prefix", default="vic_aisaq")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    index_dir = Path(args.index_dir).resolve()
    resp = ask(
        args.query,
        warehouse_root=root,
        aisaq_root=Path(args.aisaq_root).resolve(),
        index_prefix=index_dir / args.index_prefix,
        mapping_path=index_dir / "mapping.json",
        work_dir=index_dir / "query_work",
    )

    print("=" * 70)
    print(f"QUERY: {args.query}")
    print("=" * 70)
    print(resp.answer_summary)
    for w in resp.warnings:
        print(f"Warning: {w}")
    print()
    for i, hit in enumerate(resp.hits[:3], 1):
        print(f"{i}. {hit.path}")
        print(f"   score={hit.score:.3f} tier={hit.tier} layers={','.join(hit.layers)}")
        if hit.excerpt:
            print(f"   snippet={hit.excerpt[:220].replace(chr(10), ' ')}...")
    print()
    print(
        "metrics:"
        f" l0={resp.stats.l0_candidates},"
        f" l1={resp.stats.l1_candidates},"
        f" l2={resp.stats.l2_files_parsed},"
        f" latency_ms={resp.stats.latency_ms},"
        f" index_size_mb={resp.stats.index_size_mb},"
        f" dram_est_mb={resp.stats.index_dram_estimate_mb}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
