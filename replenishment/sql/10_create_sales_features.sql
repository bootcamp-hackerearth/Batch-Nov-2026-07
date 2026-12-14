
USE replenishment_db;

CREATE TABLE IF NOT EXISTS sales_features (
    sku_id VARCHAR(50) NOT NULL,
    store_id VARCHAR(50) NOT NULL,
    week_start DATE NOT NULL,

    lag_1w DECIMAL(10,2) DEFAULT 0,
    lag_4w DECIMAL(10,2) DEFAULT 0,
    lag_52w DECIMAL(10,2) DEFAULT 0,
    rolling_mean_4w DECIMAL(10,2) DEFAULT 0,

    week_of_year INT NOT NULL,
    promo_flag BOOLEAN DEFAULT FALSE,
    holiday_flag BOOLEAN DEFAULT FALSE,

    PRIMARY KEY (sku_id, store_id, week_start),

    CONSTRAINT fk_features_sku
        FOREIGN KEY (sku_id) REFERENCES sku(sku_id),

    CONSTRAINT fk_features_store
        FOREIGN KEY (store_id) REFERENCES store(store_id)
);


