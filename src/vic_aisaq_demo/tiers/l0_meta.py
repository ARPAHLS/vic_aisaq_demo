from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from vic_aisaq_demo.schemas import L0Filters


@dataclass
class FileRecord:
    path: Path
    size: int
    mtime: datetime


def scan_files(root: Path) -> list[FileRecord]:
    out: list[FileRecord] = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        st = p.stat()
        out.append(FileRecord(path=p, size=st.st_size, mtime=datetime.fromtimestamp(st.st_mtime)))
    return out


def apply_l0_filters(records: list[FileRecord], filters: L0Filters | None) -> list[FileRecord]:
    if filters is None:
        return records
    ext_set = {e.lower() if e.startswith(".") else f".{e.lower()}" for e in (filters.extensions or [])}
    out: list[FileRecord] = []
    for rec in records:
        if ext_set and rec.path.suffix.lower() not in ext_set:
            continue
        if filters.min_size is not None and rec.size < filters.min_size:
            continue
        if filters.max_size is not None and rec.size > filters.max_size:
            continue
        out.append(rec)
    return out
