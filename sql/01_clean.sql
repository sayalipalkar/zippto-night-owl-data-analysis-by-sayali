DROP TABLE IF EXISTS std_orders;
CREATE TABLE std_orders AS
SELECT order_id, customer_id, store_id, rider_id,
  CASE lower(trim(city))
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
    WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad'
  END AS city,
  CASE WHEN source_system = 'legacy_pos'
       THEN datetime(replace(replace(created_at,'T',' '),'Z',''), '+330 minutes')
       ELSE datetime(created_at) END AS ts_ist,
  source_system, status, gmv, discount, delivery_fee, promo_code,
  promised_minutes, delivered_minutes, is_test
FROM raw_orders;

DROP TABLE IF EXISTS dedup_orders;
CREATE TABLE dedup_orders AS
SELECT * FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id, status ORDER BY source_system) AS rn
  FROM std_orders
) WHERE rn = 1;

DROP TABLE IF EXISTS refunds;
CREATE TABLE refunds AS
SELECT replace(order_id,'-R','') AS order_id, -SUM(gmv) AS refund
FROM dedup_orders WHERE status = 'REFUNDED' AND is_test = 0
GROUP BY 1;
CREATE INDEX ix_ref ON refunds(order_id);

DROP TABLE IF EXISTS orders_clean;
CREATE TABLE orders_clean AS
SELECT o.order_id, o.customer_id, o.store_id, o.city, o.ts_ist,
  date(o.ts_ist) AS order_date,
  CAST(strftime('%H', o.ts_ist) AS INTEGER) AS hour,
  CAST((julianday(date(o.ts_ist)) - julianday('2026-08-03')) / 7 AS INTEGER) + 1 AS week,
  CASE WHEN CAST(strftime('%H', o.ts_ist) AS INTEGER) < 4 THEN 1 ELSE 0 END AS is_night,
  CASE WHEN o.ts_ist >= '2026-09-28 00:00:00' THEN 1 ELSE 0 END AS since_launch,
  o.gmv, o.discount, o.delivery_fee, o.promo_code, o.promised_minutes, o.delivered_minutes,
  CASE WHEN o.delivered_minutes <= o.promised_minutes THEN 1 ELSE 0 END AS on_time,
  COALESCE(r.refund, 0) AS refund,
  a.experiment_group,
  (SELECT gross_margin FROM costs) * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
  rc.rider_cost_per_order AS rider_cost,
  (SELECT packaging FROM costs) AS packaging_cost
FROM dedup_orders o
LEFT JOIN refunds r ON r.order_id = o.order_id
LEFT JOIN assignment a ON a.customer_id = o.customer_id
JOIN rider_cost rc ON rc.hour = CAST(strftime('%H', o.ts_ist) AS INTEGER)
WHERE o.status = 'DELIVERED' AND o.is_test = 0;

DROP TABLE IF EXISTS night_store_cost;
CREATE TABLE night_store_cost AS
WITH nights AS (
  SELECT DISTINCT order_date, week, is_night FROM orders_clean WHERE since_launch = 1 AND is_night = 1
)
SELECT s.city, n.week, COUNT(*) * (SELECT night_store_cost FROM costs) AS store_cost
FROM stores s CROSS JOIN nights n
WHERE s.night_enabled = 'True'
GROUP BY s.city, n.week;

DROP TABLE IF EXISTS fact;
CREATE TABLE fact AS
WITH n AS (SELECT city, week, COUNT(*) AS night_orders FROM orders_clean WHERE is_night = 1 GROUP BY 1,2)
SELECT o.*,
  CASE WHEN o.is_night = 1 THEN c.store_cost * 1.0 / n.night_orders ELSE 0 END AS store_cost,
  o.net_revenue - o.rider_cost - o.packaging_cost
    - CASE WHEN o.is_night = 1 THEN c.store_cost * 1.0 / n.night_orders ELSE 0 END AS margin
FROM orders_clean o
LEFT JOIN night_store_cost c ON c.city = o.city AND c.week = o.week
LEFT JOIN n ON n.city = o.city AND n.week = o.week;
