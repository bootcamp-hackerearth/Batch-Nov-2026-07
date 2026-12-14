USE replenishment_db;

ALTER TABLE forecast
ADD CONSTRAINT fk_forecast_run
FOREIGN KEY (run_id)
REFERENCES forecast_run(run_id);
-- Verify the foreign key
SHOW CREATE TABLE forecast;