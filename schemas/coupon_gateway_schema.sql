-- Coupon Gateway Service Database Schema
CREATE DATABASE IF NOT EXISTS coupon_gateway_db;
USE coupon_gateway_db;

-- Coupons table (centralized coupon management)
CREATE TABLE coupons (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(20) UNIQUE NOT NULL,
    discount_percent INT NOT NULL,
    expires_at DATETIME NOT NULL,
    issued_by_shop ENUM('circlek', 'mypham') NOT NULL,
    max_uses INT DEFAULT 1,
    current_uses INT DEFAULT 0,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Coupon redemptions table (track cross-platform usage)
CREATE TABLE coupon_redemptions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    coupon_id INT NOT NULL,
    redeemed_in_shop ENUM('circlek', 'mypham') NOT NULL,
    redeemed_by_user VARCHAR(50) NOT NULL,
    order_id INT NOT NULL,
    discount_amount DECIMAL(10, 2) NOT NULL,
    redeemed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (coupon_id) REFERENCES coupons(id)
);

-- User sessions table (for cross-platform authentication)
CREATE TABLE user_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) NOT NULL,
    session_token VARCHAR(255) UNIQUE NOT NULL,
    shop_origin ENUM('circlek', 'mypham') NOT NULL,
    expires_at DATETIME NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert sample coupons
INSERT INTO coupons (code, discount_percent, expires_at, issued_by_shop, max_uses) VALUES
('CIRCLEK10', 10, '2024-12-31 23:59:59', 'circlek', 100),
('MYPHAM15', 15, '2024-12-31 23:59:59', 'mypham', 50),
('WELCOME20', 20, '2024-12-31 23:59:59', 'circlek', 200),
('CROSSPLATFORM25', 25, '2024-12-31 23:59:59', 'mypham', 30);
