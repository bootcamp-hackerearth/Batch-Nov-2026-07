USE replenishment_db;


-- View all forecast runs

SELECT *
FROM forecast_run
ORDER BY created_at DESC;


-- View active forecast runs

SELECT run_id, status
FROM forecast_run
WHERE active_slot = 1;


-- Retrieve forecasts for a SKU and store

SELECT week_start, model, units, provisional
FROM forecast
WHERE sku_id = 'P001'
AND store_id = 'S001'
ORDER BY week_start;


-- Demonstrate transaction rollback using a test run

SET @rollback_run_id = UUID();

START TRANSACTION;

INSERT INTO forecast_run
    (run_id, horizon_weeks, status,
     active_slot, created_at)
VALUES
    (@rollback_run_id, 8, 'completed',
     NULL, UTC_TIMESTAMP());


-- Record exists inside the transaction

SELECT *
FROM forecast_run
WHERE run_id = @rollback_run_id;


-- Undo the insertion

ROLLBACK;


-- Verify that the inserted record no longer exists

SELECT COUNT(*) AS records_after_rollback
FROM forecast_run
WHERE run_id = @rollback_run_id;