# Data Dictionary (cleaned tables)

All tables are written to `data/cleaned/` as `<name>_clean.csv` by `scripts/clean_data.py`.
Boolean columns are `True/False` in the CSVs and `1/0` in the SQLite database.

## orders_master (one row per order) - main analysis table
| Column | Description |
|---|---|
| order_id, customer_id | Order key and the order-level customer key |
| customer_unique_id | Real customer key - use this for repeat-customer analysis |
| order_status | delivered, shipped, canceled, unavailable, invoiced, processing, created, approved |
| order_purchase_timestamp, order_approved_at, order_delivered_carrier_date, order_delivered_customer_date, order_estimated_delivery_date | Order lifecycle timestamps |
| flag_delivered_missing_date | Status is delivered but no customer delivery date (8 orders) |
| flag_carrier_before_purchase | Carrier pickup earlier than purchase (166 orders) |
| flag_customer_before_carrier | Customer delivery earlier than carrier pickup (23 orders) |
| flag_canceled_but_delivered | Canceled order with a delivery date (6 orders) |
| is_valid_delivery | Delivered, has a delivery date, and no delivery-before-pickup error (96,447 orders). **Filter on this for delivery KPIs** |
| approval_hours | Purchase to approval, in hours |
| delivery_days | Purchase to customer delivery, in days (valid deliveries only) |
| estimated_delivery_days | Purchase to estimated delivery date, in days |
| delivery_delay_days | Actual minus estimated delivery date; negative = early (valid only) |
| is_late | True if delivery_delay_days > 0 (valid only; blank otherwise) |
| purchase_year_month | `YYYY-MM` of the purchase |
| customer_zip_code_prefix, customer_city, customer_state | Customer location |
| item_count, seller_count | Items and distinct sellers in the order (0 when the order has no items) |
| items_price, items_freight | Sum of item prices and freight |
| payment_value, max_installments, main_payment_type | Payment totals for the order |
| review_score, has_comment | Latest review score (1-5) and whether it has a comment |
| freight_share | items_freight / (items_price + items_freight) |

## orders
Same lifecycle, flag and metric columns as above, without customer, item, payment and review fields.

## order_items (one row per item)
| Column | Description |
|---|---|
| order_id, order_item_id | Order key and item sequence within the order |
| product_id, seller_id | Product and seller keys |
| shipping_limit_date | Seller's deadline to hand over to the carrier |
| price, freight_value | Item price and freight charged (freight = 0 for 383 items) |
| item_total_value | price + freight_value (added) |

## order_payments
| Column | Description |
|---|---|
| order_id, payment_sequential | Order key and payment sequence |
| payment_type | credit_card, boleto, voucher, debit_card |
| payment_installments | Instalments (0 changed to 1 on card payments) |
| payment_value | Amount paid; 6 voucher rows are 0 |

## order_reviews (one row per order after cleaning)
| Column | Description |
|---|---|
| review_id, order_id | Keys (latest review kept per order) |
| review_score | 1 to 5 |
| review_comment_title, review_comment_message | Optional text; mostly empty |
| review_creation_date, review_answer_timestamp | Survey sent / answered |
| has_comment | Added flag |
| review_response_hours | Answer time minus creation time, in hours (added) |

## products
| Column | Description |
|---|---|
| product_id | Key |
| product_category_name, product_category_name_english | Portuguese and English category ("unknown" when missing) |
| product_name_length, product_description_length, product_photos_qty | Listing quality fields (blank for 610 products) |
| product_weight_g, product_length_cm, product_height_cm, product_width_cm | Physical attributes (weight 0 set to blank) |
| product_volume_cm3 | length x height x width (added) |
| has_missing_attributes | True when listing fields are missing (added) |

## customers
`customer_id` (order level), `customer_unique_id`, `customer_zip_code_prefix` (text, 5 chars), `customer_city`, `customer_state`.

## sellers
`seller_id`, `seller_zip_code_prefix` (text, 5 chars), `seller_city`, `seller_state`.

## geolocation (one row per zip prefix after cleaning)
`geolocation_zip_code_prefix`, `geolocation_lat`, `geolocation_lng` (means within Brazil), `geolocation_city`, `geolocation_state` (most frequent values).

## category_translation
`product_category_name` (Portuguese) to `product_category_name_english`; two categories were added manually.

## Relationships
```
customers 1--* orders 1--* order_items *--1 products
                 |  \                 *--1 sellers
                 |   *-- order_payments
                 *-- order_reviews
geolocation joins customers and sellers on zip prefix
```
