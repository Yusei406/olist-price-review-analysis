-- Price bands fixed from stage 1, before examining score differences.
CREATE OR REPLACE TABLE comparison_orders AS
SELECT b.*,g.median_price,g.price_range_pct,
 CASE WHEN item_price<median_price THEN 'lower' WHEN item_price>median_price THEN 'higher' ELSE 'equal' END AS price_band,
 CAST(delivered_at AS DATE)>CAST(estimated_at AS DATE) AS is_late,
 reviewed_at<delivered_at AS reviewed_before_delivery,
 date_diff('day',CAST(purchased_at AS DATE),CAST(delivered_at AS DATE)) AS delivery_days
FROM analysis_base b JOIN group_profile g USING(product_id,seller_id)
WHERE g.n_orders>=20 AND g.n_below_median>=5 AND g.n_above_median>=5;
CREATE OR REPLACE TABLE group_comparison AS
SELECT product_id,seller_id,max(price_range_pct) AS price_range_pct,
 count(*) FILTER(WHERE price_band='lower') AS n_lower,
 count(*) FILTER(WHERE price_band='higher') AS n_higher,
 avg(score) FILTER(WHERE price_band='lower') AS rating_lower,
 avg(score) FILTER(WHERE price_band='higher') AS rating_higher,
 rating_lower-rating_higher AS rating_gap,
 avg((score<=2)::INTEGER) FILTER(WHERE price_band='lower') AS low_rate_lower,
 avg((score<=2)::INTEGER) FILTER(WHERE price_band='higher') AS low_rate_higher,
 100*(low_rate_lower-low_rate_higher) AS low_rate_gap_pp,
 avg(item_price) FILTER(WHERE price_band='lower') AS price_lower,
 avg(item_price) FILTER(WHERE price_band='higher') AS price_higher,
 avg(freight) FILTER(WHERE price_band='lower') AS freight_lower,
 avg(freight) FILTER(WHERE price_band='higher') AS freight_higher,
 avg(is_late::INTEGER) FILTER(WHERE price_band='lower') AS late_rate_lower,
 avg(is_late::INTEGER) FILTER(WHERE price_band='higher') AS late_rate_higher,
 avg(reviewed_before_delivery::INTEGER) FILTER(WHERE price_band='lower') AS pre_delivery_lower,
 avg(reviewed_before_delivery::INTEGER) FILTER(WHERE price_band='higher') AS pre_delivery_higher,
 avg(delivery_days) FILTER(WHERE price_band='lower') AS days_lower,
 avg(delivery_days) FILTER(WHERE price_band='higher') AS days_higher
FROM comparison_orders GROUP BY product_id,seller_id;
COPY (SELECT * FROM group_comparison ORDER BY product_id,seller_id) TO 'results/group_comparison.csv' (HEADER);
-- Identical group weights on both price sides; no naive pooled comparison.
CREATE OR REPLACE TABLE robustness_groups AS
SELECT 'baseline' AS scenario,product_id,seller_id,n_lower,n_higher,rating_lower,rating_higher,low_rate_lower,low_rate_higher FROM group_comparison
UNION ALL SELECT 'range_ge_5pct',product_id,seller_id,n_lower,n_higher,rating_lower,rating_higher,low_rate_lower,low_rate_higher FROM group_comparison WHERE price_range_pct>=5
UNION ALL SELECT 'range_ge_10pct',product_id,seller_id,n_lower,n_higher,rating_lower,rating_higher,low_rate_lower,low_rate_higher FROM group_comparison WHERE price_range_pct>=10
UNION ALL SELECT 'each_side_ge_10',product_id,seller_id,n_lower,n_higher,rating_lower,rating_higher,low_rate_lower,low_rate_higher FROM group_comparison WHERE n_lower>=10 AND n_higher>=10;
-- Keep original price bands; require at least 5 observations per side after restrictions.
INSERT INTO robustness_groups
SELECT scenario,product_id,seller_id,
 count(*) FILTER(WHERE price_band='lower') AS nl,count(*) FILTER(WHERE price_band='higher') AS nh,
 avg(score) FILTER(WHERE price_band='lower'),avg(score) FILTER(WHERE price_band='higher'),
 avg((score<=2)::INTEGER) FILTER(WHERE price_band='lower'),avg((score<=2)::INTEGER) FILTER(WHERE price_band='higher')
FROM comparison_orders CROSS JOIN (VALUES ('on_time'),('review_after_delivery'),('on_time_and_after')) v(scenario)
WHERE price_band<>'equal' AND
 CASE scenario WHEN 'on_time' THEN is_late=false
 WHEN 'review_after_delivery' THEN reviewed_before_delivery=false
 WHEN 'on_time_and_after' THEN is_late=false AND reviewed_before_delivery=false END
GROUP BY ALL HAVING nl>=5 AND nh>=5;
-- Compare within calendar month; original bands, >=3 orders per side per cell.
CREATE OR REPLACE TABLE month_cells AS
SELECT product_id,seller_id,date_trunc('month',purchased_at) AS month,
 count(*) FILTER(WHERE price_band='lower') AS nl,count(*) FILTER(WHERE price_band='higher') AS nh,
 avg(score) FILTER(WHERE price_band='lower') AS rl,avg(score) FILTER(WHERE price_band='higher') AS rh,
 avg((score<=2)::INTEGER) FILTER(WHERE price_band='lower') AS ll,avg((score<=2)::INTEGER) FILTER(WHERE price_band='higher') AS lh
FROM comparison_orders WHERE price_band<>'equal' GROUP BY ALL HAVING nl>=3 AND nh>=3;
INSERT INTO robustness_groups
SELECT 'same_month',product_id,seller_id,sum(nl),sum(nh),
 sum(rl*(nl+nh))/sum(nl+nh),sum(rh*(nl+nh))/sum(nl+nh),sum(ll*(nl+nh))/sum(nl+nh),sum(lh*(nl+nh))/sum(nl+nh)
FROM month_cells GROUP BY product_id,seller_id;
-- Baseline for exactly the subset eligible for within-month analysis.
INSERT INTO robustness_groups
SELECT 'same_month_subset_baseline',g.product_id,g.seller_id,n_lower,n_higher,rating_lower,rating_higher,low_rate_lower,low_rate_higher
FROM group_comparison g WHERE EXISTS(SELECT 1 FROM month_cells m WHERE m.product_id=g.product_id AND m.seller_id=g.seller_id);
COPY month_cells TO 'results/month_cells.csv' (HEADER);
COPY (SELECT price_band,count(*) AS orders,avg(score) AS pooled_rating,avg(item_price) AS price,avg(freight) AS freight,
 avg(is_late::INTEGER) AS late_rate,avg(reviewed_before_delivery::INTEGER) AS pre_delivery_rate
 FROM comparison_orders GROUP BY price_band ORDER BY price_band)
 TO 'results/pooled_diagnostics_not_main_estimate.csv' (HEADER);
