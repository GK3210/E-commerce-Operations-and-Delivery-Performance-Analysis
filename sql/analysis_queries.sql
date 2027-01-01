/* =====================================================================
   OLIST E-COMMERCE OPERATIONS & DELIVERY PERFORMANCE - SQL ANALYSIS
   Tables (from data/cleaned): orders_master, orders, order_items,
   order_payments, order_reviews, customers, sellers, products,
   category_translation, geolocation

   Tested on SQLite (run scripts/load_to_sqlite.py first).
   MySQL / PostgreSQL: queries are standard SQL; only the notes marked
   [DIALECT] need changing.

   Conventions
   - Delivery KPIs always use  is_valid_delivery = 1  (delivered, with a
     valid delivery date).
   - is_late is 1/0 (NULL for non-valid deliveries) so AVG(is_late) is the
     late rate.
   - Revenue (GMV) = SUM(price) from order_items; freight shown separately.
   - Trend analysis uses Jan-2017 .. Aug-2018 (other months are sparse).
   ===================================================================== */


/* ---------------------------------------------------------------------
   SECTION 1: EXECUTIVE KPIs
   --------------------------------------------------------------------- */

-- Q1. Headline KPIs
SELECT
    COUNT(*)                                                    AS total_orders,
    COUNT(DISTINCT customer_unique_id)                          AS unique_customers,
    ROUND(SUM(items_price), 0)                                  AS gmv,
    ROUND(SUM(items_price) / COUNT(CASE WHEN item_count > 0 THEN 1 END), 2) AS avg_order_value,
    ROUND(100.0 * SUM(items_freight) / SUM(items_price + items_freight), 2) AS freight_pct_of_total,
    ROUND(AVG(review_score), 2)                                 AS avg_review_score,
    ROUND(100.0 * SUM(CASE WHEN order_status = 'canceled' THEN 1 ELSE 0 END) / COUNT(*), 2) AS cancel_rate_pct
FROM orders_master;

-- Q2. Order status distribution
SELECT order_status,
       COUNT(*)                                       AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct
FROM orders_master
GROUP BY order_status
ORDER BY orders DESC;

-- Q3. Delivery KPIs (valid deliveries only)
SELECT
    COUNT(*)                                       AS delivered_orders,
    ROUND(AVG(approval_hours), 1)                  AS avg_approval_hours,
    ROUND(AVG(delivery_days), 1)                   AS avg_delivery_days,
    ROUND(AVG(estimated_delivery_days), 1)         AS avg_promised_days,
    ROUND(AVG(delivery_delay_days), 1)             AS avg_delay_days,   -- negative = early
    ROUND(100.0 * AVG(is_late), 2)                 AS late_pct,
    ROUND(100.0 * (1 - AVG(is_late)), 2)           AS on_time_pct
FROM orders_master
WHERE is_valid_delivery = 1;


/* ---------------------------------------------------------------------
   SECTION 2: TRENDS OVER TIME
   --------------------------------------------------------------------- */

-- Q4. Monthly orders, revenue, AOV, review score
SELECT purchase_year_month                         AS month,
       COUNT(*)                                    AS orders,
       ROUND(SUM(items_price), 0)                  AS gmv,
       ROUND(SUM(items_price) / COUNT(CASE WHEN item_count > 0 THEN 1 END), 2) AS avg_order_value,
       ROUND(AVG(review_score), 2)                 AS avg_review
FROM orders_master
WHERE purchase_year_month BETWEEN '2017-01' AND '2018-08'
GROUP BY purchase_year_month
ORDER BY month;

-- Q5. Month-over-month GMV growth
WITH monthly AS (
    SELECT purchase_year_month AS month, SUM(items_price) AS gmv
    FROM orders_master
    WHERE purchase_year_month BETWEEN '2017-01' AND '2018-08'
    GROUP BY purchase_year_month
)
SELECT month,
       ROUND(gmv, 0) AS gmv,
       ROUND(100.0 * (gmv - LAG(gmv) OVER (ORDER BY month)) / LAG(gmv) OVER (ORDER BY month), 1) AS mom_growth_pct
