# Runtime Assumptions

## Preferred deployment for this demo

- Host OS: Windows 10/11
- WSL distro: Ubuntu
- AiSAQ binaries: built in WSL from `kioxia-jp/aisaq-diskann` (`aisaq_release`)
- Ollama: running on Windows host with reachable API from WSL

## Required services and models

- Ollama endpoint reachable from WSL (typically host gateway URL)
- `embeddinggemma` available for embeddings
- `qwen2.5:0.5b` available for planner
- pull models as needed with `ollama pull <model>`

## Required env vars at query/index time

```bash
VIC_OLLAMA_BASE_URL=http://<reachable-host-ip>:11434
VIC_OLLAMA_EMBED_MODEL=embeddinggemma
VIC_OLLAMA_MODEL=qwen2.5:0.5b
VIC_PRIVACY_MODE=cloud_reasoning_ok
```

## How Ollama is used in this demo

- **Planner model** (`VIC_OLLAMA_MODEL`): used by the Librarian stage to create a retrieval plan from user intent.
- **Embedding model** (`VIC_OLLAMA_EMBED_MODEL`): used to embed corpus chunks and query text for L1 ANN retrieval.
- **Base URL** (`VIC_OLLAMA_BASE_URL`): shared endpoint for both planner and embedding calls.

In short: planner decides *how to search*; embeddings decide *what is semantically close*.

## Model selection guide

### Recommended baseline profile

- Planner: `qwen2.5:0.5b`
- Embeddings: `embeddinggemma`
- Why: reliable local behavior with low resource demand during demo runs.

### When to choose different models

- Prefer a **smaller planner model** when latency and RAM budget matter most.
- Prefer a **stronger planner model** when query intent is complex or ambiguous.
- Keep embeddings **consistent between index build and query**; changing embedding model requires rebuilding the index.
- For multilingual or domain-specific corpora, test an embedding model tuned for that domain and compare recall.

### Suggested operating profiles

- **Fast demo profile**: very small planner + lightweight embedding model.
- **Balanced profile**: `qwen2.5:0.5b` + `embeddinggemma`.
- **Quality-first profile**: larger planner model (if host resources allow) + a tested embedding model.

## Switching models safely

1. Pull the target models:

```bash
ollama pull qwen2.5:0.5b
ollama pull embeddinggemma
```

2. Set environment variables:

```bash
export VIC_OLLAMA_MODEL="qwen2.5:0.5b"
export VIC_OLLAMA_EMBED_MODEL="embeddinggemma"
```

3. Rebuild index whenever embedding model changes:

```bash
python3 scripts/build_aisaq_index.py --root data/sample_drive --aisaq-root /home/$USER/aisaq-diskann --index-dir data/aisaq_index
```

4. Run query and benchmark again for apples-to-apples comparison.

## Windows host networking note

If WSL cannot reach Ollama on port `11434`:

- run Ollama with `OLLAMA_HOST=0.0.0.0:11434`
- ensure inbound firewall rule allows TCP/11434

Quick check from WSL:

```bash
curl -sS "$VIC_OLLAMA_BASE_URL/api/tags"
```

## Fallback behavior

If native AiSAQ query path is unavailable at runtime, controller falls back to deterministic L0/L2 ranking so the pipeline remains demonstrable with warnings attached.

## Common model/runtime issues

- **Planner timeout or refusal**: verify `VIC_OLLAMA_BASE_URL` and Ollama process status.
- **Model not found**: run `ollama pull <model>` and re-check `/api/tags`.
- **Weak relevance after model swap**: confirm index was rebuilt after embedding model change.
