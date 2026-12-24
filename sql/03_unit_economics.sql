SELECT CASE WHEN hour < 4 THEN '00-04 night' WHEN hour < 10 THEN '06-10' WHEN hour < 14 THEN '10-14'
            WHEN hour < 18 THEN '14-18' WHEN hour < 22 THEN '18-22' ELSE '22-24' END AS hour_band,
  city, COUNT(*) AS orders, ROUND(AVG(gmv),2) AS gmv, ROUND(AVG(discount),2) AS discount,
  ROUND(AVG(net_revenue),2) AS net_revenue, ROUND(AVG(rider_cost),2) AS rider,
  ROUND(AVG(packaging_cost),2) AS packaging, ROUND(AVG(store_cost),2) AS store,
  ROUND(AVG(margin),2) AS margin
FROM fact WHERE since_launch = 1 GROUP BY 1,2 ORDER BY 1,2;

SELECT experiment_group, COUNT(*) AS orders, ROUND(AVG(delivery_fee),2) AS fee,
  ROUND(AVG(net_revenue),2) AS net_revenue, ROUND(AVG(net_revenue-rider_cost-packaging_cost),2) AS before_store,
  ROUND(AVG(margin),2) AS margin, ROUND(AVG(margin - refund),2) AS margin_after_refunds
FROM fact WHERE since_launch = 1 AND is_night = 1 GROUP BY 1;

SELECT week, COUNT(*) AS night_orders, ROUND(AVG(margin),2) AS margin_per_order, ROUND(SUM(margin),0) AS total_margin
FROM fact WHERE since_launch = 1 AND is_night = 1 GROUP BY week ORDER BY week;

SELECT is_night, ROUND(AVG(margin),2) AS margin, ROUND(AVG(margin-refund),2) AS margin_after_refunds,
  ROUND(AVG(net_revenue-rider_cost-packaging_cost),2) AS margin_before_store,
  ROUND(SUM(margin),0) AS total_margin, ROUND(AVG(net_revenue),2) AS net_revenue,
  ROUND(AVG(rider_cost),2) AS rider, ROUND(AVG(store_cost),2) AS store, COUNT(*) AS orders
FROM fact WHERE since_launch = 1 GROUP BY is_night;

WITH nights AS (SELECT DISTINCT order_date FROM fact WHERE since_launch=1 AND is_night=1),
worked AS (SELECT DISTINCT store_id, order_date FROM fact WHERE since_launch=1 AND is_night=1)
SELECT COUNT(*) AS store_nights, SUM(w.store_id IS NULL) AS empty_store_nights
FROM stores s CROSS JOIN nights n LEFT JOIN worked w ON w.store_id=s.store_id AND w.order_date=n.order_date
WHERE s.night_enabled='True';
