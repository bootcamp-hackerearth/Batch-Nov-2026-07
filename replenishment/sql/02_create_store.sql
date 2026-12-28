
CREATE TABLE store (
    store_id VARCHAR(50) PRIMARY KEY,
    format VARCHAR(20),
    region VARCHAR(100),
    store_name VARCHAR(100) NOT NULL DEFAULT 'Unknown Store',

    CONSTRAINT chk_store_format
        CHECK (format IN ('flagship', 'standard', 'express'))
);