FROM monthly
ORDER BY month;

-- Q6. Monthly delivery performance (late % and avg delivery days)
SELECT purchase_year_month                         AS month,
       COUNT(*)                                    AS delivered_orders,
       ROUND(AVG(delivery_days), 1)                AS avg_delivery_days,
       ROUND(100.0 * AVG(is_late), 2)              AS late_pct
FROM orders_master
WHERE is_valid_delivery = 1
  AND purchase_year_month BETWEEN '2017-01' AND '2018-08'
GROUP BY purchase_year_month
ORDER BY month;

-- Q7. Orders by day of week and hour (when do customers buy?)
-- [DIALECT] SQLite uses strftime, MySQL uses DAYOFWEEK() and HOUR(), PostgreSQL uses EXTRACT(DOW FROM ...)
SELECT CASE strftime('%w', order_purchase_timestamp)
            WHEN '0' THEN '7-Sun' WHEN '1' THEN '1-Mon' WHEN '2' THEN '2-Tue'
            WHEN '3' THEN '3-Wed' WHEN '4' THEN '4-Thu' WHEN '5' THEN '5-Fri' ELSE '6-Sat' END AS weekday,
       COUNT(*) AS orders,
       ROUND(AVG(items_price), 2) AS avg_order_value
FROM orders_master
GROUP BY weekday
ORDER BY weekday;


/* ---------------------------------------------------------------------
   SECTION 3: DELIVERY PERFORMANCE DEEP-DIVE
   --------------------------------------------------------------------- */

-- Q8. Delay bands: how late are the late orders?
SELECT CASE
           WHEN delivery_delay_days <= 0  THEN '1. On time / early'
           WHEN delivery_delay_days <= 3  THEN '2. 1-3 days late'
           WHEN delivery_delay_days <= 7  THEN '3. 4-7 days late'
           WHEN delivery_delay_days <= 14 THEN '4. 8-14 days late'
           ELSE                                '5. 15+ days late'
       END AS delay_band,
       COUNT(*)                                       AS orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_of_orders,
       ROUND(AVG(review_score), 2)                    AS avg_review
FROM orders_master
WHERE is_valid_delivery = 1
GROUP BY delay_band
ORDER BY delay_band;

-- Q9. Late rate and delivery time by customer state (min 300 orders)
SELECT customer_state,
       COUNT(*)                                       AS delivered_orders,
       ROUND(AVG(delivery_days), 1)                   AS avg_delivery_days,
       ROUND(AVG(estimated_delivery_days), 1)         AS avg_promised_days,
       ROUND(100.0 * AVG(is_late), 2)                 AS late_pct,
       ROUND(AVG(review_score), 2)                    AS avg_review
FROM orders_master
WHERE is_valid_delivery = 1
GROUP BY customer_state
HAVING COUNT(*) >= 300
ORDER BY late_pct DESC;

-- Q10. Orders crossing states vs same-state (seller state vs customer state)
WITH order_seller AS (
    SELECT oi.order_id, MIN(s.seller_state) AS seller_state
    FROM order_items oi
    JOIN sellers s ON s.seller_id = oi.seller_id
    GROUP BY oi.order_id
)
SELECT CASE WHEN os.seller_state = om.customer_state THEN 'Same state' ELSE 'Different state' END AS route,
       COUNT(*)                                  AS orders,
       ROUND(AVG(om.delivery_days), 1)           AS avg_delivery_days,
       ROUND(100.0 * AVG(om.is_late), 2)         AS late_pct,
       ROUND(AVG(om.freight_share) * 100, 1)     AS avg_freight_share_pct
FROM orders_master om
JOIN order_seller os ON os.order_id = om.order_id
WHERE om.is_valid_delivery = 1
GROUP BY route;

