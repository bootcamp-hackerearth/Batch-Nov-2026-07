
USE replenishment_db;

CREATE TABLE IF NOT EXISTS holiday (
    holiday_id INT AUTO_INCREMENT PRIMARY KEY,
    holiday_name VARCHAR(100) NOT NULL,
    holiday_date DATE NOT NULL
);
DESCRIBE holiday;