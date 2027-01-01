# E-commerce Operations and Delivery Performance Analysis

![Python](https://img.shields.io/badge/Python-pandas%20%7C%20seaborn-3776AB?logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-SQLite-003B57?logo=sqlite&logoColor=white)
![Power BI](https://img.shields.io/badge/Power%20BI-dashboard%20design-F2C811?logo=powerbi&logoColor=black)
![License](https://img.shields.io/badge/code-MIT-green)

End-to-end analysis of the **Olist Brazilian e-commerce marketplace (2016-2018)**: how fast orders are delivered, how often they are late, and how lateness hurts customer reviews. The project covers data cleaning, SQL analysis, Python EDA, a five-page dashboard design and a written report.

> **Headline result:** 8.1% of delivered orders arrive late, and late orders score **2.57** on average against **4.30** for on-time orders. Once an order is 4+ days late, 59-76% of its reviews are 1-2 stars.

## Dashboard

*Dashboard pages are Python-rendered images of the intended Power BI layout, built from the cleaned tables.*

![Executive Overview](dashboard/01_executive_overview.png)
![Delivery Performance](dashboard/02_delivery_performance.png)

<details>
<summary>More dashboard pages</summary>

![Customer Satisfaction](dashboard/03_customer_satisfaction.png)
![Sellers and Products](dashboard/04_sellers_products.png)
![Geography](dashboard/05_geography.png)

</details>

## Business Questions
1. How long do orders take to be approved, shipped and delivered compared with the promised date?
2. How large is the late-delivery problem, and where is it concentrated (month, state, seller, category)?
3. How does delivery performance affect review scores and repeat purchase?
4. What do revenue, volume, freight and payment behaviour look like over time?
5. Which sellers and categories drive revenue, and which drive service problems?

## Key Findings
| Area | Finding |
|---|---|
| Scale | 99,441 orders, 96,096 unique customers, GMV R$ 13.59 M, average order value R$ 138 |
| Delivery | Avg 12.6 days vs 23.7 promised; **8.1% late**; worst months Mar-2018 (21%), Feb-2018 (16%), Nov-2017 (14%) |
| Where time goes | Carrier transit 9.3 days, seller handling 2.8 days, approval 0.4 days |
| Geography | Cross-state orders take 15.2 days vs 7.9 same-state; highest late rates in AL (24%), MA (20%), PI (16%), CE (15%) |
| Satisfaction | Avg review 4.09; late orders 2.57 vs on-time 4.30 (Mann-Whitney p < 0.001) |
| Sellers | Top 10% of sellers earn 68% of revenue; 23 of 627 sellers (30+ orders) have late rates above 20% |
| Freight | 25-29% of item price for electronics and furniture categories |
| Retention | Only 3.1% of customers order again; 2.5% repeat rate after a late first order vs 3.0% after an on-time one |

Full write-up: [`Olist_Delivery_Performance_Report.pdf`](Olist_Delivery_Performance_Report.pdf) (also available as `.docx`). Recommendations are in [`docs/insights_and_recommendations.md`](docs/insights_and_recommendations.md).

## Repository Structure
```
├── data/
│   ├── raw/                  put the 9 Kaggle CSVs here (not committed)
│   ├── cleaned/              created by clean_data.py (cleaning_log.csv is committed)
│   └── sample/               small samples for a quick look
├── scripts/
│   ├── clean_data.py             1. clean all tables, build orders_master
│   ├── load_to_sqlite.py         2. build olist.db from the cleaned CSVs
│   ├── eda.py                    4. Python EDA, saves charts to figures/
│   └── build_dashboard_images.py 5. render the 5 dashboard pages
├── sql/analysis_queries.sql  3. 29 business queries
├── dashboard/                dashboard page images
├── figures/                  EDA charts
├── docs/                     data dictionary, insights, GitHub/resume notes
├── Olist_Delivery_Performance_Report.pdf / .docx
├── requirements.txt
└── LICENSE
```

## How to Run
```bash
git clone https://github.com/GK3210/olist-delivery-performance-analysis.git
cd olist-delivery-performance-analysis
pip install -r requirements.txt

# 1. Download the dataset from Kaggle into data/raw/ (see data/raw/README.md)
python scripts/clean_data.py          # raw -> data/cleaned + cleaning_log.csv
python scripts/load_to_sqlite.py      # creates olist.db
# 3. Open olist.db in DB Browser for SQLite / DBeaver and run sql/analysis_queries.sql
python scripts/eda.py                 # prints insights, saves figures/
python scripts/build_dashboard_images.py
```

## Data Cleaning Summary
Every step is logged in [`data/cleaned/cleaning_log.csv`](data/cleaned/cleaning_log.csv).

| Table | Issue | Action |
|---|---|---|
| customers, sellers, geolocation | Zip prefixes stored as numbers (leading zeros lost); inconsistent city text | Padded to 5 characters, normalised city names |
| geolocation | 279,669 duplicate rows, 33 points outside Brazil, many rows per zip | Removed; aggregated to one row per zip (1,000,163 to 19,010 rows) |
| products | 610 products without category; 4 with weight 0 g; misspelt columns | Category set to "unknown", weight to blank, columns renamed |
| category_translation | 2 categories missing | Added manually |
| order_payments | 3 `not_defined` rows with value 0; 2 card payments with 0 instalments | Dropped / set to 1 |
| order_reviews | Repeated review ids and several reviews per order (1,129 rows) | Kept latest review per order |
| orders | Text timestamps; 8 delivered orders with no delivery date; 166 pickups before purchase; 23 deliveries before pickup | Converted; **flagged, not deleted** |
| orders | No performance metrics | Added `delivery_days`, `delivery_delay_days`, `is_late`, `approval_hours`, etc. |
| orders_master | Need one joined table | Built one-row-per-order table (99,441 rows) |

Notes for analysis: delivery KPIs use only `is_valid_delivery = True` (96,447 orders); trend charts use Jan-2017 to Aug-2018; use `customer_unique_id` (not `customer_id`) for repeat-customer analysis. See the [data dictionary](docs/data_dictionary.md).

## Tools
Python (pandas, NumPy, matplotlib, seaborn, SciPy), SQL (SQLite, standard SQL with notes for MySQL/PostgreSQL), Power BI (dashboard design), Excel.

## Limitations
Data covers 2016-2018 only; lateness and low reviews are associated but not proven causal; geolocation is approximate at zip-prefix level; dashboard images are renderings, not an interactive `.pbix`.

## Author
**Gautam Kurpatwar** - [GitHub](https://github.com/GK3210) | [LinkedIn](https://www.linkedin.com/in/gautam-kurpatwar-98268138a)

## Acknowledgements
Dataset: *Brazilian E-Commerce Public Dataset by Olist* (Kaggle). Code is MIT licensed; the dataset has its own licence.
