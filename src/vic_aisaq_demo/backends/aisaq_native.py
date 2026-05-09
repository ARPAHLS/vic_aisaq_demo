from __future__ import annotations

import json
import os
import struct
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass
class AiSAQBuildConfig:
    metric: str = "l2"
    R: int = 64
    L: int = 125
    B: int = 1
    M: int = 128
    QD: int = 32
    inline_pq: int = -1
    rearrange: bool = True
    num_entry_points: int = 64


class AiSAQNativeBackend:
    def __init__(self, aisaq_root: Path, index_prefix: Path):
        self.aisaq_root = aisaq_root
        self.index_prefix = index_prefix

    @property
    def build_exe(self) -> Path:
        return self.aisaq_root / "build" / "apps" / "build_disk_index"

    @property
    def search_exe(self) -> Path:
        return self.aisaq_root / "build" / "apps" / "search_disk_index"

    def build_index(self, vectors_bin: Path, cfg: AiSAQBuildConfig) -> None:
        # DiskANN bin header: [num_points][dimension] (uint32).
        with vectors_bin.open("rb") as f:
            hdr = f.read(8)
        if len(hdr) != 8:
            raise ValueError(f"Invalid vectors file header: {vectors_bin}")
        num_points, _dim = struct.unpack("<II", hdr)
        if num_points == 0:
            raise ValueError("No vectors available for index build")

        # Remove stale partial artifacts from previous failed builds.
        stem = self.index_prefix.name
        parent = self.index_prefix.parent
        for p in parent.glob(f"{stem}*"):
            if p.is_file():
                p.unlink()

        # AiSAQ can be unstable on tiny datasets when forcing entry points/rearrangement.
        use_safe_tiny_mode = num_points < 100
        effective_entry_points = min(cfg.num_entry_points, max(1, int(num_points)))
        effective_inline_pq = 0 if use_safe_tiny_mode else cfg.inline_pq

        cmd = [
            str(self.build_exe),
            "--data_type",
            "float",
            "--dist_fn",
            cfg.metric,
            "--data_path",
            str(vectors_bin),
            "--index_path_prefix",
            str(self.index_prefix),
            "-R",
            str(cfg.R),
            "-L",
            str(cfg.L),
            "-B",
            str(cfg.B),
            "-M",
            str(cfg.M),
            "--QD",
            str(cfg.QD),
            "--use_aisaq",
            "--inline_pq",
            str(effective_inline_pq),
        ]
        if not use_safe_tiny_mode:
            cmd.extend(["--num_entry_points", str(effective_entry_points)])
        if cfg.rearrange and not use_safe_tiny_mode:
            cmd.append("--rearrange")
        subprocess.run(cmd, check=True)

    def search_topk(
        self,
        query_bin: Path,
        gt_bin: Path,
        out_prefix: Path,
        top_k: int = 10,
        vector_beamwidth: int = 2,
        pq_cache_size: str = "0.012G",
    ) -> list[dict]:
        cmd = [
            str(self.search_exe),
            "--data_type",
            "float",
            "--dist_fn",
            "l2",
            "--index_path_prefix",
            str(self.index_prefix),
            "--query_file",
            str(query_bin),
            "--gt_file",
            str(gt_bin),
            "--result_path",
            str(out_prefix),
            "-K",
            str(top_k),
            "-W",
            "4",
            "-L",
            "80",
            "100",
            "150",
            "--use_aisaq",
            "-V",
            str(vector_beamwidth),
            "--pq_cache_size",
            pq_cache_size,
        ]
        first = subprocess.run(cmd, capture_output=True, text=True)
        if first.returncode != 0:
            combined = (first.stdout or "") + "\n" + (first.stderr or "")
            # Tiny index edge case in AiSAQ mode: retry in non-AiSAQ mode.
            if "failed to detect PQ vectors file block size" in combined:
                retry_cmd = [
                    str(self.search_exe),
                    "--data_type",
                    "float",
                    "--dist_fn",
                    "l2",
                    "--index_path_prefix",
                    str(self.index_prefix),
                    "--query_file",
                    str(query_bin),
                    "--gt_file",
                    str(gt_bin),
                    "--result_path",
                    str(out_prefix),
                    "-K",
                    str(top_k),
                    "-W",
                    "4",
                    "-L",
                    "80",
                    "100",
                    "150",
                ]
                second = subprocess.run(retry_cmd, capture_output=True, text=True)
                if second.returncode != 0:
                    raise subprocess.CalledProcessError(second.returncode, retry_cmd, output=second.stdout, stderr=second.stderr)
            else:
                raise subprocess.CalledProcessError(first.returncode, cmd, output=first.stdout, stderr=first.stderr)

        # For demo reliability, parse optional sidecar json if available.
        sidecar = out_prefix.with_suffix(".json")
        if sidecar.exists():
            return json.loads(sidecar.read_text(encoding="utf-8"))
        return self._read_native_results(out_prefix, top_k=top_k)

    def _read_native_results(self, out_prefix: Path, top_k: int) -> list[dict]:
        # DiskANN search outputs: <prefix>_<L>_idx_uint32.bin and _dists_float.bin.
        idx_candidates = sorted(out_prefix.parent.glob(f"{out_prefix.name}_*_idx_uint32.bin"))
        dist_candidates = sorted(out_prefix.parent.glob(f"{out_prefix.name}_*_dists_float.bin"))
        if not idx_candidates or not dist_candidates:
            return []

        idx_file = idx_candidates[-1]
        dist_file = dist_candidates[-1]

        with idx_file.open("rb") as f:
            h = f.read(8)
            if len(h) != 8:
                return []
            nq, k = struct.unpack("<II", h)
            if nq < 1 or k < 1:
                return []
            idx_raw = f.read(4 * k)
            ids = list(struct.unpack(f"<{k}I", idx_raw))

        with dist_file.open("rb") as f:
            h = f.read(8)
            if len(h) != 8:
                return []
            nq2, k2 = struct.unpack("<II", h)
            if nq2 < 1 or k2 < 1:
                return []
            dist_raw = f.read(4 * k2)
            dists = list(struct.unpack(f"<{k2}f", dist_raw))

        out: list[dict] = []
        for rid, dist in zip(ids[:top_k], dists[:top_k], strict=False):
            out.append({"id": int(rid), "distance": float(dist)})
        return out

    def index_size_mb(self) -> float:
        prefix_parent = self.index_prefix.parent
        if not prefix_parent.exists():
            return 0.0
        total = 0
        stem = self.index_prefix.name
        for p in prefix_parent.glob(f"{stem}*"):
            if p.is_file():
                total += p.stat().st_size
        return round(total / (1024 * 1024), 3)


