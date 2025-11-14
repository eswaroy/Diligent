#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

VENV_DIR="${ROOT_DIR}/.venv"
PYTHON_BIN="${PYTHON:-python}"

if [ ! -d "$VENV_DIR" ]; then
  "$PYTHON_BIN" -m venv "$VENV_DIR"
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

