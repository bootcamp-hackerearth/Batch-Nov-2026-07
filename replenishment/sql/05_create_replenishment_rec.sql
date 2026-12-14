USE replenishment_db;

CREATE TABLE replenishment_rec (
    rec_id CHAR(36) PRIMARY KEY,
    sku_id VARCHAR(50) NOT NULL,
    store_id VARCHAR(50) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    reorder_point DECIMAL(10,2) NOT NULL,
    safety_stock DECIMAL(10,2) NOT NULL,
    order_qty INT NOT NULL,
    order_value DECIMAL(14,2) NOT NULL,
    status VARCHAR(20) NOT NULL,
    drivers JSON,

    CONSTRAINT fk_rec_sku
        FOREIGN KEY (sku_id) REFERENCES sku(sku_id),

    CONSTRAINT fk_rec_store
        FOREIGN KEY (store_id) REFERENCES store(store_id),

    CONSTRAINT chk_rec_status
        CHECK (status IN ('pending', 'approved', 'rejected', 'auto_approved'))
);

DESCRIBE replenishment_rec;