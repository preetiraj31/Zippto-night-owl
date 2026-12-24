USE ZipptoNightOwl;

DECLARE @nights INT =
    (SELECT DATEDIFF(DAY, '2026-09-28', MAX(created_at_ist)) + 1 FROM orders);
DECLARE @store_cost DECIMAL(12,2) =
    (SELECT 2300.0 * COUNT(*) * @nights FROM stores WHERE night_enabled = 'True');

WITH base AS (
    SELECT CASE WHEN DATEPART(HOUR, o.created_at_ist) < 4
                THEN 'night' ELSE 'day' END AS period,
           o.gmv,
           CASE WHEN o.delivered_minutes <= o.promised_minutes
                THEN 1.0 ELSE 0.0 END AS on_time,
           0.22 * (o.gmv - o.discount) + o.delivery_fee
             - rc.rider_cost_per_order - 7.0 AS margin
    FROM orders AS o
    JOIN rider_cost AS rc
      ON rc.order_hour = DATEPART(HOUR, o.created_at_ist)
    WHERE o.created_at_ist >= '2026-09-28'
)
SELECT period,
       COUNT(*) AS total_orders,
       CAST(AVG(gmv) AS DECIMAL(10,2)) AS aov,                 -- Q4
       CAST(100 * AVG(on_time) AS DECIMAL(5,2)) AS on_time_pct, -- Q5
       CAST((SUM(margin)                                       -- Q6
             - CASE WHEN period = 'night' THEN @store_cost ELSE 0 END)
             / COUNT(*) AS DECIMAL(10,2)) AS margin_per_order
FROM base
GROUP BY period;