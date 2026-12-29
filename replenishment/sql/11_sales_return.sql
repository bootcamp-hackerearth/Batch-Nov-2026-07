CREATE TABLE IF NOT EXISTS sales_return (
    sku_id VARCHAR(50) NOT NULL,
    store_id VARCHAR(50) NOT NULL,
    return_date DATE NOT NULL,
    units INT NOT NULL,
    net_sales DECIMAL(12, 2) NOT NULL,
    PRIMARY KEY (sku_id, store_id, return_date),
    CONSTRAINT ck_sales_return_units CHECK (units < 0),
    CONSTRAINT fk_sales_return_sku_id_sku FOREIGN KEY (sku_id) REFERENCES sku(sku_id),
    CONSTRAINT fk_sales_return_store_id_store FOREIGN KEY (store_id) REFERENCES store(store_id)
);
