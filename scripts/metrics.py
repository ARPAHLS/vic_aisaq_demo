#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser(description="Print latest benchmark metrics")
    ap.add_argument("--bench-json", default="docs/benchmarks.json")
    args = ap.parse_args()
    p = Path(args.bench_json)
    if not p.exists():
        print(f"Metrics file not found: {p}")
        return 1
    data = json.loads(p.read_text(encoding="utf-8"))
    for name, row in data.items():
        print(
            f"{name}: latency={row.get('avg_latency_ms')}ms "
            f"dram_est={row.get('dram_estimate_mb')}MB total={row.get('total_ms')}ms"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
