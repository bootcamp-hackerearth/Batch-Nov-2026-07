USE replenishment_db;

CREATE TABLE sales_weekly (
    sku_id VARCHAR(50) NOT NULL,
    store_id VARCHAR(50) NOT NULL,
    week_start DATE NOT NULL,
    units INT NOT NULL,
    net_sales DECIMAL(12,2),
    promo_flag BOOLEAN DEFAULT FALSE,
    holiday_flag BOOLEAN DEFAULT FALSE,

    PRIMARY KEY (sku_id, store_id, week_start),

    CONSTRAINT fk_sales_sku
        FOREIGN KEY (sku_id) REFERENCES sku(sku_id),

    CONSTRAINT fk_sales_store
        FOREIGN KEY (store_id) REFERENCES store(store_id),

    CONSTRAINT chk_sales_units
        CHECK (units >= 0)
);

DESCRIBE sales_weekly;