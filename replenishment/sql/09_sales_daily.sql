CREATE TABLE IF NOT EXISTS sales_daily (
    sku_id VARCHAR(50) NOT NULL,
    store_id VARCHAR(50) NOT NULL,
    sale_date DATE NOT NULL,
    units INT NOT NULL,
    net_sales DECIMAL(12, 2) NOT NULL,

    PRIMARY KEY (sku_id, store_id, sale_date),

    CONSTRAINT fk_sales_daily_sku
        FOREIGN KEY (sku_id) REFERENCES sku(sku_id),

    CONSTRAINT fk_sales_daily_store
        FOREIGN KEY (store_id) REFERENCES store(store_id),

    CONSTRAINT chk_sales_daily_units
        CHECK (units >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;