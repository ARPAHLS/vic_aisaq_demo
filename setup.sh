#!/usr/bin/env bash
set -euo pipefail

python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

echo "Ensure AiSAQ native binaries are built under <aisaq-root>/build/apps"
echo "Then run:"
echo "python scripts/build_aisaq_index.py --root data/sample_drive --aisaq-root <aisaq-root> --index-dir data/aisaq_index"
echo "python scripts/run_query.py \"Find the Q3 2025 contract that mentions penalty clauses\" --aisaq-root <aisaq-root>"
