-- Exploratory follow-up prompted by shipping-inclusive association.
INSERT INTO robustness_groups
SELECT 'shipping_on_time_and_after',product_id,seller_id,
 count(*) FILTER(WHERE total_band='lower') AS nl,count(*) FILTER(WHERE total_band='higher') AS nh,
 avg(score) FILTER(WHERE total_band='lower'),avg(score) FILTER(WHERE total_band='higher'),
 avg((score<=2)::INTEGER) FILTER(WHERE total_band='lower'),avg((score<=2)::INTEGER) FILTER(WHERE total_band='higher')
FROM total_price_bands WHERE is_late=false AND reviewed_before_delivery=false GROUP BY product_id,seller_id HAVING nl>=5 AND nh>=5;
COPY (SELECT product_id,seller_id,total_band,count(*) AS orders,avg(score) AS rating,
 avg(item_price) AS item_price,avg(freight) AS freight,
 avg(is_late::INTEGER)*100 AS late_pct,avg(reviewed_before_delivery::INTEGER)*100 AS pre_delivery_pct,avg(delivery_days) AS delivery_days
 FROM total_price_bands WHERE total_band<>'equal' GROUP BY ALL ORDER BY ALL)
 TO 'results/shipping_diagnostics.csv' (HEADER);
-- Refresh exports after exploratory check.
