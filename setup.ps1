python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt

Write-Host "Ensure AiSAQ native binaries are built under <aisaq-root>\build\apps"
Write-Host "Then run:"
Write-Host "python scripts/build_aisaq_index.py --root data/sample_drive --aisaq-root <aisaq-root> --index-dir data/aisaq_index"
Write-Host "python scripts/run_query.py `"Find the Q3 2025 contract that mentions penalty clauses`" --aisaq-root <aisaq-root>"
