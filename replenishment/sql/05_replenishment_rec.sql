-- RET-CP-01 replenishment recommendations.
-- MySQL JSON is used in place of the PostgreSQL-specific JSONB in the PDF.
-- UUID values are stored as CHAR(36).
CREATE TABLE IF NOT EXISTS replenishment_rec (
    rec_id          CHAR(36)       NOT NULL COMMENT 'recommendation identifier',
    sku_id          VARCHAR(50)    NOT NULL,
    store_id        VARCHAR(50)    NOT NULL,
    created_at      TIMESTAMP      NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT 'UTC',
    reorder_point   DECIMAL(10,2)  NOT NULL,
    safety_stock    DECIMAL(10,2)  NOT NULL,
    order_qty       INT            NOT NULL COMMENT 'must be a multiple of sku.case_pack',
    order_value     DECIMAL(14,2)  NOT NULL COMMENT 'order_qty multiplied by unit_cost',
    status          VARCHAR(20)    NOT NULL,
    drivers         JSON           NOT NULL COMMENT 'list of explanatory strings (F-08)',

    PRIMARY KEY (rec_id),

    CONSTRAINT fk_replenishment_rec_sku_id_sku
        FOREIGN KEY (sku_id) REFERENCES sku(sku_id),
    CONSTRAINT fk_replenishment_rec_store_id_store
        FOREIGN KEY (store_id) REFERENCES store(store_id),
    CONSTRAINT ck_replenishment_rec_status
        CHECK (status IN ('pending', 'approved', 'rejected', 'auto_approved')),
    CONSTRAINT ck_replenishment_rec_order_qty
        CHECK (order_qty >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
