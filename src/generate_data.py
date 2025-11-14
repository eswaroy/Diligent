from __future__ import annotations

import argparse
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from faker import Faker


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate synthetic e-commerce datasets.")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    parser.add_argument("--num-users", type=int, default=10_000)
    parser.add_argument("--num-products", type=int, default=2_000)
    parser.add_argument("--num-orders", type=int, default=50_000)
    parser.add_argument(
        "--max-items-per-order",
        type=int,
        default=5,
        help="Maximum number of line items per order",
    )
    parser.add_argument(
        "--review-rate",
        type=float,
        default=0.6,
        help="Fraction of orders that produce a review",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("data"),
        help="Directory to write CSV files",
    )
    parser.add_argument(
        "--end-date",
        type=str,
        default="2025-01-01",
        help="ISO date marking the end of the 2-year sampling window (default: 2025-01-01)",
    )
    return parser.parse_args()


def random_datetimes(
    rng: np.random.Generator, count: int, start: datetime, end: datetime
) -> pd.Series:
    start_ts = start.timestamp()
    end_ts = end.timestamp()
    values = rng.uniform(start_ts, end_ts, size=count)
    return pd.Series(pd.to_datetime(values, unit="s"))


def ensure_output_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def generate_users(
    rng: np.random.Generator, faker: Faker, num_users: int, start: datetime, end: datetime
) -> pd.DataFrame:
    signup_dates = random_datetimes(rng, num_users, start, end)
    countries = ["US", "CA", "GB", "DE", "FR", "AU", "BR", "IN", "JP", "SG"]
    users = pd.DataFrame(
        {
            "user_id": np.arange(1, num_users + 1, dtype=int),
            "name": [faker.name() for _ in range(num_users)],
            "email": [faker.unique.email() for _ in range(num_users)],
            "signup_date": signup_dates.dt.strftime("%Y-%m-%d"),
            "country": rng.choice(countries, size=num_users),
        }
    )
    return users


def generate_products(
    rng: np.random.Generator, faker: Faker, num_products: int, start: datetime, end: datetime
) -> pd.DataFrame:
    created_at = random_datetimes(rng, num_products, start, end)
    categories = [
        "Electronics",
        "Home",
        "Outdoors",
        "Fashion",
        "Beauty",
        "Grocery",
        "Sports",
        "Toys",
    ]
    prices = rng.uniform(5, 500, size=num_products)
    products = pd.DataFrame(
        {
            "product_id": np.arange(1, num_products + 1, dtype=int),
            "name": [faker.catch_phrase() for _ in range(num_products)],
            "category": rng.choice(categories, size=num_products),
            "price": np.round(prices, 2),
            "sku": [f"SKU{idx:05d}" for idx in range(1, num_products + 1)],
            "created_at": created_at.dt.strftime("%Y-%m-%d"),
        }
    )
    return products


def generate_orders(
    rng: np.random.Generator,
    users: pd.DataFrame,
    num_orders: int,
    end: datetime,
) -> pd.DataFrame:
    user_ids = users["user_id"].to_numpy()
    signup_map: Dict[int, float] = dict(
        zip(user_ids, pd.to_datetime(users["signup_date"]).astype("int64"))
    )
    order_user_ids = rng.choice(user_ids, size=num_orders)
    end_ts = pd.Timestamp(end).value
    order_ts = [
        rng.integers(signup_map[user_id], end_ts) for user_id in order_user_ids
    ]
    statuses = ["pending", "shipped", "delivered", "returned", "cancelled"]
    orders = pd.DataFrame(
        {
            "order_id": np.arange(1, num_orders + 1, dtype=int),
            "user_id": order_user_ids,
            "order_date": pd.to_datetime(order_ts).strftime("%Y-%m-%d"),
            "total_amount": 0.0,  # placeholder to be updated
            "status": rng.choice(statuses, size=num_orders, p=[0.1, 0.5, 0.3, 0.05, 0.05]),
        }
    )
    return orders


