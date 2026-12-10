CREATE OR REPLACE TABLE summary AS
SELECT scenario,count(*) AS groups,count(DISTINCT seller_id) AS sellers,sum(n_lower) AS lower_orders,sum(n_higher) AS higher_orders,
 avg(rating_lower) AS rating_lower,avg(rating_higher) AS rating_higher,
 avg(rating_lower-rating_higher) AS equal_group_gap,
 sum((rating_lower-rating_higher)*(n_lower+n_higher))/sum(n_lower+n_higher) AS size_weighted_gap,
 100*avg(low_rate_lower) AS low_pct_lower,100*avg(low_rate_higher) AS low_pct_higher,
 100*avg(low_rate_lower-low_rate_higher) AS low_rate_gap_pp,
 count(*) FILTER(WHERE rating_lower>rating_higher+1e-10) AS positive_groups,
 count(*) FILTER(WHERE abs(rating_lower-rating_higher)<=1e-10) AS tied_groups,
 count(*) FILTER(WHERE rating_lower<rating_higher-1e-10) AS negative_groups
FROM robustness_groups GROUP BY scenario ORDER BY scenario;
COPY (SELECT * FROM summary ORDER BY scenario) TO 'results/comparison_summary.csv' (HEADER);
COPY (SELECT * FROM robustness_groups ORDER BY scenario,product_id,seller_id) TO 'results/robustness_groups.csv' (HEADER);
