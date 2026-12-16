-- Run once as the MySQL root user:  mysql -u root -p -e "source sql/00_create_databases.sql"

CREATE DATABASE IF NOT EXISTS replenishment_db
    CHARACTER SET utf8mb4;
CREATE DATABASE IF NOT EXISTS replen_test
    CHARACTER SET utf8mb4;
