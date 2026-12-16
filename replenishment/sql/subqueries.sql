USE replenishment_db;

-- 1. Scalar subquery
-- Weekly sales above the overall average

SELECT
    sku_id,
    store_id,
    week_start,
    units
FROM sales_weekly
WHERE units > (
    SELECT AVG(units)
    FROM sales_weekly
)
ORDER BY units DESC;


-- 2. Multi-row subquery
-- SKUs with pending recommendations

SELECT
    sku_id,
    category,
    unit_cost
FROM sku
WHERE sku_id IN (
    SELECT sku_id
    FROM replenishment_rec
    WHERE status = 'pending'
);


-- 3. Correlated subquery
-- SKUs costing more than their category average

SELECT
    s.sku_id,
    s.category,
    s.unit_cost
FROM sku AS s
WHERE s.unit_cost > (
    SELECT AVG(s2.unit_cost)
    FROM sku AS s2
    WHERE s2.category = s.category
);


-- 4. Correlated subquery
-- Total sales for each SKU

SELECT
    s.sku_id,
    s.category,
    COALESCE(
        (
            SELECT SUM(sw.units)
            FROM sales_weekly AS sw
            WHERE sw.sku_id = s.sku_id
        ),
        0
    ) AS total_units
FROM sku AS s
ORDER BY total_units DESC;


-- 5. EXISTS
-- SKUs with sales history

SELECT
    s.sku_id,
    s.category
FROM sku AS s
WHERE EXISTS (
    SELECT 1
    FROM sales_weekly AS sw
    WHERE sw.sku_id = s.sku_id
);


-- 6. NOT EXISTS
-- SKUs without sales history

SELECT
    s.sku_id,
    s.category
FROM sku AS s
WHERE NOT EXISTS (
    SELECT 1
    FROM sales_weekly AS sw
    WHERE sw.sku_id = s.sku_id
);


-- 7. Nested subquery
-- Recommendations above average order value

SELECT
    rec_id,
    sku_id,
    order_qty,
    order_value,
    status
FROM replenishment_rec
WHERE order_value > (
    SELECT AVG(order_value)
    FROM replenishment_rec
)
ORDER BY order_value DESC;


-- 8. Common Table Expression
-- SKU sales summary by store

WITH sku_sales AS (
    SELECT
        sku_id,
        store_id,
        SUM(units) AS total_units,
        SUM(net_sales) AS total_revenue
    FROM sales_weekly
    GROUP BY sku_id, store_id
)
SELECT
    ss.sku_id,
    s.category,
    st.store_id,
    st.region,
    ss.total_units,
    ss.total_revenue
FROM sku_sales AS ss
INNER JOIN sku AS s
    ON ss.sku_id = s.sku_id
INNER JOIN store AS st
    ON ss.store_id = st.store_id
ORDER BY ss.total_units DESC;


-- 9. CTE with subquery
-- Products with above-average total demand

WITH product_demand AS (
    SELECT
        sku_id,
        SUM(units) AS total_units
    FROM sales_weekly
    GROUP BY sku_id
)
SELECT
    sku_id,
    total_units
FROM product_demand
WHERE total_units > (
    SELECT AVG(total_units)
    FROM product_demand
)
ORDER BY total_units DESC;