# Benchmarks

Run benchmark from WSL runtime:

```bash
python3 scripts/compare_backends.py --aisaq-root /home/$USER/aisaq-diskann --out-json docs/benchmarks.json
```

Artifacts:

- terminal output table
- `docs/benchmarks.json`
- optional `audits/demo_bench_*.log` via `tee`

## Latest observed demo numbers

- Baseline L0-only: ~39 ms, DRAM estimate 80 MB
- AiSAQ native: ~2179 ms, DRAM estimate 12 MB

These numbers are from a tiny synthetic corpus and are meant to show the architectural trade-off:

- higher latency in native flash ANN mode
- much lower DRAM envelope

## Measurement notes

- Keep dataset, models, and query list fixed between runs.
- Ensure Ollama endpoint and model cache are warm before timed runs.
- Record the exact `VIC_OLLAMA_MODEL` and `VIC_OLLAMA_EMBED_MODEL` values with each run.
- Rebuild the index before benchmarking if the embedding model changes.
- Use audit logs and dataset hash manifest when sharing results externally.