-- Q11. Where does the time go? Average days per stage (valid deliveries)
SELECT ROUND(AVG((julianday(order_approved_at)          - julianday(order_purchase_timestamp))), 2)      AS purchase_to_approval_days,
       ROUND(AVG((julianday(order_delivered_carrier_date) - julianday(order_approved_at))), 2)           AS approval_to_carrier_days,
       ROUND(AVG((julianday(order_delivered_customer_date) - julianday(order_delivered_carrier_date))), 2) AS carrier_to_customer_days
FROM orders_master
WHERE is_valid_delivery = 1
  AND order_approved_at IS NOT NULL
  AND order_delivered_carrier_date IS NOT NULL
  AND flag_carrier_before_purchase = 0;   -- [DIALECT] SQLite uses julianday, MySQL uses DATEDIFF(), PostgreSQL subtracts dates directly

-- Q12. Is the estimate itself the problem? Late rate by promised-days band
SELECT CASE WHEN estimated_delivery_days < 15 THEN '1. <15 days'
            WHEN estimated_delivery_days < 25 THEN '2. 15-24 days'
            WHEN estimated_delivery_days < 35 THEN '3. 25-34 days'
            ELSE '4. 35+ days' END AS promised_band,
       COUNT(*)                          AS orders,
       ROUND(AVG(delivery_days), 1)      AS avg_actual_days,
       ROUND(100.0 * AVG(is_late), 2)    AS late_pct
FROM orders_master
WHERE is_valid_delivery = 1
GROUP BY promised_band
ORDER BY promised_band;


/* ---------------------------------------------------------------------
   SECTION 4: CUSTOMER SATISFACTION
   --------------------------------------------------------------------- */

-- Q13. Review score distribution
SELECT review_score,
       COUNT(*)                                       AS reviews,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct
FROM order_reviews
GROUP BY review_score
ORDER BY review_score DESC;

-- Q14. On-time vs late: average review and % of 1-2 star reviews
SELECT CASE WHEN is_late = 1 THEN 'Late' ELSE 'On time' END AS delivery,
       COUNT(*)                                              AS orders,
       ROUND(AVG(review_score), 2)                           AS avg_review,
       ROUND(100.0 * AVG(CASE WHEN review_score <= 2 THEN 1.0 ELSE 0 END), 2) AS pct_low_reviews
FROM orders_master
WHERE is_valid_delivery = 1 AND review_score IS NOT NULL
GROUP BY delivery;

-- Q15. Do unhappy customers write comments more often?
SELECT review_score,
       ROUND(100.0 * AVG(has_comment), 1) AS pct_with_comment
FROM orders_master
WHERE review_score IS NOT NULL
GROUP BY review_score
ORDER BY review_score;


/* ---------------------------------------------------------------------
   SECTION 5: PRODUCTS & CATEGORIES
   --------------------------------------------------------------------- */

-- Q16. Top 15 categories by revenue
SELECT p.product_category_name_english           AS category,
       COUNT(DISTINCT oi.order_id)               AS orders,
       COUNT(*)                                  AS items_sold,
       ROUND(SUM(oi.price), 0)                   AS revenue,
       ROUND(AVG(oi.price), 2)                   AS avg_price,
       ROUND(100.0 * SUM(oi.price) / SUM(SUM(oi.price)) OVER (), 2) AS revenue_share_pct
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
GROUP BY category
ORDER BY revenue DESC
LIMIT 15;

-- Q17. Category quality: avg review and late % (min 300 orders)
SELECT p.product_category_name_english           AS category,
       COUNT(DISTINCT om.order_id)               AS orders,
       ROUND(AVG(om.review_score), 2)            AS avg_review,
       ROUND(100.0 * AVG(om.is_late), 2)         AS late_pct
