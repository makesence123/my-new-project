-- CircleK Service Database Schema
CREATE DATABASE IF NOT EXISTS circlek_db;
USE circlek_db;

-- Users table (local to CircleK)
CREATE TABLE users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('admin', 'customer') DEFAULT 'customer',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Products table (only CircleK products)
CREATE TABLE products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    description TEXT,
    stock INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Orders table (CircleK orders only)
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
('admin_circlek', 'pbkdf2:sha256:260000$salt$hash', 'admin'),
('customer1', 'pbkdf2:sha256:260000$salt$hash', 'customer');

INSERT INTO products (name, price, description, stock) VALUES
('Coca Cola', 15000, 'Nước ngọt Coca Cola 330ml', 100),
('Bánh mì sandwich', 25000, 'Bánh mì sandwich thịt nguội', 50),
('Snack khoai tây', 12000, 'Snack khoai tây vị tự nhiên', 80),
('Nước suối', 8000, 'Nước suối tinh khiết 500ml', 120),
('Kẹo cao su', 5000, 'Kẹo cao su không đường', 200);
