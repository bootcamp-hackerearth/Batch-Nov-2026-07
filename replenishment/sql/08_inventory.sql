CREATE TABLE IF NOT EXISTS inventory (
    sku_id VARCHAR(50) NOT NULL,
    store_id VARCHAR(50) NOT NULL,
    on_hand INT NOT NULL DEFAULT 0,
    on_order INT NOT NULL DEFAULT 0,

    PRIMARY KEY (sku_id, store_id),

    CONSTRAINT fk_inventory_sku
        FOREIGN KEY (sku_id) REFERENCES sku(sku_id),

    CONSTRAINT fk_inventory_store
        FOREIGN KEY (store_id) REFERENCES store(store_id),

    CONSTRAINT chk_inventory_on_hand
        CHECK (on_hand >= 0),

    CONSTRAINT chk_inventory_on_order
        CHECK (on_order >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;