SELECT COUNT(*) AS delivered_orders FROM fact;

SELECT RANK() OVER (ORDER BY SUM(gmv - refund) DESC) AS rank, city, ROUND(SUM(gmv - refund),2) AS net_gmv
FROM fact WHERE since_launch = 1 GROUP BY city ORDER BY rank;

SELECT ROUND(100.0 * AVG(is_night), 2) AS night_share_pct FROM fact WHERE since_launch = 1;

SELECT CASE is_night WHEN 1 THEN 'night' ELSE 'day' END AS band, ROUND(AVG(gmv),2) AS aov
FROM fact WHERE since_launch = 1 GROUP BY is_night ORDER BY is_night DESC;

SELECT CASE is_night WHEN 1 THEN 'night' ELSE 'day' END AS band, ROUND(100.0*AVG(on_time),2) AS on_time_pct
FROM fact WHERE since_launch = 1 GROUP BY is_night ORDER BY is_night DESC;

SELECT CASE is_night WHEN 1 THEN 'night' ELSE 'day' END AS band, ROUND(AVG(margin),2) AS margin_per_order
FROM fact WHERE since_launch = 1 GROUP BY is_night ORDER BY is_night DESC;

SELECT city, ROUND(AVG(margin),2) AS margin_per_night_order
FROM fact WHERE since_launch = 1 AND is_night = 1 GROUP BY city ORDER BY 2;

WITH c AS (SELECT customer_id, COUNT(*) AS n FROM fact WHERE since_launch = 1 AND is_night = 1 GROUP BY 1)
SELECT ROUND(100.0 * AVG(n >= 2), 2) AS night_repeat_pct, COUNT(*) AS night_customers FROM c;

SELECT CASE is_night WHEN 1 THEN 'night' ELSE 'day' END AS band, ROUND(100.0*SUM(refund)/SUM(gmv),2) AS refund_rate_pct
FROM fact WHERE since_launch = 1 GROUP BY is_night ORDER BY is_night DESC;

SELECT (SELECT COUNT(*) FROM std_orders) - (SELECT COUNT(*) FROM dedup_orders) AS duplicate_rows_removed;

SELECT COUNT(*) AS utc_rows FROM raw_orders WHERE created_at LIKE '%Z';

WITH users AS (SELECT experiment_group, COUNT(*) AS users FROM assignment GROUP BY 1),
ord AS (SELECT experiment_group, COUNT(*) AS night_orders FROM fact WHERE since_launch=1 AND is_night=1 GROUP BY 1),
x AS (SELECT u.experiment_group, users, night_orders, 1.0*night_orders/users AS per_user
      FROM users u JOIN ord o USING (experiment_group))
SELECT experiment_group, users, night_orders, ROUND(per_user,4) AS night_orders_per_user,
  ROUND(100.0*(per_user / (SELECT per_user FROM x WHERE experiment_group='control') - 1), 2) AS lift_pct
FROM x ORDER BY experiment_group;