FROM order_items oi
JOIN products p        ON p.product_id = oi.product_id
JOIN orders_master om  ON om.order_id  = oi.order_id
WHERE om.is_valid_delivery = 1
GROUP BY category
HAVING COUNT(DISTINCT om.order_id) >= 300
ORDER BY avg_review ASC
LIMIT 15;

-- Q18. Freight burden by category: freight as % of price (min 300 items)
SELECT p.product_category_name_english           AS category,
       COUNT(*)                                  AS items,
       ROUND(AVG(oi.price), 2)                   AS avg_price,
       ROUND(AVG(oi.freight_value), 2)           AS avg_freight,
       ROUND(100.0 * SUM(oi.freight_value) / SUM(oi.price), 1) AS freight_pct_of_price
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
GROUP BY category
HAVING COUNT(*) >= 300
ORDER BY freight_pct_of_price DESC
LIMIT 15;


/* ---------------------------------------------------------------------
   SECTION 6: SELLERS
   --------------------------------------------------------------------- */

-- Q19. Top 15 sellers by revenue with service quality
SELECT s.seller_id, s.seller_state,
       COUNT(DISTINCT oi.order_id)                AS orders,
       ROUND(SUM(oi.price), 0)                    AS revenue,
       ROUND(AVG(om.review_score), 2)             AS avg_review,
       ROUND(100.0 * AVG(om.is_late), 2)          AS late_pct
FROM order_items oi
JOIN sellers s        ON s.seller_id = oi.seller_id
JOIN orders_master om ON om.order_id = oi.order_id
WHERE om.is_valid_delivery = 1
GROUP BY s.seller_id, s.seller_state
ORDER BY revenue DESC
LIMIT 15;

-- Q20. Problem sellers: >= 50 orders and the highest late rates
SELECT s.seller_id, s.seller_state,
       COUNT(DISTINCT oi.order_id)                AS orders,
       ROUND(100.0 * AVG(om.is_late), 2)          AS late_pct,
       ROUND(AVG(om.review_score), 2)             AS avg_review,
       ROUND(SUM(oi.price), 0)                    AS revenue
FROM order_items oi
JOIN sellers s        ON s.seller_id = oi.seller_id
JOIN orders_master om ON om.order_id = oi.order_id
WHERE om.is_valid_delivery = 1
GROUP BY s.seller_id, s.seller_state
HAVING COUNT(DISTINCT oi.order_id) >= 50
ORDER BY late_pct DESC
LIMIT 15;

-- Q21. Pareto: how concentrated is revenue? (share from top 10% of sellers)
WITH seller_rev AS (
    SELECT seller_id, SUM(price) AS revenue FROM order_items GROUP BY seller_id
), ranked AS (
    SELECT revenue,
           NTILE(10) OVER (ORDER BY revenue DESC) AS decile
    FROM seller_rev
)
SELECT decile,
       COUNT(*)                                          AS sellers,
       ROUND(SUM(revenue), 0)                            AS revenue,
       ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 2) AS revenue_share_pct
FROM ranked
GROUP BY decile
ORDER BY decile;

-- Q22. Sellers by state (supply concentration) vs customers by state (demand)
SELECT st.state, st.sellers, cu.customers,
       ROUND(1.0 * cu.customers / NULLIF(st.sellers, 0), 1) AS customers_per_seller
FROM (SELECT seller_state AS state, COUNT(*) AS sellers FROM sellers GROUP BY seller_state) st
LEFT JOIN (SELECT customer_state AS state, COUNT(DISTINCT customer_unique_id) AS customers
           FROM customers GROUP BY customer_state) cu ON cu.state = st.state
ORDER BY st.sellers DESC;


/* ---------------------------------------------------------------------
   SECTION 7: PAYMENTS
   --------------------------------------------------------------------- */

-- Q23. Payment method mix
SELECT payment_type,
       COUNT(*)                                       AS payments,
       ROUND(SUM(payment_value), 0)                   AS total_value,
       ROUND(AVG(payment_value), 2)                   AS avg_value,
       ROUND(100.0 * SUM(payment_value) / SUM(SUM(payment_value)) OVER (), 2) AS value_share_pct
