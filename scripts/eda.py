# %% [markdown]
# # Olist E-commerce Operations & Delivery Performance - EDA
# Input : data/cleaned/*.csv   (run scripts/clean_data.py first)
# Output: figures/*.png  + key numbers printed to the console
#
# Run as a script:  python scripts/eda.py
# Or open in VS Code / Jupyter - each `# %%` block is a notebook cell.

# %% 0. Setup
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent if "__file__" in globals() else Path("..").resolve()
CLEAN = ROOT / "data" / "cleaned"
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)

sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams.update({"figure.dpi": 110, "axes.titleweight": "bold", "axes.titlesize": 13})
BLUE, RED, GREY = "#2b6cb0", "#c53030", "#718096"


def save(name):
    plt.tight_layout()
    plt.savefig(FIG / f"{name}.png", dpi=130, bbox_inches="tight")
    plt.show()
    plt.close()


# %% 1. Load data
date_cols = ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
             "order_delivered_customer_date", "order_estimated_delivery_date"]
om = pd.read_csv(CLEAN / "orders_master_clean.csv", parse_dates=date_cols)
items = pd.read_csv(CLEAN / "order_items_clean.csv", parse_dates=["shipping_limit_date"])
prod = pd.read_csv(CLEAN / "products_clean.csv")
sell = pd.read_csv(CLEAN / "sellers_clean.csv", dtype={"seller_zip_code_prefix": str})
pay = pd.read_csv(CLEAN / "order_payments_clean.csv")
rev = pd.read_csv(CLEAN / "order_reviews_clean.csv", low_memory=False)
geo = pd.read_csv(CLEAN / "geolocation_clean.csv", dtype={"geolocation_zip_code_prefix": str})

for c in ["is_valid_delivery", "has_comment"]:
    om[c] = om[c].astype(bool)

valid = om[om["is_valid_delivery"]].copy()          # delivered with a trustworthy date
valid["is_late"] = valid["is_late"].astype(bool)
trend = om[om["purchase_year_month"].between("2017-01", "2018-08")]

print(f"orders_master: {om.shape}   valid deliveries: {len(valid):,}")
print(om.isna().sum()[om.isna().sum() > 0].sort_values(ascending=False).head(10))

# %% 2. Headline KPIs
kpi = {
    "Total orders": len(om),
    "Unique customers": om["customer_unique_id"].nunique(),
    "GMV (R$)": om["items_price"].sum(),
    "Avg order value (R$)": om.loc[om["item_count"] > 0, "items_price"].mean(),
    "Freight % of order total": 100 * om["items_freight"].sum() / (om["items_price"] + om["items_freight"]).sum(),
    "Avg review score": om["review_score"].mean(),
    "Cancel rate %": 100 * (om["order_status"] == "canceled").mean(),
    "Avg delivery days": valid["delivery_days"].mean(),
    "Avg promised days": valid["estimated_delivery_days"].mean(),
    "Late delivery %": 100 * valid["is_late"].mean(),
}
print(pd.Series(kpi).round(2).to_string())

# %% 3. Order status
status = om["order_status"].value_counts()
print((100 * status / status.sum()).round(2))

# %% 4. Monthly orders and GMV
monthly = (trend.groupby("purchase_year_month")
                .agg(orders=("order_id", "count"), gmv=("items_price", "sum"), review=("review_score", "mean")))
fig, ax = plt.subplots(1, 2, figsize=(13, 4))
ax[0].plot(monthly.index, monthly["orders"], marker="o", color=BLUE)
ax[0].set_title("Monthly orders (Jan-2017 to Aug-2018)")
ax[1].bar(monthly.index, monthly["gmv"] / 1e3, color=BLUE)
ax[1].set_title("Monthly GMV (R$ thousands)")
for a in ax:
    a.tick_params(axis="x", rotation=75)
save("01_monthly_orders_gmv")
print("Peak month:", monthly["orders"].idxmax(), int(monthly["orders"].max()), "orders (Black Friday 2017)")

# %% 5. Delivery time: actual vs promised
fig, ax = plt.subplots(1, 2, figsize=(13, 4))
sns.histplot(valid["delivery_days"].clip(upper=60), bins=60, color=BLUE, ax=ax[0], label="Actual")
sns.histplot(valid["estimated_delivery_days"].clip(upper=60), bins=60, color=GREY, alpha=.5, ax=ax[0], label="Promised")
ax[0].axvline(valid["delivery_days"].median(), color=RED, ls="--", label=f"Median actual {valid['delivery_days'].median():.1f}d")
ax[0].set_title("Delivery days: actual vs promised (capped at 60)")
ax[0].legend()
sns.histplot(valid["delivery_delay_days"].clip(-40, 30), bins=70, color=BLUE, ax=ax[1])
ax[1].axvline(0, color=RED, ls="--")
ax[1].set_title("Delay vs promised date (days, <0 = early)")
save("02_delivery_time_distribution")
print(valid[["delivery_days", "estimated_delivery_days", "delivery_delay_days"]].describe().round(1))

