#!/usr/bin/env python3
from __future__ import annotations

import subprocess
import sys


def run(query: str, aisaq_root: str) -> None:
    cmd = [
        sys.executable,
        "scripts/run_query.py",
        query,
        "--aisaq-root",
        aisaq_root,
    ]
    subprocess.run(cmd, check=True)
    print()


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python scripts/demo_session.py <aisaq-root>")
        return 1
    aisaq_root = sys.argv[1]
    run("Find the Q3 2025 contract that mentions penalty clauses", aisaq_root)
    run("What are the blood pressure trends in the 2024 medical reports?", aisaq_root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