FROM order_payments
GROUP BY payment_type
ORDER BY total_value DESC;

-- Q24. Instalments: order value by number of instalments (credit card)
SELECT CASE WHEN payment_installments = 1 THEN '1'
            WHEN payment_installments <= 3 THEN '2-3'
            WHEN payment_installments <= 6 THEN '4-6'
            WHEN payment_installments <= 10 THEN '7-10'
            ELSE '11+' END AS installments,
       COUNT(*)                          AS payments,
       ROUND(AVG(payment_value), 2)      AS avg_payment_value
FROM order_payments
WHERE payment_type = 'credit_card'
GROUP BY installments
ORDER BY MIN(payment_installments);


/* ---------------------------------------------------------------------
   SECTION 8: CUSTOMERS
   --------------------------------------------------------------------- */

-- Q25. Repeat customers (customer_unique_id, not customer_id)
WITH per_customer AS (
    SELECT customer_unique_id, COUNT(*) AS orders, SUM(items_price) AS spend
    FROM orders_master
    WHERE order_status <> 'canceled'
    GROUP BY customer_unique_id
)
SELECT CASE WHEN orders = 1 THEN '1 order' WHEN orders = 2 THEN '2 orders' ELSE '3+ orders' END AS segment,
       COUNT(*)                                       AS customers,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct_customers,
       ROUND(SUM(spend), 0)                           AS revenue
FROM per_customer
GROUP BY segment
ORDER BY segment;

-- Q26. Revenue and customers by state
SELECT customer_state,
       COUNT(DISTINCT customer_unique_id)             AS customers,
       COUNT(*)                                       AS orders,
       ROUND(SUM(items_price), 0)                     AS gmv,
       ROUND(100.0 * SUM(items_price) / SUM(SUM(items_price)) OVER (), 2) AS gmv_share_pct
FROM orders_master
GROUP BY customer_state
ORDER BY gmv DESC;

-- Q27. Does a bad first delivery reduce repeat purchase?
WITH first_order AS (
    SELECT customer_unique_id,
           order_id,
           is_late,
           ROW_NUMBER() OVER (PARTITION BY customer_unique_id ORDER BY order_purchase_timestamp) AS rn,
           COUNT(*)     OVER (PARTITION BY customer_unique_id) AS total_orders
    FROM orders_master
    WHERE is_valid_delivery = 1
)
SELECT CASE WHEN is_late = 1 THEN 'First order late' ELSE 'First order on time' END AS first_delivery,
       COUNT(*)                                          AS customers,
       ROUND(100.0 * AVG(CASE WHEN total_orders > 1 THEN 1.0 ELSE 0 END), 2) AS repeat_rate_pct
FROM first_order
WHERE rn = 1
GROUP BY first_delivery;


/* ---------------------------------------------------------------------
   SECTION 9: DATA QUALITY CHECKS (useful to show in the project)
   --------------------------------------------------------------------- */

-- Q28. Orders with items missing / payment mismatch
SELECT
    SUM(CASE WHEN item_count = 0 THEN 1 ELSE 0 END)                                    AS orders_without_items,
    SUM(CASE WHEN payment_value IS NULL THEN 1 ELSE 0 END)                             AS orders_without_payment,
    SUM(CASE WHEN ABS(payment_value - (items_price + items_freight)) > 1 THEN 1 ELSE 0 END) AS payment_vs_items_gap_over_1
FROM orders_master;

-- Q29. Flagged timestamp anomalies kept in the data
SELECT SUM(flag_delivered_missing_date)   AS delivered_no_date,
       SUM(flag_carrier_before_purchase)  AS carrier_before_purchase,
       SUM(flag_customer_before_carrier)  AS customer_before_carrier,
       SUM(flag_canceled_but_delivered)   AS canceled_but_delivered
FROM orders;
