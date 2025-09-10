-- MyPham Service Database Schema
CREATE DATABASE IF NOT EXISTS mypham_db;
USE mypham_db;

-- Users table (local to MyPham)
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin', 'customer') DEFAULT 'customer',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Products table (only MyPham products)
CREATE TABLE products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    description TEXT,
    stock INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Orders table (MyPham orders only)
CREATE TABLE orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    total_price DECIMAL(10, 2) NOT NULL,
    discount_amount DECIMAL(10, 2) DEFAULT 0,
    final_price DECIMAL(10, 2) NOT NULL,
    coupon_code VARCHAR(20) NULL,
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

-- Insert sample data
INSERT INTO users (username, password_hash, role) VALUES
('admin_mypham', 'pbkdf2:sha256:260000$salt$hash', 'admin'),
('customer1', 'pbkdf2:sha256:260000$salt$hash', 'customer');

INSERT INTO products (name, price, description, stock) VALUES
('Son môi Maybelline', 150000, 'Son môi lâu trôi màu đỏ', 30),
('Kem dưỡng da Olay', 250000, 'Kem dưỡng da chống lão hóa', 25),
('Mascara Loreal', 180000, 'Mascara làm dài mi', 40),
('Phấn phủ Innisfree', 120000, 'Phấn phủ kiềm dầu tự nhiên', 35),
('Nước tẩy trang Bioderma', 200000, 'Nước tẩy trang dịu nhẹ', 50);