# %% 6. Late rate and delivery time by month
m6 = (valid[valid["purchase_year_month"].between("2017-01", "2018-08")]
      .groupby("purchase_year_month").agg(late_pct=("is_late", lambda s: 100 * s.mean()),
                                         days=("delivery_days", "mean")))
fig, ax = plt.subplots(figsize=(12, 4))
ax.bar(m6.index, m6["late_pct"], color=RED, alpha=.8)
ax.set_ylabel("Late %")
ax2 = ax.twinx()
ax2.plot(m6.index, m6["days"], color=BLUE, marker="o")
ax2.set_ylabel("Avg delivery days")
ax2.grid(False)
ax.set_title("Late-delivery rate (bars) and delivery time (line) by month")
ax.tick_params(axis="x", rotation=75)
save("03_late_rate_by_month")
print("Worst months:\n", m6["late_pct"].sort_values(ascending=False).head(3).round(1))

# %% 7. Where does the time go? (stage breakdown)
st = valid[~valid["flag_carrier_before_purchase"].astype(bool)].dropna(subset=["order_approved_at", "order_delivered_carrier_date"])
stages = pd.Series({
    "Purchase -> approval": (st["order_approved_at"] - st["order_purchase_timestamp"]).dt.total_seconds().mean() / 86400,
    "Approval -> carrier pickup": (st["order_delivered_carrier_date"] - st["order_approved_at"]).dt.total_seconds().mean() / 86400,
    "Carrier -> customer": (st["order_delivered_customer_date"] - st["order_delivered_carrier_date"]).dt.total_seconds().mean() / 86400,
})
ax = stages.plot.barh(color=[GREY, BLUE, RED], figsize=(8, 3))
ax.set_title("Average days per fulfilment stage")
for i, v in enumerate(stages):
    ax.text(v + .1, i, f"{v:.1f}d", va="center")
save("04_stage_breakdown")

# %% 8. State-level performance
state = (valid.groupby("customer_state")
              .agg(orders=("order_id", "count"), days=("delivery_days", "mean"),
                   late=("is_late", lambda s: 100 * s.mean()), review=("review_score", "mean"),
                   freight=("items_freight", "mean"))
              .query("orders >= 300").sort_values("days"))
fig, ax = plt.subplots(1, 2, figsize=(13, 6))
state["days"].plot.barh(ax=ax[0], color=BLUE)
ax[0].set_title("Avg delivery days by customer state")
state["late"].sort_values().plot.barh(ax=ax[1], color=RED)
ax[1].set_title("Late % by customer state")
save("05_state_performance")
print(state.round(2).sort_values("late", ascending=False).head(8))

# %% 9. Map: delivery time by customer zip (geolocation centroids)
cust_zip = valid.assign(zip=valid["customer_zip_code_prefix"].astype(str).str.zfill(5)) \
                .groupby("zip").agg(days=("delivery_days", "mean"), n=("order_id", "count")).reset_index()
mp = cust_zip.merge(geo, left_on="zip", right_on="geolocation_zip_code_prefix")
mp = mp[mp["n"] >= 3]
fig, ax = plt.subplots(figsize=(7, 7))
sc = ax.scatter(mp["geolocation_lng"], mp["geolocation_lat"], c=mp["days"].clip(upper=35), s=6, cmap="RdYlBu_r")
plt.colorbar(sc, label="Avg delivery days (capped 35)")
ax.set_title("Delivery time by customer zip prefix")
ax.set_xlabel("Longitude")
ax.set_ylabel("Latitude")
save("06_delivery_map")

# %% 10. Same-state vs cross-state
s_state = sell.set_index("seller_id")["seller_state"]
first_seller = items.drop_duplicates("order_id").set_index("order_id")["seller_id"].map(s_state)
valid["seller_state"] = valid["order_id"].map(first_seller)
valid["route"] = np.where(valid["seller_state"] == valid["customer_state"], "Same state", "Different state")
route = valid.groupby("route").agg(orders=("order_id", "count"), days=("delivery_days", "mean"),
                                   late=("is_late", lambda s: 100 * s.mean()),
                                   freight_share=("freight_share", lambda s: 100 * s.mean()))
print(route.round(2))

