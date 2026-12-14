USE replenishment_db;

CREATE TABLE store (
    store_id VARCHAR(50) PRIMARY KEY,
    format VARCHAR(20),
    region VARCHAR(100),

    CONSTRAINT chk_store_format
    CHECK (format IN ('flagship', 'standard', 'express'))
);
DESCRIBE store;