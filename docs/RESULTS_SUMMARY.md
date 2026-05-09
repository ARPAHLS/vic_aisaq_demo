# Results Summary (Template)

Use this file as a concise, shareable summary after running the demo.

## Run Metadata

- Date (UTC):
- Operator:
- Runtime profile: Windows host + WSL Ubuntu
- AiSAQ repo/branch: `kioxia-jp/aisaq-diskann` / `aisaq_release`
- Ollama base URL:
- Privacy mode (`VIC_PRIVACY_MODE`):
- Planner model: `qwen2.5:0.5b`
- Embedding model: `embeddinggemma`

## Key Outcomes

- Native AiSAQ index build: PASS/FAIL
- Native AiSAQ query path reached: PASS/FAIL
- L1 ANN rows observed:
- L2 evidence extraction observed: PASS/FAIL

## Benchmark Snapshot

Fill from `docs/benchmarks.json` and benchmark terminal output.

- Baseline L0-only latency (ms):
- AiSAQ-native latency (ms):
- Baseline DRAM estimate (MB):
- AiSAQ DRAM estimate (MB):

Interpretation (short):

- Example: AiSAQ shows lower DRAM envelope while accepting higher latency in this constrained demo profile.

## Evidence Files

Point to the latest artifacts (sanitized if sharing externally):

- Index log:
- Smoke query log:
- Benchmark log:
- Dataset manifest:
- Bench JSON:

## Notes / Known Caveats

- Tiny sample corpora can produce unstable semantic rankings.
- Non-business sample files (e.g. dataset README) may appear in top results without stricter L0 filters.
- Changing embedding model requires index rebuild before comparing results.
- For external sharing, sanitize logs to remove local absolute paths:

```bash
python3 scripts/sanitize_audits.py --input-dir audits --output-dir audits/sanitized --glob "*.log"
```
