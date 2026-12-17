USE replenishment_sprint2_demo;

START TRANSACTION;


-- Product master

INSERT INTO sku
    (sku_id, category, case_pack, moq,
     lead_time_days, unit_cost)
VALUES
    ('P001', 'Grocery', 10, 20, 5, 60.00),
    ('P002', 'Grocery', 10, 20, 4, 30.00),
    ('P003', 'Snacks', 10, 20, 3, 15.00);


-- Store master

INSERT INTO store
    (store_id, format, region)
VALUES
    ('S001', 'standard', 'Tamil Nadu');


-- Historical sales for eight weeks

INSERT INTO sales_weekly
    (sku_id, store_id, week_start,
     units, net_sales, promo_flag, holiday_flag)
VALUES
    ('P003', 'S001', '2026-09-28', 100, 1500, 0, 0),
    ('P003', 'S001', '2026-10-05', 100, 1500, 0, 0),
    ('P003', 'S001', '2026-10-12', 100, 1500, 0, 0),
    ('P003', 'S001', '2026-10-19', 100, 1500, 0, 0),
    ('P003', 'S001', '2026-10-26', 100, 1500, 0, 0),
    ('P003', 'S001', '2026-11-02', 100, 1500, 0, 0),
    ('P003', 'S001', '2026-11-09', 100, 1500, 0, 0),
    ('P003', 'S001', '2026-11-16', 100, 1500, 0, 0);


-- Demonstration forecast run

SET @demo_run_id =
    '00000000-0000-4000-8000-000000000100';

INSERT INTO forecast_run
    (run_id, horizon_weeks, status,
     active_slot, created_at)
VALUES
    (@demo_run_id, 8, 'completed',
     NULL, UTC_TIMESTAMP());


-- Baseline holdout forecast

INSERT INTO forecast
    (run_id, sku_id, store_id, week_start,
     model, units, provisional)
SELECT
    @demo_run_id,
    sku_id,
    store_id,
    week_start,
    'baseline',
    120,
    0
FROM sales_weekly
WHERE sku_id = 'P003'
AND store_id = 'S001';


-- Synthetic model holdout predictions
-- Used for API testing, not actual ML training

INSERT INTO forecast
    (run_id, sku_id, store_id, week_start,
     model, units, provisional)
SELECT
    @demo_run_id,
    sku_id,
    store_id,
    week_start,
    'lgbm_Snacks',
    90,
    0
FROM sales_weekly
WHERE sku_id = 'P003'
AND store_id = 'S001';


-- Forecast retrieval demonstration

INSERT INTO forecast
    (run_id, sku_id, store_id, week_start,
     model, units, provisional)
SELECT
    @demo_run_id,
    'P001',
    'S001',
    DATE_ADD(week_start, INTERVAL 8 WEEK),
    'baseline',
    80,
    1
FROM sales_weekly
WHERE sku_id = 'P003'
AND store_id = 'S001';


-- Demonstration replenishment recommendations

INSERT INTO replenishment_rec
    (rec_id, sku_id, store_id, created_at,
     reorder_point, safety_stock, order_qty,
     order_value, status, drivers)
VALUES
(
    '00000000-0000-4000-8000-000000000001',
    'P001', 'S001', UTC_TIMESTAMP(),
    100, 20, 900, 54000, 'pending',
    JSON_ARRAY(
        'Expected demand',
        'Low inventory',
        'Safety stock'
    )
),
(
    '00000000-0000-4000-8000-000000000002',
    'P002', 'S001', UTC_TIMESTAMP(),
    100, 20, 1800, 54000, 'pending',
    JSON_ARRAY(
        'Expected demand',
        'Low inventory',
        'Safety stock'
    )
),
(
    '00000000-0000-4000-8000-000000000003',
    'P003', 'S001', UTC_TIMESTAMP(),
    100, 20, 3600, 54000, 'pending',
    JSON_ARRAY(
        'Expected demand',
        'Low inventory',
        'Safety stock'
    )
),
(
    '00000000-0000-4000-8000-000000000004',
    'P002', 'S001', UTC_TIMESTAMP(),
    100, 20, 120, 3600, 'auto_approved',
    JSON_ARRAY(
        'Expected demand',
        'Low inventory',
        'Safety stock'
    )
);

COMMIT;