def write_fvecs(path: Path, vectors: list[list[float]]) -> None:
    """
    Write DiskANN-style float binary:
    [uint32 num_points][uint32 dim][float32 * (num_points*dim)].
    """
    if not vectors:
        raise ValueError("vectors must not be empty")
    dim = len(vectors[0])
    if dim == 0:
        raise ValueError("vector dimension must be > 0")
    for v in vectors:
        if len(v) != dim:
            raise ValueError("all vectors must have the same dimension")

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as f:
        f.write(struct.pack("<I", len(vectors)))
        f.write(struct.pack("<I", dim))
        for vec in vectors:
            f.write(struct.pack(f"<{dim}f", *vec))


def write_dummy_gt(path: Path, nq: int, k: int) -> None:
    # DiskANN truthset format:
    # [uint32 nqueries][uint32 ngt][uint32 ids... optionally float dists...].
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as f:
        f.write(struct.pack("<I", nq))
        f.write(struct.pack("<I", k))
        for _q in range(nq):
            for i in range(k):
                f.write(struct.pack("<I", i))


def embed_text_ollama(text: str) -> list[float]:
    import urllib.request

    base = os.environ.get("VIC_OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    model = os.environ.get("VIC_OLLAMA_EMBED_MODEL", "embeddinggemma")
    payload = json.dumps({"model": model, "prompt": text}).encode("utf-8")
    req = urllib.request.Request(
        base.rstrip("/") + "/api/embeddings",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    return list(body["embedding"])
