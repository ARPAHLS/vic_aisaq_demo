#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from vic_aisaq_demo.backends.aisaq_native import AiSAQBuildConfig, AiSAQNativeBackend, embed_text_ollama, write_fvecs


def _read_text(path: Path, max_chars: int = 1500) -> str:
    if path.suffix.lower() not in {".txt", ".md", ".log", ".csv"}:
        return path.name
    try:
        return path.read_text(encoding="utf-8", errors="replace")[:max_chars]
    except OSError:
        return path.name


def main() -> int:
    ap = argparse.ArgumentParser(description="Build AiSAQ native index from local files.")
    ap.add_argument("--root", required=True, help="Data root with files")
    ap.add_argument("--aisaq-root", required=True, help="Path to aisaq-diskann repo root")
    ap.add_argument("--index-dir", required=True, help="Output index directory")
    ap.add_argument("--index-prefix", default="vic_aisaq", help="Index file prefix")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    index_dir = Path(args.index_dir).resolve()
    index_dir.mkdir(parents=True, exist_ok=True)
    index_prefix = index_dir / args.index_prefix

    files = [p for p in root.rglob("*") if p.is_file()]
    vectors: list[list[float]] = []
    row_to_path: dict[int, str] = {}
    for i, p in enumerate(files):
        vec = embed_text_ollama(_read_text(p))
        vectors.append(vec)
        row_to_path[i] = str(p.resolve())

    vectors_bin = index_dir / "vectors.fvecs"
    write_fvecs(vectors_bin, vectors)
    (index_dir / "mapping.json").write_text(
        json.dumps({"row_to_path": row_to_path, "count": len(files)}, indent=2),
        encoding="utf-8",
    )

    backend = AiSAQNativeBackend(aisaq_root=Path(args.aisaq_root).resolve(), index_prefix=index_prefix)
    backend.build_index(vectors_bin, AiSAQBuildConfig())

    print(f"Built AiSAQ index at: {index_prefix}")
    print(f"Mapped rows: {len(files)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
