from __future__ import annotations

from pathlib import Path


def extract_evidence_excerpt(path: Path, query_hint: str, max_chars: int = 600) -> str:
    if path.suffix.lower() in {".txt", ".md", ".log"}:
        try:
            txt = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
        if not txt:
            return ""
        low = txt.lower()
        key = query_hint.lower().split()[0] if query_hint.strip() else ""
        idx = low.find(key) if key else -1
        if idx < 0:
            return txt[:max_chars]
        start = max(0, idx - 120)
        return txt[start : start + max_chars]

    # Placeholder for PDF/DOCX parser wiring in a minimal demo.
    return f"[L2 parser placeholder] Deep parse for {path.name} is configured but not available in this minimal runtime."
