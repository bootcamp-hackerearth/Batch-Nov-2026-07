
CREATE TABLE sku (
    sku_id VARCHAR(50) PRIMARY KEY,
    category VARCHAR(100) NOT NULL,
    case_pack INT NOT NULL,
    moq INT NOT NULL DEFAULT 0,
    lead_time_days INT NOT NULL,
    unit_cost DECIMAL(12,2) NOT NULL,
    product_name VARCHAR(100) NOT NULL DEFAULT 'Unknown Product',

    CONSTRAINT chk_sku_case_pack
        CHECK (case_pack >= 1),

    CONSTRAINT chk_sku_moq
        CHECK (moq >= 0),

    CONSTRAINT chk_sku_lead_time
        CHECK (lead_time_days BETWEEN 1 AND 60)
);
