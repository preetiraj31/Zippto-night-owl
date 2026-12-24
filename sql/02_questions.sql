USE ZipptoNightOwl;

-- Q1: Delivered orders after cleaning (all 16 weeks)
SELECT COUNT(*) AS delivered_orders FROM orders;

-- Q2: Net GMV by city since launch, ranked
WITH refund_per_order AS (
    SELECT order_id, SUM(gmv) AS refund_gmv   -- negative values
    FROM refunds
    GROUP BY order_id
)
SELECT o.city,
       SUM(o.gmv + COALESCE(r.refund_gmv, 0)) AS net_gmv,
       RANK() OVER (ORDER BY SUM(o.gmv + COALESCE(r.refund_gmv, 0)) DESC) AS city_rank
FROM orders AS o
LEFT JOIN refund_per_order AS r ON r.order_id = o.order_id
WHERE o.created_at_ist >= '2026-09-28'
GROUP BY o.city
ORDER BY city_rank;

-- Q3: Night order share since launch
SELECT CAST(100.0 * SUM(CASE WHEN DATEPART(HOUR, created_at_ist) < 4 THEN 1 ELSE 0 END)
            / COUNT(*) AS DECIMAL(5,2)) AS night_share_pct
FROM orders
WHERE created_at_ist >= '2026-09-28';