# %% 11. Delay band vs customer satisfaction
bins = [-np.inf, 0, 3, 7, 14, np.inf]
labels = ["On time/early", "1-3 d late", "4-7 d late", "8-14 d late", "15+ d late"]
valid["delay_band"] = pd.cut(valid["delivery_delay_days"], bins=bins, labels=labels)
band = valid.groupby("delay_band", observed=True).agg(orders=("order_id", "count"),
                                                      review=("review_score", "mean"),
                                                      low=("review_score", lambda s: 100 * (s <= 2).mean()))
fig, ax = plt.subplots(1, 2, figsize=(13, 4))
sns.barplot(x=band.index, y=band["review"], color=BLUE, ax=ax[0])
ax[0].set_title("Avg review score by delay band")
ax[0].set_ylim(1, 5)
sns.barplot(x=band.index, y=band["low"], color=RED, ax=ax[1])
ax[1].set_title("% of 1-2 star reviews by delay band")
for a in ax:
    a.set_xlabel("")
    a.tick_params(axis="x", rotation=20)
save("07_delay_vs_review")
print(band.round(2))

# %% 12. Review score distribution and hypothesis test
fig, ax = plt.subplots(figsize=(6, 3.5))
sns.countplot(x="review_score", data=rev, color=BLUE, ax=ax)
ax.set_title("Review score distribution")
save("08_review_distribution")
late_r = valid.loc[valid["is_late"], "review_score"].dropna()
ontime_r = valid.loc[~valid["is_late"], "review_score"].dropna()
u, p = stats.mannwhitneyu(late_r, ontime_r)
rho, p_rho = stats.spearmanr(valid["delivery_delay_days"], valid["review_score"], nan_policy="omit")
print(f"Late mean={late_r.mean():.2f}  On-time mean={ontime_r.mean():.2f}  Mann-Whitney p={p:.2e}")
print(f"Spearman(delay, review) = {rho:.3f}  p={p_rho:.2e}")

# %% 13. Category analysis
it = items.merge(prod[["product_id", "product_category_name_english", "product_weight_g", "product_volume_cm3"]],
                 on="product_id")
cat = (it.groupby("product_category_name_english")
         .agg(items=("order_id", "size"), revenue=("price", "sum"), avg_price=("price", "mean"),
              freight=("freight_value", "sum"))
         .sort_values("revenue", ascending=False))
cat["freight_pct"] = 100 * cat["freight"] / cat["revenue"]
top = cat.head(12)
fig, ax = plt.subplots(figsize=(9, 5))
sns.barplot(y=top.index, x=top["revenue"] / 1e3, color=BLUE, ax=ax)
ax.set_title("Top 12 categories by revenue (R$ thousands)")
ax.set_ylabel("")
save("09_top_categories")

cq = (it.merge(valid[["order_id", "is_late", "review_score"]], on="order_id")
        .groupby("product_category_name_english")
        .agg(orders=("order_id", "nunique"), late=("is_late", lambda s: 100 * s.mean()),
             review=("review_score", "mean"))
        .query("orders >= 300").sort_values("review"))
print("Lowest-rated categories (>=300 orders):\n", cq.head(8).round(2))
print("Highest freight burden (>=300 items):\n",
      cat.query("items >= 300").sort_values("freight_pct", ascending=False)[["items", "avg_price", "freight_pct"]].head(8).round(1))

# %% 14. Seller analysis and Pareto
sv = (items.merge(valid[["order_id", "is_late", "review_score"]], on="order_id")
           .groupby("seller_id").agg(orders=("order_id", "nunique"), revenue=("price", "sum"),
                                     late=("is_late", lambda s: 100 * s.mean()),
                                     review=("review_score", "mean")))
srev = items.groupby("seller_id")["price"].sum().sort_values(ascending=False)
cum = srev.cumsum() / srev.sum()
x = np.arange(1, len(cum) + 1) / len(cum) * 100
fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
ax[0].plot(x, cum.values * 100, color=BLUE)
ax[0].axvline(20, color=GREY, ls="--")
ax[0].set_title("Seller revenue concentration (Pareto)")
ax[0].set_xlabel("% of sellers (ranked by revenue)")
ax[0].set_ylabel("Cumulative % of revenue")
big = sv[sv["orders"] >= 30]
ax[1].scatter(big["late"], big["review"], s=big["orders"] / 3, alpha=.4, color=BLUE)
ax[1].set_title("Sellers with 30+ orders: late % vs avg review")
ax[1].set_xlabel("Late %")
ax[1].set_ylabel("Avg review")
save("10_seller_analysis")
print(f"Top 20% of sellers generate {100 * cum.iloc[int(len(cum) * .2)]:.1f}% of revenue; "
      f"top 10% generate {100 * cum.iloc[int(len(cum) * .1)]:.1f}%")
