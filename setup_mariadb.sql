-- MariaDB 10.4+ / MySQL 8. Run once as root (XAMPP: phpMyAdmin > SQL, or mysql -u root).
CREATE DATABASE IF NOT EXISTS charta CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'charta'@'localhost' IDENTIFIED BY 'charta';
GRANT ALL PRIVILEGES ON charta.* TO 'charta'@'localhost';
FLUSH PRIVILEGES;
-- The `predictions` table is created automatically when the API starts.
