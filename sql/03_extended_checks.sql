-- Shipping-inclusive recorded amount; not net payment after coupons/discounts.
CREATE OR REPLACE TABLE total_price_bands AS
WITH x AS (SELECT *,median(CAST(item_price+freight AS DECIMAL(18,4))) OVER(PARTITION BY product_id,seller_id) AS total_median FROM comparison_orders)
SELECT *,CASE WHEN item_price+freight<total_median THEN 'lower' WHEN item_price+freight>total_median THEN 'higher' ELSE 'equal' END AS total_band FROM x;
INSERT INTO robustness_groups
SELECT 'shipping_inclusive',product_id,seller_id,
 count(*) FILTER(WHERE total_band='lower') AS nl,count(*) FILTER(WHERE total_band='higher') AS nh,
 avg(score) FILTER(WHERE total_band='lower'),avg(score) FILTER(WHERE total_band='higher'),
 avg((score<=2)::INTEGER) FILTER(WHERE total_band='lower'),avg((score<=2)::INTEGER) FILTER(WHERE total_band='higher')
FROM total_price_bands GROUP BY product_id,seller_id HAVING nl>=5 AND nh>=5;
INSERT INTO robustness_groups
SELECT 'ties_in_lower',product_id,seller_id,
 count(*) FILTER(WHERE price_band<>'higher'),count(*) FILTER(WHERE price_band='higher'),
 avg(score) FILTER(WHERE price_band<>'higher'),avg(score) FILTER(WHERE price_band='higher'),
 avg((score<=2)::INTEGER) FILTER(WHERE price_band<>'higher'),avg((score<=2)::INTEGER) FILTER(WHERE price_band='higher')
FROM comparison_orders GROUP BY product_id,seller_id;
