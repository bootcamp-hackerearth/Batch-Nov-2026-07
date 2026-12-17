USE replenishment_db;


-- 1. INNER JOIN: Sales with SKU category
SELECT
    sw.sku_id,
    s.category,
    sw.week_start,
    sw.units,
    sw.net_sales
FROM sales_weekly sw
INNER JOIN sku s
    ON sw.sku_id = s.sku_id;


-- 2. INNER JOIN: Sales with store information
SELECT
    sw.sku_id,
    sw.store_id,
    st.region,
    sw.units,
    sw.net_sales
FROM sales_weekly sw
INNER JOIN store st
    ON sw.store_id = st.store_id;


-- 3. Multiple JOINs: Complete sales report
SELECT
    sw.sku_id,
    s.category,
    sw.store_id,
    st.region,
    sw.week_start,
    sw.units,
    sw.net_sales
FROM sales_weekly sw
INNER JOIN sku s
    ON sw.sku_id = s.sku_id
INNER JOIN store st
    ON sw.store_id = st.store_id;


-- 4. LEFT JOIN: Include SKUs without sales
SELECT
    s.sku_id,
    s.category,
    COALESCE(SUM(sw.units), 0) AS total_units
FROM sku s
LEFT JOIN sales_weekly sw
    ON s.sku_id = sw.sku_id
GROUP BY s.sku_id, s.category;


-- 5. LEFT JOIN: Find SKUs without sales
SELECT
    s.sku_id,
    s.category
FROM sku s
LEFT JOIN sales_weekly sw
    ON s.sku_id = sw.sku_id
WHERE sw.sku_id IS NULL;


-- 6. RIGHT JOIN: Include all stores
SELECT
    st.store_id,
    st.region,
    COALESCE(SUM(sw.units), 0) AS total_units
FROM sales_weekly sw
RIGHT JOIN store st
    ON sw.store_id = st.store_id
GROUP BY st.store_id, st.region;


-- 7. JOIN and GROUP BY: Category sales summary
SELECT
    s.category,
    SUM(sw.units) AS total_units,
    SUM(sw.net_sales) AS total_revenue
FROM sales_weekly sw
INNER JOIN sku s
    ON sw.sku_id = s.sku_id
GROUP BY s.category;


-- 8. SELF JOIN: SKUs in the same category
SELECT
    s1.sku_id AS first_sku,
    s2.sku_id AS second_sku,
    s1.category
FROM sku s1
INNER JOIN sku s2
    ON s1.category = s2.category
    AND s1.sku_id < s2.sku_id;


-- 9. CROSS JOIN: Possible SKU-store combinations
SELECT
    s.sku_id,
    st.store_id
FROM sku s
CROSS JOIN store st;


-- 10. LEFT JOIN: Recommendation approval report
-- INNER JOIN would exclude pending recommendations without approval history. So, LEFT JOIN used
-- LEFT JOIN displays every recommendation, including those that have not been approved or rejected.
SELECT
    r.rec_id,
    r.sku_id,
    r.store_id,
    r.order_value,
    r.status,
    a.approver,
    a.decision,
    a.reason
FROM replenishment_rec r
LEFT JOIN approval a
    ON r.rec_id = a.rec_id
ORDER BY r.created_at DESC;


-- 11. Forecast versus actual sales report

SELECT
    f.run_id,
    f.sku_id,
    s.category,
    f.store_id,
    st.region,
    f.week_start,
    f.model,
    f.units AS forecast_units,
    sw.units AS actual_units,
    ABS(f.units - sw.units) AS absolute_error
FROM forecast f
INNER JOIN sku s
    ON f.sku_id = s.sku_id
INNER JOIN store st
    ON f.store_id = st.store_id
LEFT JOIN sales_weekly sw
    ON f.sku_id = sw.sku_id
    AND f.store_id = sw.store_id
    AND f.week_start = sw.week_start
ORDER BY
    f.week_start,
    f.sku_id,
    f.model;