def generate_order_items(
    rng: np.random.Generator,
    products: pd.DataFrame,
    orders: pd.DataFrame,
    max_items_per_order: int,
) -> pd.DataFrame:
    product_ids = products["product_id"].to_numpy()
    price_map = dict(zip(products["product_id"], products["price"]))
    rows: List[Dict[str, float]] = []
    item_id = 1
    for order_id in orders["order_id"]:
        count = int(rng.integers(1, max_items_per_order + 1))
        selected_products = rng.choice(product_ids, size=count)
        for product_id in selected_products:
            base_price = price_map[product_id]
            unit_price = float(np.round(base_price * rng.uniform(0.9, 1.1), 2))
            quantity = int(rng.integers(1, 5))
            rows.append(
                {
                    "item_id": item_id,
                    "order_id": int(order_id),
                    "product_id": int(product_id),
                    "quantity": quantity,
                    "unit_price": unit_price,
                }
            )
            item_id += 1
    return pd.DataFrame(rows, columns=["item_id", "order_id", "product_id", "quantity", "unit_price"])


def generate_reviews(
    rng: np.random.Generator,
    faker: Faker,
    orders: pd.DataFrame,
    order_items: pd.DataFrame,
    review_rate: float,
) -> pd.DataFrame:
    if order_items.empty:
        return pd.DataFrame(columns=["review_id", "user_id", "product_id", "rating", "review_text", "review_date"])

    merged = order_items.merge(
        orders[["order_id", "user_id", "order_date"]],
        on="order_id",
        how="left",
    )
    sample_size = int(len(merged) * min(max(review_rate, 0.0), 1.0))
    sampled = merged.sample(n=sample_size, random_state=42, replace=False)
    review_rows = []
    for idx, row in enumerate(sampled.itertuples(index=False), start=1):
        order_dt = datetime.fromisoformat(row.order_date)
        review_dt = order_dt + timedelta(days=int(rng.integers(1, 60)))
        review_rows.append(
            {
                "review_id": idx,
                "user_id": int(row.user_id),
                "product_id": int(row.product_id),
                "rating": int(rng.integers(1, 6)),
                "review_text": faker.sentence(nb_words=16),
                "review_date": review_dt.strftime("%Y-%m-%d"),
            }
        )
    return pd.DataFrame(
        review_rows,
        columns=[
            "review_id",
            "user_id",
            "product_id",
            "rating",
            "review_text",
            "review_date",
        ],
    )


def update_order_totals(orders: pd.DataFrame, order_items: pd.DataFrame) -> None:
    totals = (
        order_items.assign(line_total=lambda df: df["quantity"] * df["unit_price"])
        .groupby("order_id")["line_total"]
        .sum()
        .round(2)
    )
    orders["total_amount"] = orders["order_id"].map(totals).fillna(0.0)


def main() -> None:
    args = parse_args()
    faker = Faker()
    Faker.seed(args.seed)
    faker.unique.clear()
    rng = np.random.default_rng(args.seed)

    end = datetime.fromisoformat(args.end_date)
    start = end - timedelta(days=730)

    ensure_output_dir(args.output_dir)

    users = generate_users(rng, faker, args.num_users, start, end)
    products = generate_products(rng, faker, args.num_products, start, end)
    orders = generate_orders(rng, users, args.num_orders, end)
    order_items = generate_order_items(rng, products, orders, args.max_items_per_order)
    update_order_totals(orders, order_items)
    reviews = generate_reviews(rng, faker, orders, order_items, args.review_rate)

    files = {
        "users.csv": users,
        "products.csv": products,
        "orders.csv": orders,
        "order_items.csv": order_items,
        "reviews.csv": reviews,
    }
    for filename, df in files.items():
        df.to_csv(args.output_dir / filename, index=False)
        print(f"Wrote {len(df):>6} rows -> {args.output_dir / filename}")


if __name__ == "__main__":
    main()

