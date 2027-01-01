# GitHub Profile Setup Notes

## Repository settings
**Repository name:** `olist-delivery-performance-analysis`

**About / description (under 350 characters):**
> End-to-end analysis of 99K Olist e-commerce orders: data cleaning, 29 SQL queries, Python EDA, 5-page dashboard design and report. Finds that 8.1% of deliveries are late and drive review scores from 4.30 to 2.57.

**Topics:** `data-analysis` `data-analytics` `python` `pandas` `sql` `sqlite` `power-bi` `dashboard` `eda` `data-cleaning` `e-commerce` `olist` `delivery-performance` `kpi-reporting` `mis-reporting`

**Website field:** link to the PDF report (raw GitHub link) or your LinkedIn post.

## First commit
```bash
cd olist_project
git init
git add .
git status            # check that data/raw and data/cleaned CSVs are NOT listed (they are git-ignored)
git commit -m "Add Olist delivery performance analysis: cleaning, SQL, EDA, dashboard, report"
git branch -M main
git remote add origin https://github.com/GK3210/olist-delivery-performance-analysis.git
git push -u origin main
```
Suggested follow-up commits (shows a real history): `Add data cleaning pipeline`, `Add SQL analysis`, `Add Python EDA`, `Add dashboard and report`.

## Checklist before you publish
- [ ] Open `README.md` on GitHub and confirm the dashboard images show
- [ ] Confirm `data/raw/` and `data/cleaned/` CSVs are not in the repo (only `cleaning_log.csv`, `data/raw/README.md`, `data/sample/`)
- [ ] Pin the repository on your profile (Profile > Customize your pins)
- [ ] Add the repository link to both resume versions
- [ ] Run the scripts once from a fresh clone to confirm the instructions work

## Profile README idea (github.com/GK3210/GK3210/README.md)
```markdown
### Hi, I'm Gautam Kurpatwar
Data analyst focused on MIS reporting, KPI dashboards and data cleaning. Tools: Excel (Power Query, Pivot, XLOOKUP), SQL, Power BI, Python (pandas).

**Featured projects**
- [E-commerce Operations and Delivery Performance Analysis](https://github.com/GK3210/olist-delivery-performance-analysis) - 99K orders, SQL + Python + dashboard
- HR Data Analytics - SQL / Excel / Power BI / Python
- Care Transition Efficiency Analytics - Python / Power BI

Mumbai, India | [LinkedIn](https://www.linkedin.com/in/gautam-kurpatwar-98268138a)
```

## Resume bullets
**Data Analyst version**
- Cleaned and modelled 9 relational tables (about 1.5 M rows) from the Olist e-commerce dataset in Python (pandas), fixing duplicates, invalid coordinates and timestamp errors, and building a one-row-per-order analytical table.
- Wrote 29 SQL queries (CTEs, window functions, joins) on delivery performance, sellers, categories, payments and customer retention.
- Ran Python EDA with hypothesis tests (Mann-Whitney, Spearman) showing late deliveries (8.1% of orders) cut average review scores from 4.30 to 2.57.
- Identified regional and seller hotspots: cross-state orders take 15.2 vs 7.9 days, and the top 10% of sellers earn 68% of revenue.
- Designed a 5-page KPI dashboard (executive, delivery, satisfaction, sellers, geography) and delivered a written report with recommendations.

**MIS Executive version**
- Built an end-to-end MIS reporting workflow on 99K orders: data cleaning, validation flags, KPI definitions (on-time %, late %, average delay, review score, AOV) and a cleaning log for audit.
- Produced a 5-page management dashboard design and a PDF/Word report covering delivery performance, customer satisfaction, seller performance and regional trends.
- Used SQL and Python to automate KPI calculation, replacing manual spreadsheet work with a repeatable pipeline.
- Highlighted that carrier transit takes 9.3 of 12.6 delivery days and that 59-76% of reviews are 1-2 stars once an order is 4+ days late, supporting 7 recommendations.

Only list **Power BI** for this project if you build the interactive `.pbix` from the cleaned tables; until then, say "dashboard design" as above.

## LinkedIn post (draft)
> I just finished a data project analysing 99,000 e-commerce orders from Olist (Brazil).
> Key finding: only 8.1% of deliveries were late, but those orders scored 2.57 on average vs 4.30 for on-time ones. Once an order is 4+ days late, up to 76% of reviews are 1-2 stars.
> What I did: cleaned 9 tables in Python, wrote 29 SQL queries, ran EDA with statistical tests, designed a 5-page dashboard and wrote a full report.
> Code, report and dashboard: [GitHub link]
> #DataAnalytics #SQL #Python #PowerBI #DataAnalyst
