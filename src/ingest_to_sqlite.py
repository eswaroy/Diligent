from __future__ import annotations

import csv
import sqlite3
from pathlib import Path
from typing import Dict, Iterable, Tuple

DATA_DIR = Path("data")
DB_PATH = DATA_DIR / "ecom.db"
CSV_FILES = {
    "users": DATA_DIR / "users.csv",
    "products": DATA_DIR / "products.csv",
    "orders": DATA_DIR / "orders.csv",
    "order_items": DATA_DIR / "order_items.csv",
    "reviews": DATA_DIR / "reviews.csv",
}

CREATE_TABLES_SQL = """
PRAGMA foreign_keys = ON;
DROP TABLE IF EXISTS reviews;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS users;

CREATE TABLE users(
    user_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    signup_date TEXT NOT NULL,
    country TEXT NOT NULL
);
CREATE TABLE products(
    product_id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price REAL NOT NULL,
    sku TEXT UNIQUE NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE orders(
    order_id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id),
    order_date TEXT NOT NULL,
    total_amount REAL NOT NULL,
    status TEXT NOT NULL
);
CREATE TABLE order_items(
    item_id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(order_id),
    product_id INTEGER NOT NULL REFERENCES products(product_id),
    quantity INTEGER NOT NULL,
    unit_price REAL NOT NULL
);
CREATE TABLE reviews(
    review_id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id),
    product_id INTEGER NOT NULL REFERENCES products(product_id),
    rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
    review_text TEXT NOT NULL,
    review_date TEXT NOT NULL
);
CREATE INDEX idx_orders_user ON orders(user_id);
CREATE INDEX idx_order_items_order ON order_items(order_id);
CREATE INDEX idx_order_items_product ON order_items(product_id);
CREATE INDEX idx_reviews_user ON reviews(user_id);
CREATE INDEX idx_reviews_product ON reviews(product_id);
"""

FK_CHECKS = [
    ("orders", "user_id", "users", "user_id"),
    ("order_items", "order_id", "orders", "order_id"),
    ("order_items", "product_id", "products", "product_id"),
    ("reviews", "user_id", "users", "user_id"),
    ("reviews", "product_id", "products", "product_id"),
]


def load_csv(cursor: sqlite3.Cursor, table: str, file_path: Path) -> int:
    if not file_path.exists():
        raise FileNotFoundError(f"Missing CSV file: {file_path}")
    with file_path.open("r", encoding="utf-8") as fh:
        reader = csv.reader(fh)
        headers = next(reader)
        placeholders = ",".join(["?"] * len(headers))
        insert_sql = f"INSERT INTO {table} ({', '.join(headers)}) VALUES ({placeholders})"
        rows = list(reader)
        cursor.executemany(insert_sql, rows)
        return len(rows)


def check_duplicate_pks(cursor: sqlite3.Cursor, table: str, pk: str) -> int:
    query = f"""
        SELECT COUNT(*) - COUNT(DISTINCT {pk})
        FROM {table}
    """
    (duplicates,) = cursor.execute(query).fetchone()
    return int(duplicates)


def check_missing_fk(
    cursor: sqlite3.Cursor, child: str, child_col: str, parent: str, parent_col: str
) -> int:
    query = f"""
        SELECT COUNT(*)
        FROM {child} c
        LEFT JOIN {parent} p ON c.{child_col} = p.{parent_col}
        WHERE p.{parent_col} IS NULL
    """
    (missing,) = cursor.execute(query).fetchone()
    return int(missing)


def main() -> None:
    DB_PATH.unlink(missing_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.executescript(CREATE_TABLES_SQL)

    inserted_counts: Dict[str, int] = {}
    for table, csv_path in CSV_FILES.items():
        count = load_csv(cursor, table, csv_path)
        inserted_counts[table] = count
        print(f"Inserted {count:,} rows into {table}")

    conn.commit()

    for table, pk in [
        ("users", "user_id"),
        ("products", "product_id"),
        ("orders", "order_id"),
        ("order_items", "item_id"),
        ("reviews", "review_id"),
    ]:
        duplicates = check_duplicate_pks(cursor, table, pk)
        print(f"[Check] {table}.{pk} duplicate rows: {duplicates}")

    for child, child_col, parent, parent_col in FK_CHECKS:
        missing = check_missing_fk(cursor, child, child_col, parent, parent_col)
        print(
            f"[Check] Missing FK references {child}.{child_col} -> {parent}.{parent_col}: {missing}"
        )

    for table, count in inserted_counts.items():
        print(f"Summary: {table} = {count:,} rows")

    conn.close()
    print(f"SQLite database ready at {DB_PATH}")


if __name__ == "__main__":
    main()

