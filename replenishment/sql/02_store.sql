-- RET-CP-01 store master table.
CREATE TABLE IF NOT EXISTS store (
    store_id VARCHAR(50) NOT NULL,
    format   VARCHAR(50) NOT NULL,
    region   VARCHAR(100) NOT NULL,
    PRIMARY KEY (store_id),
    CONSTRAINT ck_store_format CHECK (format IN ('flagship', 'standard', 'express'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
