CREATE OR REPLACE TABLE orders AS SELECT * FROM read_csv('data/raw/olist_orders_dataset.csv',header=true,all_varchar=true);
CREATE OR REPLACE TABLE items AS SELECT *, CAST(price AS DECIMAL(12,2)) AS item_price, CAST(freight_value AS DECIMAL(12,2)) AS freight FROM read_csv('data/raw/olist_order_items_dataset.csv',header=true,all_varchar=true);
CREATE OR REPLACE TABLE reviews AS SELECT *, TRY_CAST(review_score AS INTEGER) AS score FROM read_csv('data/raw/olist_order_reviews_dataset.csv',header=true,all_varchar=true);
-- Exact duplicate rows removed; orders with more than one distinct review excluded.
CREATE OR REPLACE TABLE distinct_reviews AS SELECT DISTINCT * FROM reviews;
CREATE OR REPLACE TABLE single_reviews AS SELECT * FROM distinct_reviews QUALIFY count(*) OVER(PARTITION BY order_id)=1;
CREATE OR REPLACE TABLE single_items AS SELECT * FROM items QUALIFY count(*) OVER(PARTITION BY order_id)=1;
CREATE OR REPLACE TABLE analysis_base AS
SELECT o.order_id,i.product_id,i.seller_id,i.item_price,i.freight,r.score,
 TRY_CAST(o.order_purchase_timestamp AS TIMESTAMP) AS purchased_at,
 TRY_CAST(o.order_delivered_customer_date AS TIMESTAMP) AS delivered_at,
 TRY_CAST(o.order_estimated_delivery_date AS TIMESTAMP) AS estimated_at,
 TRY_CAST(r.review_answer_timestamp AS TIMESTAMP) AS reviewed_at
FROM orders o JOIN single_items i USING(order_id) JOIN single_reviews r USING(order_id)
WHERE o.order_status='delivered' AND i.item_price>0 AND r.score BETWEEN 1 AND 5
AND TRY_CAST(o.order_purchase_timestamp AS TIMESTAMP) IS NOT NULL
AND TRY_CAST(o.order_delivered_customer_date AS TIMESTAMP) IS NOT NULL
AND TRY_CAST(o.order_delivered_customer_date AS TIMESTAMP)>=TRY_CAST(o.order_purchase_timestamp AS TIMESTAMP)
AND TRY_CAST(r.review_answer_timestamp AS TIMESTAMP)>=TRY_CAST(o.order_purchase_timestamp AS TIMESTAMP);
CREATE OR REPLACE TABLE group_profile AS
WITH stats AS (
 SELECT product_id,seller_id,count(*) AS n_orders,count(DISTINCT item_price) AS n_prices,
 min(item_price) AS min_price,max(item_price) AS max_price,median(CAST(item_price AS DECIMAL(18,4))) AS median_price,
 min(purchased_at) AS first_purchase,max(purchased_at) AS last_purchase
 FROM analysis_base GROUP BY product_id,seller_id
)
SELECT s.*,round((max_price-min_price)/median_price*100,2) AS price_range_pct,
 count(*) FILTER(WHERE b.item_price<s.median_price) AS n_below_median,
 count(*) FILTER(WHERE b.item_price=s.median_price) AS n_at_median,
 count(*) FILTER(WHERE b.item_price>s.median_price) AS n_above_median
FROM stats s JOIN analysis_base b USING(product_id,seller_id)
GROUP BY ALL;
COPY (SELECT * FROM group_profile ORDER BY n_orders DESC, product_id,seller_id) TO 'results/product_seller_profile.csv' (HEADER,DELIMITER ',');
COPY (
 SELECT minimum_orders,minimum_each_side,minimum_range_pct,count(g.product_id) AS eligible_groups,coalesce(sum(n_orders),0) AS orders_in_groups,
 coalesce(sum(n_below_median+n_above_median),0) AS orders_in_strict_comparison
 FROM (VALUES (5),(10),(20),(30)) t(minimum_orders)
 CROSS JOIN (VALUES (1),(3),(5)) u(minimum_each_side)
 CROSS JOIN (VALUES (0),(5),(10)) v(minimum_range_pct)
 LEFT JOIN group_profile g ON g.n_orders>=minimum_orders AND g.n_prices>=2
 AND g.n_below_median>=minimum_each_side AND g.n_above_median>=minimum_each_side
 AND g.price_range_pct>=minimum_range_pct
 GROUP BY ALL ORDER BY ALL
) TO 'results/threshold_sensitivity.csv' (HEADER,DELIMITER ',');
-- Provisional candidate rule; chosen from sample sizes, not score differences.
COPY (SELECT * FROM group_profile
 WHERE n_orders>=20 AND n_below_median>=5 AND n_above_median>=5
 ORDER BY n_orders DESC,product_id,seller_id)
 TO 'results/candidate_groups.csv' (HEADER,DELIMITER ',');
