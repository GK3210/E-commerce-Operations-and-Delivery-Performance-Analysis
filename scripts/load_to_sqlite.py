"""
Load the cleaned Olist CSVs into a SQLite database (olist.db) so the
queries in sql/analysis_queries.sql can be run.

Run:  python scripts/load_to_sqlite.py
Then open olist.db in DB Browser for SQLite / DBeaver / VS Code SQLite extension.
(For MySQL/PostgreSQL, import the same CSVs with the table names printed below.)
"""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "cleaned"
DB = ROOT / "olist.db"

DATE_COLS = {
    "orders": ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
               "order_delivered_customer_date", "order_estimated_delivery_date"],
    "orders_master": ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
                      "order_delivered_customer_date", "order_estimated_delivery_date"],
    "order_items": ["shipping_limit_date"],
    "order_reviews": ["review_creation_date", "review_answer_timestamp"],
}

if DB.exists():
    DB.unlink()
con = sqlite3.connect(DB)

for f in sorted(CLEAN.glob("*_clean.csv")):
    name = f.stem.replace("_clean", "")
    df = pd.read_csv(f, dtype={"customer_zip_code_prefix": str, "seller_zip_code_prefix": str,
                               "geolocation_zip_code_prefix": str},
                     low_memory=False)
    for c in df.columns:                      # booleans -> 0/1 so SUM()/AVG() work
        vals = set(df[c].dropna().unique())
        if df[c].dtype == bool or (df[c].dtype == object and vals and vals <= {True, False, "True", "False"}):
            df[c] = df[c].map({True: 1, False: 0, "True": 1, "False": 0})
    for c in DATE_COLS.get(name, []):         # keep timestamps as ISO text
        df[c] = pd.to_datetime(df[c], format="ISO8601").dt.strftime("%Y-%m-%d %H:%M:%S")
    df.to_sql(name, con, index=False)
    print(f"{name:22s} {len(df):>9,} rows")

cur = con.cursor()
for stmt in [
    "CREATE INDEX ix_orders_id ON orders(order_id)",
    "CREATE INDEX ix_master_id ON orders_master(order_id)",
    "CREATE INDEX ix_items_order ON order_items(order_id)",
    "CREATE INDEX ix_items_seller ON order_items(seller_id)",
    "CREATE INDEX ix_items_product ON order_items(product_id)",
    "CREATE INDEX ix_pay_order ON order_payments(order_id)",
    "CREATE INDEX ix_rev_order ON order_reviews(order_id)",
    "CREATE INDEX ix_prod_id ON products(product_id)",
]:
    cur.execute(stmt)
con.commit()
con.close()
print("\nCreated", DB)