print("Problem sellers (>=50 orders, highest late %):\n", sv.query("orders >= 50").sort_values("late", ascending=False).head(5).round(1))

# %% 15. Payments
pt = pay.groupby("payment_type").agg(payments=("order_id", "size"), value=("payment_value", "sum"))
pt["share_pct"] = 100 * pt["value"] / pt["value"].sum()
fig, ax = plt.subplots(1, 2, figsize=(12, 4))
pt["share_pct"].sort_values().plot.barh(ax=ax[0], color=BLUE)
ax[0].set_title("Payment value share by method (%)")
cc = pay[pay["payment_type"] == "credit_card"]
sns.barplot(x=cc["payment_installments"].clip(upper=12), y=cc["payment_value"], color=BLUE, ax=ax[1], errorbar=None)
ax[1].set_title("Avg credit-card payment by instalments (12 = 12+)")
save("11_payments")

# %% 16. Customers: repeat behaviour and RFM
cust = (om[om["order_status"] != "canceled"]
        .groupby("customer_unique_id")
        .agg(orders=("order_id", "count"), spend=("items_price", "sum"),
             last=("order_purchase_timestamp", "max")))
print(f"Repeat customers: {100 * (cust['orders'] > 1).mean():.2f}%  "
      f"(they place {100 * cust.loc[cust['orders'] > 1, 'orders'].sum() / cust['orders'].sum():.1f}% of orders)")
ref = om["order_purchase_timestamp"].max() + pd.Timedelta(days=1)
cust["recency"] = (ref - cust["last"]).dt.days
cust["R"] = pd.qcut(cust["recency"], 4, labels=[4, 3, 2, 1]).astype(int)
cust["F"] = np.where(cust["orders"] > 1, 4, 1)
cust["M"] = pd.qcut(cust["spend"].rank(method="first"), 4, labels=[1, 2, 3, 4]).astype(int)
cust["segment"] = np.select(
    [(cust.R >= 3) & (cust.F == 4), (cust.R >= 3) & (cust.M >= 3), cust.R == 1],
    ["Loyal", "Recent high-value", "Lapsed"], default="Regular")
print(cust["segment"].value_counts(normalize=True).mul(100).round(1))

first = (om[om["is_valid_delivery"]].sort_values("order_purchase_timestamp")
         .groupby("customer_unique_id").agg(first_late=("is_late", "first"), n=("order_id", "count")))
first["repeat"] = first["n"] > 1
print("Repeat rate after first order late vs on time (%):\n",
      (100 * first.groupby("first_late")["repeat"].mean()).round(2))

# %% 17. Correlations and freight drivers
num = valid[["delivery_days", "delivery_delay_days", "estimated_delivery_days", "approval_hours",
             "items_price", "items_freight", "item_count", "review_score"]].dropna()
fig, ax = plt.subplots(figsize=(8, 6))
sns.heatmap(num.corr(method="spearman"), annot=True, fmt=".2f", cmap="RdBu_r", center=0, ax=ax)
ax.set_title("Spearman correlation - delivery metrics")
save("12_correlation")

single = it.merge(valid[["order_id", "delivery_days"]], on="order_id")
single = single[single.groupby("order_id")["order_id"].transform("size") == 1]
print("Freight vs weight/volume (Spearman):",
      single[["freight_value", "product_weight_g", "product_volume_cm3", "delivery_days"]].corr(method="spearman")
      ["freight_value"].round(2).to_dict())

# %% 18. Key insights summary
late_pct = 100 * valid["is_late"].mean()
print(f"""
KEY INSIGHTS
1. {late_pct:.1f}% of deliveries arrive after the promised date, yet orders arrive on average
   {-valid['delivery_delay_days'].mean():.1f} days before it: estimates are padded, but the tail is the problem.
2. Late orders score {late_r.mean():.2f} vs {ontime_r.mean():.2f} for on-time orders; {band['low'].iloc[-1]:.0f}% of 15+ day late orders get 1-2 stars.
3. Carrier transit is the longest stage ({stages.iloc[2]:.1f} days) vs seller handling ({stages.iloc[1]:.1f} days).
4. Cross-state orders take {route.loc['Different state','days']:.1f} days vs {route.loc['Same state','days']:.1f} for same-state.
5. Revenue is concentrated: top 10% of sellers earn {100 * cum.iloc[int(len(cum) * .1)]:.0f}% of revenue.
6. Figures saved in: {FIG}
""")
