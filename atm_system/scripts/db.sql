CREATE DATABASE biometric_atm CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'atmuser'@'localhost' IDENTIFIED BY 'atm_password_123';
GRANT ALL PRIVILEGES ON biometric_atm.* TO 'atmuser'@'localhost';
FLUSH PRIVILEGES;
USE biometric_atm;
SHOW TABLES;