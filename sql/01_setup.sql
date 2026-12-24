IF DB_ID('ZipptoNightOwl') IS NULL CREATE DATABASE ZipptoNightOwl;
GO
USE ZipptoNightOwl;
GO
DROP TABLE IF EXISTS orders, refunds, customers, stores, riders, experiment, rider_cost;
GO
-- Column order must match the CSV files
CREATE TABLE orders (
    order_id VARCHAR(20) PRIMARY KEY, customer_id VARCHAR(20), store_id VARCHAR(20),
    rider_id VARCHAR(20), city VARCHAR(20), source_system VARCHAR(20), status VARCHAR(20),
    gmv DECIMAL(10,2), discount DECIMAL(10,2), delivery_fee DECIMAL(10,2),
    promo_code VARCHAR(20), promised_minutes INT, delivered_minutes DECIMAL(5,1),
    is_test VARCHAR(5), created_at_ist DATETIME2(0)
);
CREATE TABLE refunds (order_id VARCHAR(20), gmv DECIMAL(10,2), created_at_ist DATETIME2(0));
CREATE TABLE customers (customer_id VARCHAR(20) PRIMARY KEY, city VARCHAR(20), signup_date DATE);
CREATE TABLE stores (store_id VARCHAR(20) PRIMARY KEY, city VARCHAR(20), night_enabled VARCHAR(5));
CREATE TABLE riders (rider_id VARCHAR(20) PRIMARY KEY, city VARCHAR(20));
CREATE TABLE experiment (customer_id VARCHAR(20) PRIMARY KEY, experiment_group VARCHAR(20), assigned_at DATE);
CREATE TABLE rider_cost (order_hour INT PRIMARY KEY, rider_cost_per_order DECIMAL(10,2));
GO
BULK INSERT orders FROM 'D:\zippto-night-owl\data\processed\orders_clean.csv'
WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a', KEEPNULLS, TABLOCK);
BULK INSERT refunds FROM 'D:\zippto-night-owl\data\processed\refunds_clean.csv'
WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a');
BULK INSERT customers FROM 'D:\zippto-night-owl\data\processed\customers.csv'
WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a');
BULK INSERT stores FROM 'D:\zippto-night-owl\data\processed\stores.csv'
WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a');
BULK INSERT riders FROM 'D:\zippto-night-owl\data\processed\riders.csv'
WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a');
BULK INSERT experiment FROM 'D:\zippto-night-owl\data\processed\experiment_assignment.csv'
WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a');
BULK INSERT rider_cost FROM 'D:\zippto-night-owl\data\processed\cost_rider_by_hour.csv'
WITH (FIRSTROW = 2, FIELDTERMINATOR = ',', ROWTERMINATOR = '0x0a');
GO
-- Verify
SELECT 'orders' AS table_name, COUNT(*) AS total_rows FROM orders
UNION ALL SELECT 'refunds', COUNT(*) FROM refunds
UNION ALL SELECT 'customers', COUNT(*) FROM customers
UNION ALL SELECT 'stores', COUNT(*) FROM stores
UNION ALL SELECT 'riders', COUNT(*) FROM riders
UNION ALL SELECT 'experiment', COUNT(*) FROM experiment
UNION ALL SELECT 'rider_cost', COUNT(*) FROM rider_cost;