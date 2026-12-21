USE retail_replenishment;

SELECT sku_id, category, case_pack, moq, lead_time_days, unit_cost FROM sku;
SELECT store_id, format, region FROM store;
SELECT sku_id, store_id, COUNT(*) AS history_weeks FROM sales_weekly GROUP BY sku_id, store_id;
SELECT sku_id, store_id, SUM(units) AS total_units FROM sales_weekly GROUP BY sku_id, store_id;
SELECT sku_id, store_id, AVG(units) AS average_weekly_units FROM sales_weekly GROUP BY sku_id, store_id;
SELECT sku_id, store_id, MAX(week_start) AS latest_week FROM sales_weekly GROUP BY sku_id, store_id;
SELECT status, COUNT(*) AS recommendation_count FROM replenishment_rec GROUP BY status;
SELECT sku_id, store_id, SUM(order_value) AS proposed_value FROM replenishment_rec GROUP BY sku_id, store_id;
SELECT r.rec_id, r.status, a.approver, a.decision FROM replenishment_rec r LEFT JOIN approval a ON a.rec_id = r.rec_id;
SELECT s.sku_id, s.category, r.order_qty, r.order_value FROM sku s JOIN replenishment_rec r ON r.sku_id = s.sku_id;
