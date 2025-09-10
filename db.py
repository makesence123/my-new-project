import pymysql
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

class Database:
    def __init__(self):
        self.connection = None
        self.connect()
    
    def connect(self):
        try:
            self.connection = pymysql.connect(
                host='localhost',
                user='root',
                password='',  # Change this to your MySQL password
                database='coupon_system',
                charset='utf8mb4',
                cursorclass=pymysql.cursors.DictCursor
            )
        except Exception as e:
            print(f"Database connection error: {e}")
    
    def execute_query(self, query, params=None):
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query, params)
                self.connection.commit()
                return cursor.fetchall()
        except Exception as e:
            print(f"Query execution error: {e}")
            return None
    
    def execute_single(self, query, params=None):
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query, params)
                self.connection.commit()
                return cursor.fetchone()
        except Exception as e:
            print(f"Query execution error: {e}")
            return None
    
    def get_user_by_username(self, username):
        query = "SELECT * FROM users WHERE username = %s"
        return self.execute_single(query, (username,))
    
    def create_user(self, username, password, role='customer'):
        password_hash = generate_password_hash(password)
        query = "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s)"
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query, (username, password_hash, role))
                self.connection.commit()
                return cursor.lastrowid
        except Exception as e:
            print(f"User creation error: {e}")
            return None
    
    def verify_password(self, stored_hash, password):
        return check_password_hash(stored_hash, password)
    
    def get_products_by_shop(self, shop):
        query = "SELECT * FROM products WHERE shop = %s AND stock > 0"
        return self.execute_query(query, (shop,))
    
    def get_product_by_id(self, product_id):
        query = "SELECT * FROM products WHERE id = %s"
        return self.execute_single(query, (product_id,))
    
    def create_product(self, name, price, shop, description, stock):
        query = "INSERT INTO products (name, price, shop, description, stock) VALUES (%s, %s, %s, %s, %s)"
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query, (name, price, shop, description, stock))
                self.connection.commit()
                return cursor.lastrowid
        except Exception as e:
            print(f"Product creation error: {e}")
            return None
    
    def get_coupon_by_code(self, code):
        query = "SELECT * FROM coupons WHERE code = %s AND is_active = 1 AND expires_at > NOW() AND used_by_order_id IS NULL"
        return self.execute_single(query, (code,))
    
    def create_coupon(self, code, discount_percent, expires_at, issued_by_shop):
        query = "INSERT INTO coupons (code, discount_percent, expires_at, issued_by_shop) VALUES (%s, %s, %s, %s)"
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query, (code, discount_percent, expires_at, issued_by_shop))
                self.connection.commit()
                return cursor.lastrowid
        except Exception as e:
            print(f"Coupon creation error: {e}")
            return None
    
    def create_order(self, user_id, shop, total_price, discount_amount, final_price):
        query = "INSERT INTO orders (user_id, shop, total_price, discount_amount, final_price) VALUES (%s, %s, %s, %s, %s)"
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query, (user_id, shop, total_price, discount_amount, final_price))
                self.connection.commit()
                return cursor.lastrowid
        except Exception as e:
            print(f"Order creation error: {e}")
            return None
    
    def create_order_item(self, order_id, product_id, quantity, price):
        query = "INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (%s, %s, %s, %s)"
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query, (order_id, product_id, quantity, price))
                self.connection.commit()
                return cursor.lastrowid
        except Exception as e:
            print(f"Order item creation error: {e}")
            return None
    
    def use_coupon(self, coupon_id, order_id, user_id, shop):
        # Mark coupon as used
        query1 = "UPDATE coupons SET used_by_order_id = %s WHERE id = %s"
        # Record redemption
        query2 = "INSERT INTO coupon_redemptions (coupon_id, redeemed_in_shop, redeemed_by_user, order_id) VALUES (%s, %s, %s, %s)"
        
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query1, (order_id, coupon_id))
                cursor.execute(query2, (coupon_id, shop, user_id, order_id))
                self.connection.commit()
                return True
        except Exception as e:
            print(f"Coupon usage error: {e}")
            return False
    
    def update_product_stock(self, product_id, quantity):
        query = "UPDATE products SET stock = stock - %s WHERE id = %s"
        try:
            with self.connection.cursor() as cursor:
                cursor.execute(query, (quantity, product_id))
                self.connection.commit()
                return True
        except Exception as e:
            print(f"Stock update error: {e}")
            return False
