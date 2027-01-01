# Insights and Recommendations

Source: SQL queries (`sql/analysis_queries.sql`) and Python EDA (`scripts/eda.py`) on the cleaned Olist data.
Delivery metrics use valid delivered orders only (96,447).

## Insights
1. **Late deliveries are a minority but costly.** 8.1% of deliveries are late, yet orders arrive 11.2 days earlier than promised on average. Estimates are generous overall; the late tail is the problem.
2. **Lateness drives bad reviews.** Average score is 4.30 for on-time orders and 2.57 for late orders. By delay band: 1-3 days late 3.77, 4-7 days 2.32, 8-14 days 1.74, 15+ days 1.71. The share of 1-2 star reviews jumps from 9% (on time) to 59-76% once an order is 4+ days late.
3. **Carrier transit is the longest stage.** 9.3 days in transit vs 2.8 days seller handling and 0.4 days approval.
4. **Distance matters.** Cross-state orders: 15.2 days and 9.3% late. Same-state: 7.9 days and 6.1% late. Highest state late rates (300+ orders): AL 23.9%, MA 19.7%, PI 16.0%, CE 15.3%, SE 15.2%, BA 14.0%, RJ 13.5%.
5. **Peaks hurt.** Worst months for late rate: March 2018 (21.4%), February 2018 (16.0%), November 2017 (14.3%, Black Friday).
6. **Revenue is concentrated.** Top 10% of sellers earn 68% of revenue, top 20% earn 83%. Among 627 sellers with 30+ orders, 73% have late rates under 10% but 23 are above 20%.
7. **Freight is heavy in some categories.** Freight as % of price: electronics 29%, living-room furniture 26%, drinks 26%, office furniture 25%. Office furniture is also the lowest-rated large category (3.52).
8. **Retention is weak.** 3.1% of customers order again. After a late first order the repeat rate is 2.5% vs 3.0% after an on-time one.
9. **Payments.** Credit card is 78% of payment value, boleto 18%, voucher 2.4%, debit card 1.4%.

## Recommendations
| # | Recommendation | Evidence |
|---|---|---|
| 1 | Calibrate delivery promises by state and route; review estimates for the north and north-east | Late rates of 15-24% in AL, MA, PI, CE |
| 2 | Target the carrier stage: regional carriers or fulfilment hubs for cross-state routes | Transit is 9.3 of 12.6 days |
| 3 | Put sellers with 50+ orders and a late rate above 20% on a watch-list with service targets | 23 sellers above 20% late |
| 4 | Add carrier capacity and monitoring in peak months and the weeks after | Nov, Feb and Mar late rates |
| 5 | Warn customers and offer goodwill when an order is heading toward 4+ days late | Review cliff at 4+ days late |
| 6 | Review shipping fees and carrier mix for electronics and furniture | Freight 25-29% of price |
| 7 | Test post-purchase and loyalty campaigns to lift repeat purchase | Repeat rate 3.1% |

## Caveats
- Association, not proof of cause: product quality and seller behaviour also influence reviews.
- 2016-2018 data; about 3% of orders fall outside delivery KPIs (undelivered, canceled or timestamp issues).
- Geolocation is approximate at zip-prefix level.
