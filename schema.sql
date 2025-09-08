-- Create database
CREATE DATABASE IF NOT EXISTS coupon_system;
USE coupon_system;

-- Users table
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin', 'customer') DEFAULT 'customer',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Products table
CREATE TABLE products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    shop ENUM('circlek', 'mypham') NOT NULL,
    description TEXT,
    stock INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Orders table
CREATE TABLE orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    shop ENUM('circlek', 'mypham') NOT NULL,
    total_price DECIMAL(10, 2) NOT NULL,
    discount_amount DECIMAL(10, 2) DEFAULT 0,
    final_price DECIMAL(10, 2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Order items table
CREATE TABLE order_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);

-- Coupons table
CREATE TABLE coupons (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(20) UNIQUE NOT NULL,
    discount_percent INT NOT NULL,
    expires_at DATETIME NOT NULL,
    issued_by_shop ENUM('circlek', 'mypham') NOT NULL,
    used_by_order_id INT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (used_by_order_id) REFERENCES orders(id)
);

-- Coupon redemptions table
CREATE TABLE coupon_redemptions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    coupon_id INT NOT NULL,
    redeemed_in_shop ENUM('circlek', 'mypham') NOT NULL,
    redeemed_by_user INT NOT NULL,
    order_id INT NOT NULL,
    redeemed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (coupon_id) REFERENCES coupons(id),
    FOREIGN KEY (redeemed_by_user) REFERENCES users(id),
    FOREIGN KEY (order_id) REFERENCES orders(id)
);

-- Insert sample data
INSERT INTO users (username, password_hash, role) VALUES
('admin_circlek', 'pbkdf2:sha256:260000$salt$hash', 'admin'),
('admin_mypham', 'pbkdf2:sha256:260000$salt$hash', 'admin'),
('customer1', 'pbkdf2:sha256:260000$salt$hash', 'customer');

INSERT INTO products (name, price, shop, description, stock) VALUES
('Coca Cola', 15000, 'circlek', 'Nước ngọt Coca Cola 330ml', 100),
('Bánh mì sandwich', 25000, 'circlek', 'Bánh mì sandwich thịt nguội', 50),
('Snack khoai tây', 12000, 'circlek', 'Snack khoai tây vị tự nhiên', 80),
('Son môi Maybelline', 150000, 'mypham', 'Son môi lâu trôi màu đỏ', 30),
('Kem dưỡng da Olay', 250000, 'mypham', 'Kem dưỡng da chống lão hóa', 25),
('Mascara Loreal', 180000, 'mypham', 'Mascara làm dài mi', 40);

INSERT INTO coupons (code, discount_percent, expires_at, issued_by_shop) VALUES
('CIRCLEK10', 10, '2024-12-31 23:59:59', 'circlek'),
('MYPHAM15', 15, '2024-12-31 23:59:59', 'mypham'),
('WELCOME20', 20, '2024-12-31 23:59:59', 'circlek');
