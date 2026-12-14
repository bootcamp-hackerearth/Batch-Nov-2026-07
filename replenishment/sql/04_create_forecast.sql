USE replenishment_db;

CREATE TABLE forecast (
    run_id CHAR(36) NOT NULL,
    sku_id VARCHAR(50) NOT NULL,
    store_id VARCHAR(50) NOT NULL,
    week_start DATE NOT NULL,
    model VARCHAR(50) NOT NULL,
    units DECIMAL(10,2) NOT NULL,
    provisional BOOLEAN DEFAULT FALSE,

    PRIMARY KEY (run_id, sku_id, store_id, week_start),

    CONSTRAINT fk_forecast_sku
        FOREIGN KEY (sku_id) REFERENCES sku(sku_id),

    CONSTRAINT fk_forecast_store
        FOREIGN KEY (store_id) REFERENCES store(store_id)
);

DESCRIBE forecast;