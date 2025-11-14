#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

PY_CMD="${PYTHON:-}"
if [ -z "$PY_CMD" ]; then
  if command -v py >/dev/null 2>&1; then
    PY_CMD="py -3"
  elif command -v python >/dev/null 2>&1; then
    PY_CMD="$(command -v python)"
  elif command -v python3 >/dev/null 2>&1; then
    PY_CMD="$(command -v python3)"
  else
    echo "Python interpreter not found. Set PYTHON env var."
    exit 1
  fi
fi

VENV_DIR="${ROOT_DIR}/.venv"

if [ ! -d "$VENV_DIR" ]; then
  eval "$PY_CMD -m venv \"$VENV_DIR\""
fi

if [ -f "${VENV_DIR}/bin/activate" ]; then
  # shellcheck disable=SC1090
  source "${VENV_DIR}/bin/activate"
else
  # shellcheck disable=SC1090
  source "${VENV_DIR}/Scripts/activate"
fi

pip install --upgrade pip >/dev/null
pip install -r requirements.txt >/dev/null

echo ">>> Generating synthetic data"
python src/generate_data.py --seed 42

echo ">>> Ingesting into SQLite"
python src/ingest_to_sqlite.py

echo ">>> Extracting complex lifetime value query"
complex_query="$(python - <<'PY'
from pathlib import Path
start = "-- COMPLEX_QUERY_START"
end = "-- COMPLEX_QUERY_END"
lines = []
capture = False
for line in Path("src/queries.sql").read_text(encoding="utf-8").splitlines():
    if start in line:
        capture = True
        continue
    if end in line:
        break
    if capture:
        lines.append(line.strip())
query = " ".join(filter(None, lines))
print(query)
PY
)"

if [ -z "$complex_query" ]; then
  echo "Failed to locate complex query in src/queries.sql"
  exit 1
fi

echo ">>> Running complex query and exporting to data/query_result.csv"
sqlite3 -header -csv data/ecom.db "$complex_query" > data/query_result.csv
echo "Pipeline completed. Results written to data/query_result.csv"

