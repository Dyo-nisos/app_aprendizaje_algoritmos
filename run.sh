#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

PORT="${PORT:-8501}"
ADDRESS="${ADDRESS:-0.0.0.0}"

if [ -x ".venv/bin/streamlit" ]; then
  exec .venv/bin/streamlit run app.py --server.port "$PORT" --server.address "$ADDRESS" --server.headless true
else
  exec python3 -m streamlit run app.py --server.port "$PORT" --server.address "$ADDRESS" --server.headless true
fi
