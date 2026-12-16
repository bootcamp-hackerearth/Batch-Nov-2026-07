CREATE TABLE IF NOT EXISTS forecast_run (
    run_id CHAR(36) NOT NULL,
    horizon_weeks INT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'queued',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_forecast_run
        PRIMARY KEY (run_id),

    CONSTRAINT ck_forecast_run_status
        CHECK (status IN ('queued', 'running', 'completed', 'failed'))
) ENGINE=InnoDB
  DEFAULT CHARSET=utf8mb4;