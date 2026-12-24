# Answer table

## Q1. Delivered orders after cleaning (all 16 weeks)

**Answer**

```
 delivered_orders
           316981
```

**Query**

```sql
SELECT COUNT(*) AS delivered_orders FROM fact
```

## Q2. Net GMV (GMV - refunds) by city since launch, ranked

**Answer**

```
 rank      city     net_gmv
    1 Bengaluru 32123771.74
    2    Mumbai 29164027.49
    3  Gurugram 17017372.66
    4 Hyderabad 16815852.52
```

**Query**

```sql
SELECT RANK() OVER (ORDER BY SUM(gmv - refund) DESC) AS rank, city, ROUND(SUM(gmv - refund),2) AS net_gmv
FROM fact WHERE since_launch = 1 GROUP BY city ORDER BY rank
```

## Q3. Night share of orders since launch (%)

**Answer**

```
 night_share_pct
           16.89
```

**Query**

```sql
SELECT ROUND(100.0 * AVG(is_night), 2) AS night_share_pct FROM fact WHERE since_launch = 1
```

## Q4. AOV (GMV), night vs day, since launch

**Answer**

```
 band    aov
night 475.08
  day 575.30
```

**Query**

```sql
SELECT CASE is_night WHEN 1 THEN 'night' ELSE 'day' END AS band, ROUND(AVG(gmv),2) AS aov
FROM fact WHERE since_launch = 1 GROUP BY is_night ORDER BY is_night DESC
```

## Q5. On-time %, night vs day, since launch

**Answer**

```
 band  on_time_pct
night        80.31
  day        66.58
```

**Query**

```sql
SELECT CASE is_night WHEN 1 THEN 'night' ELSE 'day' END AS band, ROUND(100.0*AVG(on_time),2) AS on_time_pct
FROM fact WHERE since_launch = 1 GROUP BY is_night ORDER BY is_night DESC
```

## Q6. Contribution margin per order, night vs day, since launch (empty store-nights included)

**Answer**

```
 band  margin_per_order
night            -21.52
  day             97.17
```

**Query**

```sql
SELECT CASE is_night WHEN 1 THEN 'night' ELSE 'day' END AS band, ROUND(AVG(margin),2) AS margin_per_order
FROM fact WHERE since_launch = 1 GROUP BY is_night ORDER BY is_night DESC
```

## Q7. City with the most negative margin per night order

**Answer**

```
     city  margin_per_night_order
Hyderabad                  -52.14
 Gurugram                  -50.65
   Mumbai                   -9.41
Bengaluru                   -1.77
```

**Query**

```sql
SELECT city, ROUND(AVG(margin),2) AS margin_per_night_order
FROM fact WHERE since_launch = 1 AND is_night = 1 GROUP BY city ORDER BY 2
```

## Q8. Night repeat rate (% of night customers with 2+ night orders)

**Answer**

```
 night_repeat_pct  night_customers
            85.72             8968
```

**Query**

```sql
WITH c AS (SELECT customer_id, COUNT(*) AS n FROM fact WHERE since_launch = 1 AND is_night = 1 GROUP BY 1)
SELECT ROUND(100.0 * AVG(n >= 2), 2) AS night_repeat_pct, COUNT(*) AS night_customers FROM c
```

## Q9. Refund rate (refunded GMV / GMV), night vs day, since launch

**Answer**

```
 band  refund_rate_pct
night             2.72
  day             1.81
```

**Query**

```sql
SELECT CASE is_night WHEN 1 THEN 'night' ELSE 'day' END AS band, ROUND(100.0*SUM(refund)/SUM(gmv),2) AS refund_rate_pct
FROM fact WHERE since_launch = 1 GROUP BY is_night ORDER BY is_night DESC
```

## Q10. Duplicate order rows removed (all statuses)

**Answer**

```
 duplicate_rows_removed
                   3702
```

**Query**

```sql
SELECT (SELECT COUNT(*) FROM std_orders) - (SELECT COUNT(*) FROM dedup_orders) AS duplicate_rows_removed
```

## Q11. Raw rows stamped in UTC

**Answer**

```
 utc_rows
   102224
```

**Query**

```sql
SELECT COUNT(*) AS utc_rows FROM raw_orders WHERE created_at LIKE '%Z'
```

## Q12. Night orders per assigned user since launch, by experiment group

**Answer**

```
experiment_group  users  night_orders  night_orders_per_user  lift_pct
         control  20902         13589                 0.6501      0.00
   free_delivery  21098         15754                 0.7467     14.85
```

**Query**

```sql
WITH users AS (SELECT experiment_group, COUNT(*) AS users FROM assignment GROUP BY 1),
ord AS (SELECT experiment_group, COUNT(*) AS night_orders FROM fact WHERE since_launch=1 AND is_night=1 GROUP BY 1),
x AS (SELECT u.experiment_group, users, night_orders, 1.0*night_orders/users AS per_user
      FROM users u JOIN ord o USING (experiment_group))
SELECT experiment_group, users, night_orders, ROUND(per_user,4) AS night_orders_per_user,
  ROUND(100.0*(per_user / (SELECT per_user FROM x WHERE experiment_group='control') - 1), 2) AS lift_pct
FROM x ORDER BY experiment_group
```
