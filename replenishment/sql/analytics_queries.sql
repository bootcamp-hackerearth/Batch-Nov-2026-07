SELECT
    COUNT(*) AS total_records,
    SUM(units) AS total_units,
    AVG(units) AS average_units,
    MIN(units) AS minimum_units,
    MAX(units) AS maximum_units
FROM sales_weekly;
SELECT
    sku.category,
    SUM(sales_weekly.units) AS total_units,
    AVG(sales_weekly.units) AS average_units
FROM sales_weekly
JOIN sku
    ON sales_weekly.sku_id = sku.sku_id
GROUP BY sku.category;
SELECT
    sku.category,
    SUM(sales_weekly.units) AS total_units
FROM sales_weekly
JOIN sku
    ON sales_weekly.sku_id = sku.sku_id
GROUP BY sku.category
HAVING SUM(sales_weekly.units) > 50;
SELECT
    sku.category,
    SUM(sales_weekly.units) AS total_units
FROM sales_weekly
JOIN sku
    ON sales_weekly.sku_id = sku.sku_id
WHERE sales_weekly.units >= 50
GROUP BY sku.category
HAVING SUM(sales_weekly.units) > 50;
