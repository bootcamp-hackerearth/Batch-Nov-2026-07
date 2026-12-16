-- RET-CP-01 data model, table sku: product master used for replenishment.
-- Run:  mysql -u replen_user -p replenishment_db -e "source sql/01_sku.sql"
-- MySQL always names a primary key PRIMARY, whatever name you give it.
CREATE TABLE IF NOT EXISTS sku (
    sku_id          VARCHAR(50)    NOT NULL COMMENT 'unique product code',
    category        VARCHAR(100)   NOT NULL COMMENT 'used for model grouping',
    case_pack       INT            NOT NULL COMMENT 'must be 1 or more',
    moq             INT            NOT NULL DEFAULT 0 COMMENT 'minimum order quantity, 0 if none',
    lead_time_days  INT            NOT NULL COMMENT '1 to 60',
    unit_cost       DECIMAL(12,2)  NOT NULL COMMENT 'cost in INR',
    PRIMARY KEY (sku_id),
    CONSTRAINT ck_sku_case_pack CHECK (case_pack >= 1),
    CONSTRAINT ck_sku_moq CHECK (moq >= 0),
    CONSTRAINT ck_sku_lead_time CHECK (lead_time_days BETWEEN 1 AND 60),
    CONSTRAINT ck_sku_unit_cost CHECK (unit_cost >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
