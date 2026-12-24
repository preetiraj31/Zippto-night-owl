USE ZipptoNightOwl;

DECLARE @nights INT =
    (SELECT DATEDIFF(DAY, '2026-09-28', MAX(created_at_ist)) + 1 FROM orders);

-- Q7: Night contribution margin per order by city
WITH night AS (
    SELECT o.city, COUNT(*) AS night_orders,
           SUM(0.22 * (o.gmv - o.discount) + o.delivery_fee
               - rc.rider_cost_per_order - 7.0) AS margin
    FROM orders AS o
    JOIN rider_cost AS rc ON rc.order_hour = DATEPART(HOUR, o.created_at_ist)
    WHERE o.created_at_ist >= '2026-09-28' AND DATEPART(HOUR, o.created_at_ist) < 4
    GROUP BY o.city
),
city_cost AS (
    SELECT city, 2300.0 * COUNT(*) * @nights AS store_cost
    FROM stores WHERE night_enabled = 'True'
    GROUP BY city
)
SELECT n.city, n.night_orders,
       CAST((n.margin - c.store_cost) / n.night_orders AS DECIMAL(10,2)) AS margin_per_order
FROM night AS n
JOIN city_cost AS c ON c.city = n.city
ORDER BY margin_per_order;          -- most negative first

-- Q8: Night repeat rate
WITH per_customer AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM orders
    WHERE created_at_ist >= '2026-09-28' AND DATEPART(HOUR, created_at_ist) < 4
    GROUP BY customer_id
)
SELECT COUNT(*) AS night_customers,
       SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
       CAST(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END)
            / COUNT(*) AS DECIMAL(5,2)) AS repeat_rate_pct
FROM per_customer;

-- Q9: Refund rate, night vs day
WITH refund_per_order AS (
    SELECT order_id, -SUM(gmv) AS refunded FROM refunds GROUP BY order_id
),
base AS (
    SELECT CASE WHEN DATEPART(HOUR, o.created_at_ist) < 4
                THEN 'night' ELSE 'day' END AS period,
           o.gmv, COALESCE(r.refunded, 0) AS refunded
    FROM orders AS o
    LEFT JOIN refund_per_order AS r ON r.order_id = o.order_id
    WHERE o.created_at_ist >= '2026-09-28'
)
SELECT period,
       CAST(100.0 * SUM(refunded) / SUM(gmv) AS DECIMAL(5,2)) AS refund_rate_pct
FROM base
GROUP BY period;