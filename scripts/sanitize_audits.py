#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
from pathlib import Path


def _sanitize_text(content: str, repo_root: Path) -> str:
    out = content

    # Normalize separators for replacement patterns.
    repo_posix = repo_root.as_posix()
    repo_win = str(repo_root)

    # Replace absolute repo paths with portable token.
    out = out.replace(repo_posix, "<repo-root>")
    out = out.replace(repo_win, "<repo-root>")

    # Replace WSL user-home absolute path prefixes.
    out = re.sub(r"/home/[^/\s]+/aisaq-diskann", "<aisaq-root>", out)
    out = re.sub(r"\\\\wsl\.localhost\\[^\\\s]+\\home\\[^\\\s]+\\aisaq-diskann", "<aisaq-root>", out)

    # Replace Windows user home prefixes where they leak in logs.
    out = re.sub(r"[A-Za-z]:\\Users\\[^\\\s]+", "<user-home>", out)

    return out


def sanitize_file(path: Path, repo_root: Path, out_dir: Path) -> Path:
    raw = path.read_text(encoding="utf-8", errors="replace")
    sanitized = _sanitize_text(raw, repo_root=repo_root)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / path.name
    out_path.write_text(sanitized, encoding="utf-8")
    return out_path


def main() -> int:
    ap = argparse.ArgumentParser(description="Sanitize audit/log files for external sharing.")
    ap.add_argument("--input-dir", default="audits", help="Directory containing raw audit logs")
    ap.add_argument("--output-dir", default="audits/sanitized", help="Directory for sanitized copies")
    ap.add_argument(
        "--glob",
        default="*.log",
        help="Glob pattern inside input dir (example: '*.log' or '*.*')",
    )
    args = ap.parse_args()

    repo_root = Path.cwd().resolve()
    input_dir = Path(args.input_dir).resolve()
    out_dir = Path(args.output_dir).resolve()

    if not input_dir.exists():
        print(f"Input directory does not exist: {input_dir}")
        return 1

    files = sorted(input_dir.glob(args.glob))
    if not files:
        print(f"No files matched pattern '{args.glob}' under {input_dir}")
        return 0

    written = []
    for f in files:
        if not f.is_file():
            continue
        out = sanitize_file(f, repo_root=repo_root, out_dir=out_dir)
        written.append(out)

    print(f"Sanitized {len(written)} file(s) into: {out_dir}")
    for w in written:
        print(f"- {w}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
