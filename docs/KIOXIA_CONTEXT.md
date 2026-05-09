# KIOXIA Context

This demo includes KIOXIA AiSAQ because it is a relevant open implementation of flash-oriented ANN retrieval:

- Build: `--use_aisaq` through native `build_disk_index`
- Search: native `search_disk_index` with AiSAQ parameters and native result artifacts
- Native binaries are built from `kioxia-jp/aisaq-diskann` in WSL Ubuntu

Why this matters in the research logic of this repository:

- It allows testing a realistic low-DRAM vector retrieval layer in a tiered pipeline.
- It provides a concrete L1 backend for VIC-style planning, filtering, and evidence extraction.
- It helps evaluate storage-aware trade-offs (latency, memory envelope, and retrieval quality) in one reproducible workflow.

## Current implementation state

- Verified native index creation and native query execution path.
- Verified auditable benchmark and dataset-manifest outputs.
- Added tiny-corpus safeguards to keep the demo stable on small sample data while preserving native AiSAQ invocation.
