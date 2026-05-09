# Architecture

## Pipeline

1. Librarian converts natural language query to `QueryPlan`.
2. L0 filters candidate files by metadata.
3. L1 runs native AiSAQ retrieval over flash index artifacts.
4. L2 parses top-ranked files for evidence snippets.
5. Controller returns ranked paths, snippets, warnings, and per-tier metrics.

## Runtime topology

- **Windows host**
  - Ollama API
  - Repo workspace and audit artifacts
- **WSL Ubuntu**
  - `aisaq-diskann` native binaries
  - Python runtime used for index/query scripts

## Data contracts

- `QueryPlan`: intent, L0 filters, L1 query text/threshold, L2 requirements.
- `SearchHit`: path, score, tier, layers, snippet, reasoning.
- `AskResponse`: query plan + ranked hits + response stats.

## Native AiSAQ integration details

- Index build:
  - invokes `build_disk_index --use_aisaq`
  - writes DiskANN-compatible float bin `[npts][dim][data...]`
  - emits mapping metadata (`row_to_path`) for evidence reconstruction
- Query:
  - invokes `search_disk_index`
  - parses native result binaries (`*_idx_uint32.bin`, `*_dists_float.bin`)
  - maps vector ids back to filesystem paths

## Tiny dataset safeguards

Small demo corpora can trigger AiSAQ edge cases. The integration includes:

- pre-build cleanup of stale index artifacts
- safer tiny-dataset build defaults (no rearrange/entry-point forcing)
- search retry path when strict AiSAQ tiny-index mode fails
