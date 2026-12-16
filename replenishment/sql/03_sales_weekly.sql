CREATE TABLE IF NOT EXISTS sales_weekly (
    sku_id VARCHAR(50) NOT NULL,
    store_id VARCHAR(50) NOT NULL,
    week_start DATE NOT NULL,
    units INT NOT NULL,
    net_sales DECIMAL(12,2) NOT NULL,
    promo_flag BOOLEAN NOT NULL,
    holiday_flag BOOLEAN NOT NULL,

    PRIMARY KEY (sku_id, store_id, week_start),

    CONSTRAINT fk_sales_weekly_sku_id_sku
        FOREIGN KEY (sku_id)
        REFERENCES sku(sku_id),

    CONSTRAINT fk_sales_weekly_store_id_store
        FOREIGN KEY (store_id)
        REFERENCES store(store_id),

    CONSTRAINT ck_sales_weekly_units
        CHECK (units >= 0)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;