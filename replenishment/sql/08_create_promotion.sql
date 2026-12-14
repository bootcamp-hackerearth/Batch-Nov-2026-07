
USE replenishment_db;

CREATE TABLE IF NOT EXISTS promotion (
    promotion_id INT AUTO_INCREMENT PRIMARY KEY,
    sku_id VARCHAR(50) NOT NULL,
    store_id VARCHAR(50) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,

    CONSTRAINT fk_promotion_sku
        FOREIGN KEY (sku_id)
        REFERENCES sku(sku_id),

    CONSTRAINT fk_promotion_store
        FOREIGN KEY (store_id)
        REFERENCES store(store_id)
);
DESCRIBE promotion;