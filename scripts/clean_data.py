"""
Olist E-commerce - Data Cleaning Pipeline
Reads raw CSVs from data/raw, writes cleaned tables to data/cleaned,
and writes a cleaning log (data/cleaned/cleaning_log.csv).

Run:  python scripts/clean_data.py
"""
import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
OUT = Path(__file__).resolve().parent.parent / "data" / "cleaned"
OUT.mkdir(parents=True, exist_ok=True)

log = []


def note(table, issue, action, rows):
    log.append({"table": table, "issue": issue, "action": action, "rows_affected": int(rows)})


def norm_text(s: pd.Series) -> pd.Series:
    """Lowercase, strip, remove accents, collapse whitespace."""
    def f(x):
        if pd.isna(x):
            return x
        x = unicodedata.normalize("NFKD", str(x)).encode("ascii", "ignore").decode()
        return re.sub(r"\s+", " ", x).strip().lower()
    return s.map(f)


# Brazil bounding box used to catch wrong coordinates
LAT_MIN, LAT_MAX, LNG_MIN, LNG_MAX = -33.75, 5.28, -73.99, -34.79

# ---------------------------------------------------------------- customers
cust = pd.read_csv(RAW / "olist_customers_dataset.csv", dtype={"customer_zip_code_prefix": str})
cust["customer_zip_code_prefix"] = cust["customer_zip_code_prefix"].str.zfill(5)
cust["customer_city"] = norm_text(cust["customer_city"])
cust["customer_state"] = cust["customer_state"].str.strip().str.upper()
note("customers", "zip prefix read as int (leading zeros lost); city text inconsistent",
     "zip padded to 5 chars; city normalised; state upper-cased", len(cust))
n = cust.duplicated().sum()
cust = cust.drop_duplicates()
note("customers", "exact duplicate rows", "dropped", n)

# ------------------------------------------------------------------ sellers
sell = pd.read_csv(RAW / "olist_sellers_dataset.csv", dtype={"seller_zip_code_prefix": str})
sell["seller_zip_code_prefix"] = sell["seller_zip_code_prefix"].str.zfill(5)
sell["seller_city"] = norm_text(sell["seller_city"])
sell["seller_state"] = sell["seller_state"].str.strip().str.upper()
note("sellers", "zip prefix leading zeros; city text inconsistent",
     "zip padded; city normalised", len(sell))
sell = sell.drop_duplicates()

# -------------------------------------------------------------- geolocation
geo = pd.read_csv(RAW / "olist_geolocation_dataset.csv", dtype={"geolocation_zip_code_prefix": str})
n0 = len(geo)
geo["geolocation_zip_code_prefix"] = geo["geolocation_zip_code_prefix"].str.zfill(5)
geo["geolocation_city"] = norm_text(geo["geolocation_city"])
geo["geolocation_state"] = geo["geolocation_state"].str.strip().str.upper()
n = geo.duplicated().sum()
geo = geo.drop_duplicates()
note("geolocation", "exact duplicate rows", "dropped", n)
bad = ~geo["geolocation_lat"].between(LAT_MIN, LAT_MAX) | ~geo["geolocation_lng"].between(LNG_MIN, LNG_MAX)
note("geolocation", "coordinates outside Brazil bounding box", "dropped", bad.sum())
geo = geo[~bad]
geo = (geo.groupby("geolocation_zip_code_prefix")
          .agg(geolocation_lat=("geolocation_lat", "mean"),
               geolocation_lng=("geolocation_lng", "mean"),
               geolocation_city=("geolocation_city", lambda s: s.mode().iat[0]),
               geolocation_state=("geolocation_state", lambda s: s.mode().iat[0]))
          .reset_index())
note("geolocation", "many rows per zip prefix (joins would fan out)",
     f"aggregated to 1 row per zip prefix (mean lat/lng, modal city/state): {n0:,} -> {len(geo):,} rows", n0)

# ----------------------------------------------------------------- products
prod = pd.read_csv(RAW / "olist_products_dataset.csv")
trans = pd.read_csv(RAW / "product_category_name_translation.csv")
prod = prod.rename(columns={"product_name_lenght": "product_name_length",
                            "product_description_lenght": "product_description_length"})
