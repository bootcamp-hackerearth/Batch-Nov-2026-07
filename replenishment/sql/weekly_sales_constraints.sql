-- Ensure that weekly sales records begin on Monday.

ALTER TABLE sales_weekly
ADD CONSTRAINT ck_sales_weekly_monday
CHECK (WEEKDAY(week_start) = 0);