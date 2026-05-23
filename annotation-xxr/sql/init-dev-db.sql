CREATE DATABASE IF NOT EXISTS ry_dev
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'kelin_dev'@'localhost' IDENTIFIED BY 'kelin_dev_123';
CREATE USER IF NOT EXISTS 'kelin_dev'@'127.0.0.1' IDENTIFIED BY 'kelin_dev_123';

GRANT ALL PRIVILEGES ON ry_dev.* TO 'kelin_dev'@'localhost';
GRANT ALL PRIVILEGES ON ry_dev.* TO 'kelin_dev'@'127.0.0.1';

FLUSH PRIVILEGES;
