-- RET-CP-01 forecast rows per model run.
-- MySQL representation of the PDF's UUID field: CHAR(36).
CREATE TABLE IF NOT EXISTS forecast (
    run_id       CHAR(36)       NOT NULL COMMENT 'forecast run identifier',
    sku_id       VARCHAR(50)    NOT NULL,
    store_id     VARCHAR(50)    NOT NULL,
    week_start   DATE           NOT NULL COMMENT 'forecast week',
    model        VARCHAR(100)   NOT NULL COMMENT 'baseline or lgbm_<category>',
    units        DECIMAL(10,2)  NOT NULL COMMENT 'forecast units',
    provisional  BOOLEAN        NOT NULL DEFAULT FALSE COMMENT 'true for new products (F-09)',

    is_holdout   BOOLEAN        NOT NULL DEFAULT FALSE,

    PRIMARY KEY (run_id, sku_id, store_id, week_start, model),

    CONSTRAINT fk_forecast_sku_id_sku
        FOREIGN KEY (sku_id) REFERENCES sku(sku_id),
    CONSTRAINT fk_forecast_store_id_store
        FOREIGN KEY (store_id) REFERENCES store(store_id),
    CONSTRAINT ck_forecast_model
        CHECK (model = 'baseline' OR model LIKE 'lgbm_%')
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
