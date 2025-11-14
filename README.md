## Synthetic E-Commerce Pipeline

Synthetic E-Commerce Pipeline builds a realistic data generation and ingestion workflow for analytics prototyping. It creates linked CSV datasets (users, products, orders, order_items, reviews), loads them into SQLite with constraints, and provides ready-to-run analytical queries including user lifetime value.

### Features
- Deterministic synthetic data via `Faker`, `numpy`, `pandas`
- SQLite ingestion with primary/foreign keys, indexes, and integrity checks
- Reusable SQL queries with a complex lifetime value aggregation
- Automated pipeline runner (`src/run_pipeline.sh`) that provisions a virtual environment, regenerates data, ingests, and exports the complex query results to `data/query_result.csv`
- Pytest-based integrity test covering row counts and key relationships

### Source Schema
```
users(user_id INTEGER PK, name TEXT, email TEXT UNIQUE, signup_date TEXT, country TEXT)
products(product_id INTEGER PK, name TEXT, category TEXT, price REAL, sku TEXT UNIQUE, created_at TEXT)
orders(order_id INTEGER PK, user_id INTEGER FK, order_date TEXT, total_amount REAL, status TEXT)
order_items(item_id INTEGER PK, order_id INTEGER FK, product_id INTEGER FK, quantity INTEGER, unit_price REAL)
reviews(review_id INTEGER PK, user_id INTEGER FK, product_id INTEGER FK, rating INTEGER, review_text TEXT, review_date TEXT)
```

### Example Rows
| table        | sample |
|--------------|--------|
| users        | `{"user_id": 1, "name": "Emilia Smith", "email": "emilia.smith@example.com", "signup_date": "2024-03-14", "country": "US"}` |
| products     | `{"product_id": 1, "name": "Aurora Headphones", "category": "Electronics", "price": 149.99, "sku": "SKU00001", "created_at": "2023-10-05"}` |
| orders       | `{"order_id": 1, "user_id": 1, "order_date": "2024-05-01", "total_amount": 249.50, "status": "shipped"}` |
| order_items  | `{"item_id": 1, "order_id": 1, "product_id": 1, "quantity": 2, "unit_price": 124.75}` |
| reviews      | `{"review_id": 1, "user_id": 1, "product_id": 1, "rating": 5, "review_text": "...", "review_date": "2024-05-10"}` |

### Quick Start
1. `bash src/run_pipeline.sh`
2. Inspect generated CSVs in `data/` and SQLite database `data/ecom.db`
3. Review exported metrics in `data/query_result.csv`

### Configuration
- `src/generate_data.py --seed 42 --end-date 2025-01-01` keeps data deterministic while ensuring timestamps span the prior two years; adjust sizes via `--num-users`, `--num-products`, `--num-orders`, etc.
- `src/run_pipeline.sh` accepts the `PYTHON` environment variable if you need to point to a specific interpreter (e.g., `PYTHON=python3.11 bash src/run_pipeline.sh`).

### Running Tests
- Install dependencies: `python -m pip install -r requirements.txt`
- Execute the suite: `pytest -q`
  - Tests will regenerate data and re-run ingestion to confirm row counts and referential integrity.

### CI Hints
- Recommended pipeline steps:
  1. `bash src/run_pipeline.sh` (ensures data + DB + query output)
  2. `pytest -q`
- Cache `.venv` or dependency layers to speed up CI; keep `data/` writable for artifacts but avoid committing regenerated CSVs unless intentionally refreshing fixtures.

### Repository Layout
- `src/` – data generation, ingestion, SQL, and pipeline scripts
- `data/` – generated CSVs, SQLite DB, query outputs
- `tests/` – integrity tests (pytest)
- `notebooks/` – optional exploratory analysis

### Requirements
Python 3.10+, `bash`, and SQLite CLI (bundled with most Python installs). The pipeline script handles the virtual environment and dependency installation automatically.

"# Diligent" 
