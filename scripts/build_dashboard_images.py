"""
Renders 5 Power BI-style dashboard pages (PNG, 1920x1080) from the cleaned Olist data.
These are image mock-ups of the intended Power BI report layout (same KPIs / visuals
you would build in Power BI Desktop) - they are NOT a .pbix file.

Run:  python scripts/build_dashboard_images.py   ->  dashboard/*.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch, Rectangle

ROOT = Path(__file__).resolve().parent.parent
CLEAN, OUT = ROOT / "data" / "cleaned", ROOT / "dashboard"
OUT.mkdir(exist_ok=True)

# ---- palette (Power BI-like) ----
NAVY, TEAL, YEL, RED, GREY, BG, GREEN = "#1f2a44", "#01b8aa", "#f2c80f", "#fd625e", "#8a94a6", "#eef0f4", "#3aa655"
BLUE = "#2f6db5"
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#c9ced8", "axes.labelcolor": "#444", "xtick.color": "#555",
                     "ytick.color": "#555", "axes.titlesize": 12, "axes.titleweight": "bold",
                     "axes.titlecolor": "#222", "axes.titlelocation": "left"})

# ------------------------------------------------------------------ data
dc = ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
      "order_delivered_customer_date", "order_estimated_delivery_date"]
om = pd.read_csv(CLEAN / "orders_master_clean.csv", parse_dates=dc)
items = pd.read_csv(CLEAN / "order_items_clean.csv")
prod = pd.read_csv(CLEAN / "products_clean.csv")
sell = pd.read_csv(CLEAN / "sellers_clean.csv")
pay = pd.read_csv(CLEAN / "order_payments_clean.csv")
geo = pd.read_csv(CLEAN / "geolocation_clean.csv", dtype={"geolocation_zip_code_prefix": str})
rev = pd.read_csv(CLEAN / "order_reviews_clean.csv", low_memory=False)
om["is_valid_delivery"] = om["is_valid_delivery"].astype(bool)
v = om[om["is_valid_delivery"]].copy()
v["is_late"] = v["is_late"].astype(bool)
trend = om[om["purchase_year_month"].between("2017-01", "2018-08")]
vt = v[v["purchase_year_month"].between("2017-01", "2018-08")]

TOTAL_ORD, GMV = len(om), om["items_price"].sum()
AOV = om.loc[om["item_count"] > 0, "items_price"].mean()
REV = om["review_score"].mean()
LATE = 100 * v["is_late"].mean()
DAYS = v["delivery_days"].mean()


# ---------------------------------------------------------------- helpers
def page(title, subtitle):
    fig = plt.figure(figsize=(19.2, 10.8), dpi=100, facecolor=BG)
    base = fig.add_axes([0, 0, 1, 1]); base.set_xlim(0, 1); base.set_ylim(0, 1); base.axis("off")
    base.add_patch(Rectangle((0, .94), 1, .06, color=NAVY))
    base.text(.015, .97, title, color="white", fontsize=22, fontweight="bold", va="center")
    base.text(.985, .97, subtitle, color="#cdd5e6", fontsize=12, va="center", ha="right")
    # slicer pills
    for i, t in enumerate(["Year: 2017-2018", "State: All", "Order status: All", "Category: All"]):
        x = .015 + i * .128
        base.add_patch(FancyBboxPatch((x, .895), .12, .033, boxstyle="round,pad=0.002,rounding_size=0.01",
                                      fc="white", ec="#c9ced8", lw=1))
        base.text(x + .06, .9115, t, ha="center", va="center", fontsize=10.5, color="#444")
    return fig, base


def panel(fig, rect, title=None, left=.08, bottom=.14, height=.68):
    """white card panel + axes inside it; rect = [l,b,w,h] in fig fractions"""
    l, b, w, h = rect
    bg = fig.add_axes([l, b, w, h]); bg.axis("off"); bg.set_zorder(0)
    bg.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.02", fc="white", ec="#dfe3ea",
                                transform=bg.transAxes, lw=1))
    ax = fig.add_axes([l + left * w, b + bottom * h, (.965 - left) * w, height * h])
    ax.set_zorder(1)
    if title:
        ax.set_title(title, pad=14)
    return ax


def card(base, x, y, w, h, label, value, sub=None, color=TEAL):
    base.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.002,rounding_size=0.008",
                                  fc="white", ec="#dfe3ea", lw=1))
    base.add_patch(Rectangle((x, y), .0045, h, color=color))
    base.text(x + .014, y + h * .72, label, fontsize=11, color=GREY, va="center")
    base.text(x + .014, y + h * .36, value, fontsize=25, fontweight="bold", color="#1b1b1b", va="center")
    if sub:
        base.text(x + w - .01, y + h * .36, sub, fontsize=10, color=color, ha="right", va="center", fontweight="bold")


def kpi_row(base, items_, y=.795, h=.085):
    n = len(items_)
    w = (.97 - (n - 1) * .008) / n
    for i, it in enumerate(items_):
        card(base, .015 + i * (w + .008), y, w, h, *it)


def fmt_k(x):
    return f"{x/1e6:.2f}M" if x >= 1e6 else f"{x/1e3:.0f}K"


def save(fig, name):
    fig.savefig(OUT / name, dpi=100, facecolor=BG)
    plt.close(fig)
    print("saved", name)


# ============================================================ PAGE 1 : EXECUTIVE OVERVIEW
fig, base = page("Executive Overview", "E-commerce Operations & Delivery Performance  |  Olist 2016-2018")
kpi_row(base, [
    ("Total Orders", f"{TOTAL_ORD:,}", None, BLUE),
    ("GMV (R$)", f"{GMV/1e6:.2f}M", None, TEAL),
    ("Avg Order Value", f"R$ {AOV:,.0f}", None, YEL),
    ("Avg Review Score", f"{REV:.2f} / 5", None, GREEN),
    ("On-Time Delivery", f"{100-LATE:.1f}%", f"Late {LATE:.1f}%", GREEN),
    ("Avg Delivery Days", f"{DAYS:.1f}", f"Promised {v['estimated_delivery_days'].mean():.1f}", RED),
])
mo = trend.groupby("purchase_year_month").agg(orders=("order_id", "count"), gmv=("items_price", "sum"))
ax = panel(fig, [.015, .40, .60, .375], "Monthly GMV (bars) and Orders (line)")
ax.bar(range(len(mo)), mo["gmv"] / 1e3, color=TEAL)
ax.set_xticks(range(len(mo))); ax.set_xticklabels(mo.index, rotation=70, fontsize=9)
ax.set_ylabel("GMV (R$ K)")
a2 = ax.twinx(); a2.plot(range(len(mo)), mo["orders"], color=NAVY, marker="o", lw=2); a2.set_ylabel("Orders")
a2.spines["right"].set_visible(True)
ax.annotate("Black Friday\nNov-2017", xy=(10, mo["gmv"].iloc[10] / 1e3), xytext=(6.2, mo["gmv"].max() / 1e3 * .95),
            arrowprops=dict(arrowstyle="->", color=RED), color=RED, fontsize=10, fontweight="bold")

stt = om["order_status"].value_counts()
ax = panel(fig, [.625, .40, .36, .375], "Order status")
main = stt.head(4); other = stt.iloc[4:].sum()
vals = list(main.values) + [other]; labs = list(main.index) + ["other"]
ax.pie(vals, labels=None, colors=[TEAL, BLUE, YEL, RED, GREY], startangle=90, wedgeprops=dict(width=.38, edgecolor="white"))
ax.text(0, 0, f"{100*stt.iloc[0]/stt.sum():.1f}%\ndelivered", ha="center", va="center", fontsize=14, fontweight="bold")
ax.legend([f"{l} ({100*x/sum(vals):.1f}%)" for l, x in zip(labs, vals)], loc="center left", bbox_to_anchor=(1, .5), frameon=False, fontsize=10)

st = om.groupby("customer_state")["items_price"].sum().sort_values(ascending=False).head(10)[::-1]
ax = panel(fig, [.015, .03, .40, .35], "Top 10 states by GMV (R$)", left=.06)
ax.barh(st.index, st.values / 1e3, color=BLUE)
for i, x in enumerate(st.values):
    ax.text(x / 1e3 + 8, i, f"{x/1e3:,.0f}K", va="center", fontsize=9)
ax.set_xlim(0, st.max() / 1e3 * 1.15)

pt = pay.groupby("payment_type")["payment_value"].sum().sort_values()
ax = panel(fig, [.425, .03, .27, .35], "Payment value by method")
ax.barh([p.replace("_", " ") for p in pt.index], pt.values / pt.sum() * 100, color=[GREY, GREY, YEL, TEAL, BLUE][-len(pt):])
for i, x in enumerate(pt.values / pt.sum() * 100):
    ax.text(x + 1, i, f"{x:.1f}%", va="center", fontsize=10)
ax.set_xlim(0, 90)

cat = (items.merge(prod[["product_id", "product_category_name_english"]], on="product_id")
            .groupby("product_category_name_english")["price"].sum().sort_values(ascending=False).head(8)[::-1])
ax = panel(fig, [.705, .03, .28, .35], "Top 8 categories by revenue", left=.30)
ax.barh([c.replace("_", " ") for c in cat.index], cat.values / 1e3, color=NAVY)
ax.tick_params(axis="y", labelsize=9)
save(fig, "01_executive_overview.png")

# ============================================================ PAGE 2 : DELIVERY PERFORMANCE
fig, base = page("Delivery Performance", "Actual vs promised delivery  |  valid delivered orders only")
st_ = v[~v["flag_carrier_before_purchase"].astype(bool)]
kpi_row(base, [
    ("Delivered Orders", f"{len(v):,}", None, BLUE),
    ("Avg Delivery Days", f"{DAYS:.1f}", None, TEAL),
    ("Avg Promised Days", f"{v['estimated_delivery_days'].mean():.1f}", None, YEL),
    ("Late Delivery %", f"{LATE:.1f}%", None, RED),
    ("Avg Delay When Late", f"{v.loc[v.is_late,'delivery_delay_days'].mean():.1f} d", None, RED),
    ("Avg Approval Time", f"{v['approval_hours'].mean():.1f} h", None, GREY),
])
m6 = vt.groupby("purchase_year_month").agg(late=("is_late", lambda s: 100 * s.mean()), days=("delivery_days", "mean"))
ax = panel(fig, [.015, .40, .50, .375], "Late % (bars) and avg delivery days (line) by month")
ax.bar(range(len(m6)), m6["late"], color=[RED if x > 14 else "#f4a3a1" for x in m6["late"]])
ax.set_xticks(range(len(m6))); ax.set_xticklabels(m6.index, rotation=70, fontsize=9); ax.set_ylabel("Late %")
a2 = ax.twinx(); a2.plot(range(len(m6)), m6["days"], color=NAVY, marker="o", lw=2)
a2.spines["right"].set_visible(True)

bins = [-np.inf, 0, 3, 7, 14, np.inf]; lab = ["On time", "1-3 d late", "4-7 d late", "8-14 d late", "15+ d late"]
v["band"] = pd.cut(v["delivery_delay_days"], bins=bins, labels=lab)
bd = v["band"].value_counts().reindex(lab)
late_bd = bd.iloc[1:]
ax = panel(fig, [.525, .40, .22, .375], "Late orders by delay band")
ax.bar(range(4), late_bd.values, color=[YEL, "#f79a4a", RED, "#a61e1e"])
ax.set_xticks(range(4)); ax.set_xticklabels(lab[1:], rotation=25, fontsize=9)
for i, x in enumerate(late_bd.values):
    ax.text(i, x + 40, f"{x:,}\n({100*x/bd.sum():.1f}%)", ha="center", fontsize=9)
ax.set_ylim(0, late_bd.max() * 1.25)

st2 = st_.dropna(subset=["order_approved_at", "order_delivered_carrier_date"])
day = 86400
stg = pd.Series({
    "Purchase to approval": (st2["order_approved_at"] - st2["order_purchase_timestamp"]).dt.total_seconds().mean() / day,
    "Approval to carrier": (st2["order_delivered_carrier_date"] - st2["order_approved_at"]).dt.total_seconds().mean() / day,
    "Carrier to customer": (st2["order_delivered_customer_date"] - st2["order_delivered_carrier_date"]).dt.total_seconds().mean() / day,
})
ax = panel(fig, [.755, .40, .23, .375], "Avg days per stage")
ax.barh(stg.index[::-1], stg.values[::-1], color=[RED, BLUE, GREY])
for i, x in enumerate(stg.values[::-1]):
    ax.text(x + .15, i, f"{x:.1f}d", va="center", fontsize=11, fontweight="bold")
ax.set_xlim(0, 11.5)

sd = (vt.groupby("customer_state").agg(n=("order_id", "count"), late=("is_late", lambda s: 100 * s.mean()),
                                      days=("delivery_days", "mean")).query("n>=300").sort_values("late"))
ax = panel(fig, [.015, .03, .45, .35], "Late % by customer state (min 300 orders)")
ax.bar(sd.index, sd["late"], color=[RED if x > 12 else TEAL for x in sd["late"]])
ax.axhline(LATE, color=NAVY, ls="--", lw=1.2); ax.text(0, LATE + .6, f"Avg {LATE:.1f}%", fontsize=9, color=NAVY)
ax.tick_params(axis="x", labelsize=9)

s_state = sell.set_index("seller_id")["seller_state"]
fs = items.drop_duplicates("order_id").set_index("order_id")["seller_id"].map(s_state)
v["route"] = np.where(v["order_id"].map(fs) == v["customer_state"], "Same state", "Different state")
rt = v.groupby("route").agg(days=("delivery_days", "mean"), late=("is_late", lambda s: 100 * s.mean()))
ax = panel(fig, [.475, .03, .22, .35], "Same-state vs cross-state")
x = np.arange(2)
ax.bar(x - .2, rt["days"], .4, color=BLUE, label="Avg days"); ax.bar(x + .2, rt["late"], .4, color=RED, label="Late %")
ax.set_xticks(x); ax.set_xticklabels(rt.index, fontsize=10); ax.legend(frameon=False, fontsize=9)
for i, (d, l) in enumerate(zip(rt["days"], rt["late"])):
    ax.text(i - .2, d + .3, f"{d:.1f}", ha="center", fontsize=9); ax.text(i + .2, l + .3, f"{l:.1f}%", ha="center", fontsize=9)

ax = panel(fig, [.705, .03, .28, .35], "Delivery days distribution")
ax.hist(v["delivery_days"].clip(upper=50), bins=50, color=BLUE)
ax.axvline(v["delivery_days"].median(), color=RED, ls="--"); ax.text(v["delivery_days"].median() + .8, ax.get_ylim()[1] * .85,
                                                                  f"Median {v['delivery_days'].median():.1f}d", color=RED, fontsize=10)
save(fig, "02_delivery_performance.png")

# ============================================================ PAGE 3 : CUSTOMER SATISFACTION
fig, base = page("Customer Satisfaction", "Reviews and their link to delivery performance")
late_r = v.loc[v.is_late, "review_score"].mean(); on_r = v.loc[~v.is_late, "review_score"].mean()
low_pct = 100 * (rev["review_score"] <= 2).mean()
kpi_row(base, [
    ("Reviews Collected", f"{len(rev):,}", None, BLUE),
    ("Avg Review Score", f"{REV:.2f}", None, GREEN),
    ("5-Star Reviews", f"{100*(rev.review_score==5).mean():.1f}%", None, TEAL),
    ("1-2 Star Reviews", f"{low_pct:.1f}%", None, RED),
    ("Score: On-Time", f"{on_r:.2f}", None, GREEN),
    ("Score: Late", f"{late_r:.2f}", f"-{on_r-late_r:.2f}", RED),
])
rd = rev["review_score"].value_counts().sort_index()
ax = panel(fig, [.015, .40, .30, .375], "Review score distribution")
ax.bar(rd.index.astype(str), rd.values, color=[RED, "#f79a4a", YEL, "#8bd17c", GREEN])
for i, x in enumerate(rd.values):
    ax.text(i, x + 600, f"{100*x/rd.sum():.0f}%", ha="center", fontsize=10)
ax.set_xlabel("Stars")

bs = v.groupby("band", observed=True).agg(r=("review_score", "mean"), low=("review_score", lambda s: 100 * (s <= 2).mean()))
ax = panel(fig, [.325, .40, .33, .375], "Avg review and % 1-2 star by delay band")
ax.bar(range(5), bs["r"], color=BLUE); ax.set_ylim(0, 5)
ax.set_xticks(range(5)); ax.set_xticklabels(lab, rotation=20, fontsize=9)
a2 = ax.twinx(); a2.plot(range(5), bs["low"], color=RED, marker="o", lw=2.5); a2.set_ylim(0, 100)
a2.spines["right"].set_visible(True)
for i, x in enumerate(bs["low"]):
    a2.text(i, x + 4, f"{x:.0f}%", color=RED, ha="center", fontsize=9, fontweight="bold")

ms = om[om["purchase_year_month"].between("2017-01", "2018-08")].groupby("purchase_year_month")["review_score"].mean()
ax = panel(fig, [.665, .40, .32, .375], "Avg review score by month")
ax.plot(range(len(ms)), ms.values, color=TEAL, marker="o", lw=2.5)
ax.set_xticks(range(len(ms))); ax.set_xticklabels(ms.index, rotation=70, fontsize=8); ax.set_ylim(3.4, 4.5)
ax.axhline(REV, color=GREY, ls="--"); 

sr = v.groupby("customer_state").agg(n=("order_id", "count"), r=("review_score", "mean")).query("n>=300").sort_values("r")
ax = panel(fig, [.015, .03, .40, .35], "Avg review by state (lowest first)")
ax.bar(sr.index, sr["r"], color=[RED if x < 3.95 else TEAL for x in sr["r"]]); ax.set_ylim(3.5, 4.4)
ax.tick_params(axis="x", labelsize=9)

cq = (items.merge(prod[["product_id", "product_category_name_english"]], on="product_id")
           .merge(v[["order_id", "review_score"]], on="order_id")
           .groupby("product_category_name_english").agg(n=("order_id", "nunique"), r=("review_score", "mean"))
           .query("n>=300").sort_values("r").head(8)[::-1])
ax = panel(fig, [.425, .03, .30, .35], "Lowest-rated categories (min 300 orders)", left=.30)
ax.barh([c.replace("_", " ") for c in cq.index], cq["r"], color=RED); ax.set_xlim(3, 4.2); ax.tick_params(axis="y", labelsize=9)
for i, x in enumerate(cq["r"]):
    ax.text(x + .01, i, f"{x:.2f}", va="center", fontsize=9)

ct = om.dropna(subset=["review_score"]).groupby("review_score")["has_comment"].mean() * 100
ax = panel(fig, [.735, .03, .25, .35], "% of reviews with a comment")
ax.bar(ct.index.astype(int).astype(str), ct.values, color=NAVY); ax.set_xlabel("Stars")
for i, x in enumerate(ct.values):
    ax.text(i, x + 1, f"{x:.0f}%", ha="center", fontsize=9)
save(fig, "03_customer_satisfaction.png")

# ============================================================ PAGE 4 : SELLERS & PRODUCTS
fig, base = page("Sellers & Products", "Revenue concentration, seller service quality and category mix")
srev = items.groupby("seller_id")["price"].sum().sort_values(ascending=False)
cum = srev.cumsum() / srev.sum()
kpi_row(base, [
    ("Active Sellers", f"{items['seller_id'].nunique():,}", None, BLUE),
    ("Products Sold", f"{items['product_id'].nunique():,}", None, TEAL),
    ("Items Sold", f"{len(items):,}", None, YEL),
    ("Avg Item Price", f"R$ {items['price'].mean():,.0f}", None, GREEN),
    ("Freight % of Price", f"{100*items['freight_value'].sum()/items['price'].sum():.1f}%", None, RED),
    ("Top 10% Sellers Share", f"{100*cum.iloc[int(len(cum)*.1)]:.0f}%", "of revenue", NAVY),
])
cat = (items.merge(prod[["product_id", "product_category_name_english"]], on="product_id")
            .groupby("product_category_name_english").agg(rev=("price", "sum"), fr=("freight_value", "sum"), n=("price", "size")))
top = cat.sort_values("rev", ascending=False).head(10)[::-1]
ax = panel(fig, [.015, .40, .34, .375], "Top 10 categories by revenue (R$ K)", left=.30)
ax.barh([c.replace("_", " ") for c in top.index], top["rev"] / 1e3, color=BLUE); ax.tick_params(axis="y", labelsize=9)
for i, x in enumerate(top["rev"]):
    ax.text(x / 1e3 + 6, i, f"{x/1e3:,.0f}", va="center", fontsize=9)
ax.set_xlim(0, top["rev"].max() / 1e3 * 1.15)

ax = panel(fig, [.365, .40, .30, .375], "Seller revenue Pareto")
xx = np.arange(1, len(cum) + 1) / len(cum) * 100
ax.plot(xx, cum.values * 100, color=TEAL, lw=3); ax.fill_between(xx, cum.values * 100, alpha=.15, color=TEAL)
ax.axvline(20, color=GREY, ls="--"); ax.text(21.5, 40, f"Top 20% = {100*cum.iloc[int(len(cum)*.2)]:.0f}%\nof revenue", fontsize=11, fontweight="bold", color=NAVY)
ax.set_xlabel("% of sellers"); ax.set_ylabel("Cumulative % revenue")

fr = cat.query("n>=300").assign(p=lambda d: 100 * d.fr / d.rev).sort_values("p", ascending=False).head(10)[::-1]
ax = panel(fig, [.675, .40, .31, .375], "Freight burden: freight % of price", left=.30)
ax.barh([c.replace("_", " ") for c in fr.index], fr["p"], color=RED); ax.tick_params(axis="y", labelsize=9)
for i, x in enumerate(fr["p"]):
    ax.text(x + .3, i, f"{x:.1f}%", va="center", fontsize=9)
ax.set_xlim(0, fr["p"].max() * 1.15)

sv = (items.merge(v[["order_id", "is_late", "review_score"]], on="order_id")
           .groupby("seller_id").agg(orders=("order_id", "nunique"), rev=("price", "sum"),
                                     late=("is_late", lambda s: 100 * s.mean()), r=("review_score", "mean")))
big = sv[sv["orders"] >= 30]
ax = panel(fig, [.015, .03, .40, .35], "Sellers (30+ orders): late % vs avg review")
ax.scatter(big["late"], big["r"], s=big["orders"] / 2.5, alpha=.45, color=BLUE, edgecolor="white")
ax.set_xlabel("Late %"); ax.set_ylabel("Avg review")

pr = sv.query("orders>=50").sort_values("late", ascending=False).head(8).reset_index()
ax = panel(fig, [.425, .03, .56, .35], "Watch-list: sellers with 50+ orders and highest late %")
ax.axis("off")
hdr = ["Seller ID", "Orders", "Revenue (R$)", "Late %", "Avg review"]
xs = [.0, .38, .52, .70, .84]
for x, h_ in zip(xs, hdr):
    ax.text(x, .98, h_, fontsize=11, fontweight="bold", color=NAVY, transform=ax.transAxes)
for i, r_ in pr.iterrows():
    y = .86 - i * .115
    ax.add_patch(Rectangle((-.01, y - .045), 1.02, .1, transform=ax.transAxes, color="#f5f7fa" if i % 2 == 0 else "white"))
    for x, t, c in zip(xs, [r_.seller_id[:14] + "...", f"{int(r_.orders)}", f"{r_.rev:,.0f}", f"{r_.late:.1f}%", f"{r_.r:.2f}"],
                       ["#222", "#222", "#222", RED, "#222"]):
        ax.text(x, y, t, fontsize=10.5, color=c, transform=ax.transAxes, va="center", fontweight="bold" if c == RED else None)
save(fig, "04_sellers_products.png")

# ============================================================ PAGE 5 : GEOGRAPHY
fig, base = page("Geography", "Where customers are and how long deliveries take")
cz = (v.assign(z=v["customer_zip_code_prefix"].astype(str).str.zfill(5)).groupby("z")
        .agg(days=("delivery_days", "mean"), n=("order_id", "count")).reset_index()
        .merge(geo, left_on="z", right_on="geolocation_zip_code_prefix"))
cz = cz[cz["n"] >= 2]
ax = panel(fig, [.015, .03, .42, .85], "Avg delivery days by customer zip prefix", bottom=.06, height=.84)
sc = ax.scatter(cz["geolocation_lng"], cz["geolocation_lat"], c=cz["days"].clip(upper=35), s=9, cmap="RdYlBu_r")
ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
cb = plt.colorbar(sc, ax=ax, shrink=.6, pad=.01); cb.set_label("Avg days (capped 35)")
ax.set_aspect("equal", adjustable="datalim")

ts = (v.groupby("customer_state").agg(orders=("order_id", "count"), gmv=("items_price", "sum"), days=("delivery_days", "mean"),
                                     late=("is_late", lambda s: 100 * s.mean()), r=("review_score", "mean"))
        .sort_values("gmv", ascending=False).head(14))
ax = panel(fig, [.445, .03, .54, .85], "Top 14 states: performance scorecard", bottom=.04, height=.86)
ax.axis("off")
cols = ["State", "Orders", "GMV (R$ K)", "Avg days", "Late %", "Avg review"]
xs = [.0, .14, .30, .50, .67, .82]
for x, h_ in zip(xs, cols):
    ax.text(x, .985, h_, fontsize=11.5, fontweight="bold", color=NAVY, transform=ax.transAxes)
for i, (s_, r_) in enumerate(ts.iterrows()):
    y = .915 - i * .063
    ax.add_patch(Rectangle((-.01, y - .028), 1.02, .06, transform=ax.transAxes, color="#f5f7fa" if i % 2 == 0 else "white"))
    cells = [s_, f"{int(r_.orders):,}", f"{r_.gmv/1e3:,.0f}", f"{r_.days:.1f}", f"{r_.late:.1f}%", f"{r_.r:.2f}"]
    for j, (x, t) in enumerate(zip(xs, cells)):
        col = "#222"
        if j == 4 and r_.late > 12: col = RED
        if j == 3 and r_.days > 18: col = RED
        if j == 4 and r_.late < 8: col = GREEN
        ax.text(x, y, t, fontsize=11, color=col, transform=ax.transAxes, va="center", fontweight="bold" if col != "#222" else None)
save(fig, "05_geography.png")
