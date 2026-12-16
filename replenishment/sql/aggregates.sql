USE replenishment_db;


-- 1. Count the total number of SKUs
SELECT COUNT(*) AS total_skus
FROM sku;


-- 2. Count the total number of stores
SELECT COUNT(*) AS total_stores
FROM store;


-- 3. Calculate total sales units
SELECT SUM(units) AS total_units
FROM sales_weekly;


-- 4. Calculate total sales revenue
SELECT SUM(net_sales) AS total_revenue
FROM sales_weekly;


-- 5. Calculate average weekly demand for each SKU
SELECT
    sku_id,
    ROUND(AVG(units), 2) AS average_weekly_demand
FROM sales_weekly
GROUP BY sku_id;


-- 6. Find minimum and maximum demand for each SKU
SELECT
    sku_id,
    MIN(units) AS minimum_demand,
    MAX(units) AS maximum_demand
FROM sales_weekly
GROUP BY sku_id;


-- 7. Calculate total sales by store
SELECT
    store_id,
    SUM(units) AS total_units,
    SUM(net_sales) AS total_revenue
FROM sales_weekly
GROUP BY store_id;


-- 8. Find SKUs with total sales above 50 units
SELECT
    sku_id,
    SUM(units) AS total_units
FROM sales_weekly
GROUP BY sku_id
HAVING SUM(units) > 50;


-- 9. Summarise recommendations by status
SELECT
    status,
    COUNT(*) AS total_recommendations,
    SUM(order_qty) AS total_order_quantity,
    SUM(order_value) AS total_order_value
FROM replenishment_rec
GROUP BY status;


-- 10. Classify recommendations by approval threshold
SELECT
    rec_id,
    sku_id,
    order_value,
    CASE
        WHEN order_value > 50000
            THEN 'Manager approval required'
        ELSE 'Within automatic approval limit'
    END AS approval_requirement
FROM replenishment_rec;
