USE ZipptoNightOwl;

DROP TABLE IF EXISTS orders_raw;
CREATE TABLE orders_raw (
    order_id VARCHAR(30), customer_id VARCHAR(30), store_id VARCHAR(30), rider_id VARCHAR(30),
    city VARCHAR(30), created_at VARCHAR(30), source_system VARCHAR(30), status VARCHAR(30),
    gmv VARCHAR(30), discount VARCHAR(30), delivery_fee VARCHAR(30), promo_code VARCHAR(30),
    promised_minutes VARCHAR(30), delivered_minutes VARCHAR(30), is_test VARCHAR(30)
);
BULK INSERT orders_raw FROM 'D:\zippto-night-owl\data\raw\orders.csv'
WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a', TABLOCK);

-- Q10: Duplicate rows (after fixing city and time)
WITH normalised AS (
    SELECT order_id, customer_id, store_id, rider_id,
           CASE WHEN city IN ('Bengaluru','Bangalore','BLR') THEN 'Bengaluru'
                WHEN city IN ('Mumbai','Bombay') THEN 'Mumbai'
                WHEN city IN ('Gurugram','Gurgaon') THEN 'Gurugram'
                WHEN city IN ('Hyderabad','Hyd') THEN 'Hyderabad' END AS city,
           CASE WHEN created_at LIKE '%Z'
                THEN DATEADD(MINUTE, 330,
                     CAST(REPLACE(REPLACE(created_at,'T',' '),'Z','') AS DATETIME2(0)))
                ELSE CAST(created_at AS DATETIME2(0)) END AS created_at_ist,
           status, gmv, discount, delivery_fee, promo_code,
           promised_minutes, delivered_minutes, is_test
    FROM orders_raw
)
SELECT (SELECT COUNT(*) FROM orders_raw)
     - (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM normalised) AS d) AS duplicate_rows;

-- Q11: Raw rows stamped in UTC
SELECT COUNT(*) AS utc_rows FROM orders_raw WHERE created_at LIKE '%Z';

-- Q12: Night orders per assigned user
WITH night AS (
    SELECT customer_id, COUNT(*) AS n
    FROM orders
    WHERE created_at_ist >= '2026-09-28' AND DATEPART(HOUR, created_at_ist) < 4
    GROUP BY customer_id
),
g AS (
    SELECT e.experiment_group,
           COUNT(*) AS assigned_users,
           SUM(COALESCE(n.n, 0)) AS night_orders,
           1.0 * SUM(COALESCE(n.n, 0)) / COUNT(*) AS per_user
    FROM experiment AS e
    LEFT JOIN night AS n ON n.customer_id = e.customer_id
    GROUP BY e.experiment_group
)
SELECT experiment_group, assigned_users, night_orders,
       CAST(per_user AS DECIMAL(10,4)) AS night_orders_per_user,
       CAST(100 * (MAX(CASE WHEN experiment_group = 'free_delivery' THEN per_user END) OVER ()
                 / MAX(CASE WHEN experiment_group = 'control' THEN per_user END) OVER () - 1)
            AS DECIMAL(6,2)) AS lift_pct
FROM g;