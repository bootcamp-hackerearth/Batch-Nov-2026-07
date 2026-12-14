CREATE TABLE forecast_run (
    run_id CHAR(36) PRIMARY KEY,
    status VARCHAR(20) NOT NULL,
    horizon_weeks INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

DESCRIBE forecast_run;