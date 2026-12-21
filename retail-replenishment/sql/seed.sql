USE retail_replenishment;

INSERT INTO sku (sku_id, category, case_pack, moq, lead_time_days, unit_cost)
VALUES ('SKU-001', 'Snacks', 6, 6, 5, 25.00)
ON DUPLICATE KEY UPDATE category = VALUES(category);

INSERT INTO store (store_id, format, region)
VALUES ('STORE-001', 'Supermarket', 'South')
ON DUPLICATE KEY UPDATE format = VALUES(format);

INSERT INTO inventory_position (sku_id, store_id, on_hand, on_order, reserved)
VALUES ('SKU-001', 'STORE-001', 20, 0, 0)
ON DUPLICATE KEY UPDATE on_hand = VALUES(on_hand);