note("products", "misspelt columns 'lenght'", "renamed to 'length'", len(prod))
extra = pd.DataFrame({"product_category_name": ["pc_gamer", "portateis_cozinha_e_preparadores_de_alimentos"],
                      "product_category_name_english": ["pc_gamer", "portable_kitchen_food_preparers"]})
trans = pd.concat([trans, extra], ignore_index=True)
note("category_translation", "2 categories used in products are missing from translation table",
     "added manually (pc_gamer, portateis_cozinha_e_preparadores_de_alimentos)", 2)
prod = prod.merge(trans, on="product_category_name", how="left")
m = prod["product_category_name"].isna().sum()
prod["product_category_name"] = prod["product_category_name"].fillna("unknown")
prod["product_category_name_english"] = prod["product_category_name_english"].fillna("unknown")
note("products", "missing category name", "filled with 'unknown' (English name added via translation)", m)
z = (prod["product_weight_g"] == 0).sum()
prod.loc[prod["product_weight_g"] == 0, "product_weight_g"] = np.nan
note("products", "weight = 0 g (impossible)", "set to NaN", z)
prod["has_missing_attributes"] = prod[["product_name_length", "product_description_length",
                                       "product_photos_qty"]].isna().any(axis=1)
note("products", "missing name length / description length / photo qty (same rows as missing category)",
     "left as NaN, flagged in has_missing_attributes", prod["has_missing_attributes"].sum())
prod["product_volume_cm3"] = prod["product_length_cm"] * prod["product_height_cm"] * prod["product_width_cm"]

# -------------------------------------------------------------------- items
items = pd.read_csv(RAW / "olist_order_items_dataset.csv", parse_dates=["shipping_limit_date"])
items["item_total_value"] = (items["price"] + items["freight_value"]).round(2)
note("order_items", "no derived value column", "added item_total_value = price + freight_value", len(items))
note("order_items", "freight_value = 0 (free shipping)", "kept - valid business case",
     (items["freight_value"] == 0).sum())

# ----------------------------------------------------------------- payments
pay = pd.read_csv(RAW / "olist_order_payments_dataset.csv")
nd = pay["payment_type"] == "not_defined"
note("order_payments", "payment_type 'not_defined' with 0 value", "dropped", nd.sum())
pay = pay[~nd].copy()
i0 = pay["payment_installments"] == 0
pay.loc[i0, "payment_installments"] = 1
note("order_payments", "installments = 0 on a card payment", "set to 1", i0.sum())
note("order_payments", "payment_value = 0 (vouchers)", "kept - valid", (pay["payment_value"] == 0).sum())

# ------------------------------------------------------------------ reviews
rev = pd.read_csv(RAW / "olist_order_reviews_dataset.csv",
                  parse_dates=["review_creation_date", "review_answer_timestamp"])
rev["review_comment_title"] = rev["review_comment_title"].str.strip()
rev["review_comment_message"] = (rev["review_comment_message"]
                                 .str.replace(r"[\r\n]+", " ", regex=True).str.strip())
rev["has_comment"] = rev["review_comment_message"].notna()
n0 = len(rev)
rev = (rev.sort_values("review_answer_timestamp")
          .drop_duplicates("order_id", keep="last")      # latest review per order
          .drop_duplicates("review_id", keep="last"))
note("order_reviews", "orders with several reviews / repeated review_id",
     "kept latest review per order (one row per order_id, unique review_id)", n0 - len(rev))
note("order_reviews", "comment title/message mostly empty", "kept as NULL; has_comment flag added",
     (~rev["has_comment"]).sum())
rev["review_response_hours"] = ((rev["review_answer_timestamp"] - rev["review_creation_date"])
                                .dt.total_seconds() / 3600).round(1)

# ------------------------------------------------------------------- orders
ord_ = pd.read_csv(RAW / "olist_orders_dataset.csv",
                   parse_dates=["order_purchase_timestamp", "order_approved_at",
                                "order_delivered_carrier_date", "order_delivered_customer_date",
                                "order_estimated_delivery_date"])
