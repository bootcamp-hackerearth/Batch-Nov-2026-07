CREATE TABLE IF NOT EXISTS promotion (
    promo_id INT NOT NULL AUTO_INCREMENT,
    sku_id VARCHAR(50) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    PRIMARY KEY (promo_id),
    CONSTRAINT fk_promotion_sku_id_sku FOREIGN KEY (sku_id) REFERENCES sku(sku_id)
);

CREATE TABLE IF NOT EXISTS holiday (
    holiday_date DATE NOT NULL,
    name VARCHAR(100) NOT NULL,
    PRIMARY KEY (holiday_date)
);
