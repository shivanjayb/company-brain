#!/usr/bin/env bash
# One-shot setup: backend venv + deps, frontend deps, sample PDFs, .env scaffold.
set -euo pipefail
cd "$(dirname "$0")/.."

[ -f .env ] || { cp .env.example .env; echo ">> Created .env — add your ANTHROPIC_API_KEY"; }

echo ">> Backend deps"
python3 -m venv backend/.venv
backend/.venv/bin/pip install -q -r backend/requirements.txt

echo ">> Sample PDFs"
backend/.venv/bin/python scripts/make_sample_pdfs.py

echo ">> Frontend deps"
(cd frontend && npm install --no-audit --no-fund)

cat <<'EOF'

Done. Run it:
  terminal 1:  cd backend  && .venv/bin/python run.py
  terminal 2:  cd frontend && npm run dev
Open http://localhost:5173  ->  Sources  ->  Sync now
EOF