note("orders", "timestamps stored as text", "converted to datetime", len(ord_))
P, A, C, D, E = ("order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
                 "order_delivered_customer_date", "order_estimated_delivery_date")

# flags for logical issues (kept, not dropped)
ord_["flag_delivered_missing_date"] = (ord_["order_status"] == "delivered") & ord_[D].isna()
ord_["flag_carrier_before_purchase"] = ord_[C] < ord_[P]
ord_["flag_customer_before_carrier"] = ord_[D] < ord_[C]
ord_["flag_canceled_but_delivered"] = (ord_["order_status"] == "canceled") & ord_[D].notna()
for c, msg in [("flag_delivered_missing_date", "status 'delivered' but no customer delivery date"),
               ("flag_carrier_before_purchase", "carrier pickup date earlier than purchase date"),
               ("flag_customer_before_carrier", "customer delivery date earlier than carrier pickup"),
               ("flag_canceled_but_delivered", "canceled orders with a delivery date")]:
    note("orders", msg, f"kept, flagged in {c}", ord_[c].sum())

# delivery KPIs (only for valid delivered orders)
valid = (ord_["order_status"] == "delivered") & ord_[D].notna() & ~ord_["flag_customer_before_carrier"]
ord_["is_valid_delivery"] = valid
ord_["approval_hours"] = ((ord_[A] - ord_[P]).dt.total_seconds() / 3600).round(2)
ord_["delivery_days"] = ((ord_[D] - ord_[P]).dt.total_seconds() / 86400).round(2).where(valid)
ord_["estimated_delivery_days"] = ((ord_[E] - ord_[P]).dt.total_seconds() / 86400).round(2)
ord_["delivery_delay_days"] = ((ord_[D] - ord_[E]).dt.total_seconds() / 86400).round(2).where(valid)
ord_["is_late"] = (ord_["delivery_delay_days"] > 0).where(valid)
ord_["purchase_year_month"] = ord_[P].dt.to_period("M").astype(str)
note("orders", "no delivery performance metrics",
     "added approval_hours, delivery_days, estimated_delivery_days, delivery_delay_days, is_late, is_valid_delivery",
     valid.sum())

no_items = (~ord_["order_id"].isin(items["order_id"])).sum()
note("orders", "orders with no order_items (mostly unavailable/canceled)",
     "kept - visible via item_count = 0 in orders_master", no_items)

# --------------------------------------------------- order-level master table
it = items.groupby("order_id").agg(item_count=("order_item_id", "count"),
                                   seller_count=("seller_id", "nunique"),
                                   items_price=("price", "sum"),
                                   items_freight=("freight_value", "sum")).reset_index()
pm = pay.groupby("order_id").agg(payment_value=("payment_value", "sum"),
                                 max_installments=("payment_installments", "max"),
                                 main_payment_type=("payment_type", lambda s: s.mode().iat[0])).reset_index()
master = (ord_.merge(cust, on="customer_id", how="left")
              .merge(it, on="order_id", how="left")
              .merge(pm, on="order_id", how="left")
              .merge(rev[["order_id", "review_score", "has_comment"]], on="order_id", how="left"))
master["item_count"] = master["item_count"].fillna(0).astype(int)
master["freight_share"] = (master["items_freight"] /
                           (master["items_price"] + master["items_freight"])).round(3)
note("orders_master", "analysis needs a joined order-level table",
     "built: orders + customers + item totals + payment totals + review score (1 row per order)", len(master))

# ------------------------------------------------------------------- write
tables = {"customers": cust, "sellers": sell, "geolocation": geo, "products": prod,
          "order_items": items, "order_payments": pay, "order_reviews": rev,
          "orders": ord_, "orders_master": master, "category_translation": trans}
for name, df in tables.items():
    df.to_csv(OUT / f"{name}_clean.csv", index=False)
    print(f"{name:22s} {len(df):>9,} rows x {df.shape[1]} cols")
pd.DataFrame(log).to_csv(OUT / "cleaning_log.csv", index=False)
print("\nCleaning log:", len(log), "entries")
