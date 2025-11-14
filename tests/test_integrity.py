from __future__ import annotations

import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "ecom.db"


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


@pytest.fixture(scope="session")
def prepared_db() -> Path:
    run([sys.executable, str(ROOT / "src" / "generate_data.py"), "--seed", "42"])
    run([sys.executable, str(ROOT / "src" / "ingest_to_sqlite.py")])
    return DB_PATH


def fetch_scalar(conn: sqlite3.Connection, query: str) -> int:
    (value,) = conn.execute(query).fetchone()
    return int(value)


def test_non_zero_counts(prepared_db: Path) -> None:
    conn = sqlite3.connect(prepared_db)
    tables = ["users", "products", "orders", "order_items", "reviews"]
    for table in tables:
        count = fetch_scalar(conn, f"SELECT COUNT(*) FROM {table}")
        assert count > 0, f"{table} should not be empty"
    conn.close()


@pytest.mark.parametrize(
    "child,child_col,parent,parent_col",
    [
        ("orders", "user_id", "users", "user_id"),
        ("order_items", "order_id", "orders", "order_id"),
        ("order_items", "product_id", "products", "product_id"),
        ("reviews", "user_id", "users", "user_id"),
        ("reviews", "product_id", "products", "product_id"),
    ],
)
def test_foreign_keys(prepared_db: Path, child: str, child_col: str, parent: str, parent_col: str) -> None:
    conn = sqlite3.connect(prepared_db)
    query = f"""
        SELECT COUNT(*)
        FROM {child} c
        LEFT JOIN {parent} p ON c.{child_col} = p.{parent_col}
        WHERE p.{parent_col} IS NULL
    """
    missing = fetch_scalar(conn, query)
    conn.close()
    assert missing == 0, f"{child}.{child_col} has {missing} orphan rows"

