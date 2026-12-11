"""Generate a SYNTHETIC retail dataset (customers, products, orders, order_items).

All data is randomly generated with a fixed seed so results are reproducible.
It is NOT real company data.
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

REGIONS = {"North": 0.28, "South": 0.30, "East": 0.17, "West": 0.25}
SEGMENTS = {"Consumer": 0.55, "Corporate": 0.30, "Home Office": 0.15}

# category -> (list of product names, price range, cost ratio range)
CATALOG = {
    "Electronics": (["Wireless Earbuds", "Smartwatch", "Bluetooth Speaker", "Power Bank",
                     "Webcam", "Mechanical Keyboard", "Gaming Mouse", "USB-C Hub"],
                    (1200, 12000), (0.65, 0.82)),
    "Furniture": (["Office Chair", "Standing Desk", "Bookshelf", "Filing Cabinet",
                   "Monitor Stand", "Sofa Chair", "Study Table", "Shoe Rack"],
                  (2500, 22000), (0.70, 0.88)),
    "Office Supplies": (["Notebook Pack", "Gel Pens Box", "Stapler", "Desk Organizer",
                         "Whiteboard", "Printer Paper Ream", "Sticky Notes", "File Folders"],
                        (80, 1500), (0.45, 0.60)),
    "Clothing": (["Cotton T-Shirt", "Denim Jeans", "Hoodie", "Formal Shirt",
                  "Running Shoes", "Winter Jacket", "Backpack", "Sports Cap"],
                 (300, 4500), (0.40, 0.58)),
    "Home & Kitchen": (["Air Fryer", "Mixer Grinder", "Water Bottle", "Dinner Set",
                        "Vacuum Cleaner", "Electric Kettle", "Cookware Set", "Lunch Box"],
                       (250, 9000), (0.55, 0.72)),
}
# Seasonality multiplier per month (festive season Oct-Nov, small bump in Jan)
SEASON = {1: 1.05, 2: 0.85, 3: 0.90, 4: 0.92, 5: 0.95, 6: 0.90,
          7: 0.93, 8: 1.00, 9: 1.05, 10: 1.35, 11: 1.45, 12: 1.20}


def build_products(rng):
    rows, pid = [], 1
    for cat, (names, (lo, hi), (clo, chi)) in CATALOG.items():
        prices = np.sort(rng.uniform(lo, hi, len(names))).round(-1)
        for name, price in zip(names, prices):
            cost = round(price * rng.uniform(clo, chi), 2)
            rows.append((pid, name, cat, float(price), cost))
            pid += 1
    return pd.DataFrame(rows, columns=["product_id", "product_name", "category",
                                       "unit_price", "unit_cost"])


def build_customers(rng, n=900):
    signup = pd.to_datetime("2023-01-01") + pd.to_timedelta(rng.integers(0, 730, n), unit="D")
    return pd.DataFrame({
        "customer_id": np.arange(1, n + 1),
        "segment": rng.choice(list(SEGMENTS), n, p=list(SEGMENTS.values())),
        "region": rng.choice(list(REGIONS), n, p=list(REGIONS.values())),
        "signup_date": signup.strftime("%Y-%m-%d"),
    })


def build_orders(rng, customers, products, n_orders=6000):
    days = pd.date_range("2024-01-01", "2025-12-31")
    weights = np.array([SEASON[d.month] for d in days])
    # modest year-over-year growth
    weights = weights * np.where(days.year == 2025, 1.18, 1.0)
    weights = weights / weights.sum()
    order_dates = rng.choice(days, n_orders, p=weights)

    # a minority of customers are loyal and order far more often
    cust_weight = rng.pareto(2.2, len(customers)) + 0.3
    cust_weight /= cust_weight.sum()
    cust_ids = rng.choice(customers["customer_id"], n_orders, p=cust_weight)

    orders = pd.DataFrame({
        "order_id": np.arange(1, n_orders + 1),
        "customer_id": cust_ids,
        "order_date": pd.to_datetime(order_dates).strftime("%Y-%m-%d"),
    }).sort_values("order_date").reset_index(drop=True)
    orders["order_id"] = np.arange(1, n_orders + 1)

    prod_pop = rng.dirichlet(np.ones(len(products)) * 1.2)
    items = []
    for oid in orders["order_id"]:
        for _ in range(rng.choice([1, 2, 3], p=[0.62, 0.28, 0.10])):
            pid = rng.choice(products["product_id"], p=prod_pop)
            qty = int(rng.choice([1, 2, 3, 4], p=[0.60, 0.25, 0.10, 0.05]))
            disc = float(rng.choice([0, 0.05, 0.10, 0.20, 0.30], p=[0.45, 0.20, 0.17, 0.12, 0.06]))
            items.append((oid, int(pid), qty, disc))
    order_items = pd.DataFrame(items, columns=["order_id", "product_id", "quantity", "discount"])
    order_items.insert(0, "item_id", np.arange(1, len(order_items) + 1))
    return orders, order_items


def main():
    rng = np.random.default_rng(SEED)
    DATA_DIR.mkdir(exist_ok=True)
    products = build_products(rng)
    customers = build_customers(rng)
    orders, order_items = build_orders(rng, customers, products)
    for name, df in [("products", products), ("customers", customers),
                     ("orders", orders), ("order_items", order_items)]:
        df.to_csv(DATA_DIR / f"{name}.csv", index=False)
        print(f"{name:12s} {len(df):>6,} rows")


if __name__ == "__main__":
    main()
