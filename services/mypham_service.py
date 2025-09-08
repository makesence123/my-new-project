from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import requests
import json

app = Flask(__name__, template_folder='../templates')
app.secret_key = 'mypham_secret_key_change_in_production'

from config.database_config import MYPHAM_DB_CONFIG, API_GATEWAY_CONFIG

class MyPhamDatabase:
    def __init__(self):
        self.config = MYPHAM_DB_CONFIG
    
    def get_connection(self):
        return mysql.connector.connect(**self.config)
    
    def get_user_by_username(self, username):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        return user
    
    def create_user(self, username, password):
        conn = self.get_connection()
        cursor = conn.cursor()
        password_hash = generate_password_hash(password)
        try:
            cursor.execute(
                "INSERT INTO users (username, password_hash) VALUES (%s, %s)",
                (username, password_hash)
            )
            conn.commit()
            user_id = cursor.lastrowid
            cursor.close()
            conn.close()
            return user_id
        except mysql.connector.Error:
            cursor.close()
            conn.close()
            return None
    
    def verify_password(self, password_hash, password):
        return check_password_hash(password_hash, password)
    
    def get_products(self):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products WHERE stock > 0 ORDER BY name")
        products = cursor.fetchall()
        cursor.close()
        conn.close()
        return products
    
    def get_product_by_id(self, product_id):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM products WHERE id = %s", (product_id,))
        product = cursor.fetchone()
        cursor.close()
        conn.close()
        return product
    
    def create_order(self, user_id, total_price, discount_amount, final_price, coupon_code=None):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO orders (user_id, total_price, discount_amount, final_price, coupon_code) VALUES (%s, %s, %s, %s, %s)",
                (user_id, total_price, discount_amount, final_price, coupon_code)
            )
            conn.commit()
            order_id = cursor.lastrowid
            cursor.close()
            conn.close()
            return order_id
        except mysql.connector.Error:
            cursor.close()
            conn.close()
            return None
    
    def create_order_item(self, order_id, product_id, quantity, price):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (%s, %s, %s, %s)",
            (order_id, product_id, quantity, price)
        )
        conn.commit()
        cursor.close()
        conn.close()
    
    def update_product_stock(self, product_id, quantity):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE products SET stock = stock - %s WHERE id = %s",
            (quantity, product_id)
        )
        conn.commit()
        cursor.close()
        conn.close()
    
    def create_product(self, name, price, description, stock):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO products (name, price, description, stock) VALUES (%s, %s, %s, %s)",
                (name, price, description, stock)
            )
            conn.commit()
            product_id = cursor.lastrowid
            cursor.close()
            conn.close()
            return product_id
        except mysql.connector.Error:
            cursor.close()
            conn.close()
            return None

db = MyPhamDatabase()
SHOP_NAME = 'mypham'
SHOP_DISPLAY_NAME = 'MyPhamShop'

def validate_coupon(coupon_code, total_amount):
    try:
        response = requests.post(f"{API_GATEWAY_CONFIG['coupon_gateway_url']}/validate_coupon", 
                               json={
                                   'coupon_code': coupon_code,
                                   'shop': SHOP_NAME,
                                   'total_amount': total_amount
                               }, timeout=5)
        if response.status_code == 200:
            return response.json()
        return {'valid': False, 'message': 'Coupon service unavailable'}
    except requests.RequestException:
        return {'valid': False, 'message': 'Coupon service unavailable'}

def redeem_coupon(coupon_code, order_id, user_id, discount_amount):
    try:
        response = requests.post(f"{API_GATEWAY_CONFIG['coupon_gateway_url']}/redeem_coupon",
                               json={
                                   'coupon_code': coupon_code,
                                   'shop': SHOP_NAME,
                                   'order_id': order_id,
                                   'user_id': user_id,
                                   'discount_amount': discount_amount
                               }, timeout=5)
        return response.status_code == 200
    except requests.RequestException:
        return False

@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    products = db.get_products()
    return render_template('products.html', products=products, shop_name=SHOP_DISPLAY_NAME)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = db.get_user_by_username(username)
        if user and db.verify_password(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            flash('Đăng nhập thành công!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Tên đăng nhập hoặc mật khẩu không đúng!', 'error')
    
    return render_template('login.html', shop_name=SHOP_DISPLAY_NAME)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        if db.get_user_by_username(username):
            flash('Tên đăng nhập đã tồn tại!', 'error')
        else:
            user_id = db.create_user(username, password)
            if user_id:
                flash('Đăng ký thành công! Vui lòng đăng nhập.', 'success')
                return redirect(url_for('login'))
            else:
                flash('Có lỗi xảy ra khi đăng ký!', 'error')
    
    return render_template('register.html', shop_name=SHOP_DISPLAY_NAME)

@app.route('/logout')
def logout():
    session.clear()
    flash('Đã đăng xuất thành công!', 'success')
    return redirect(url_for('login'))

@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Vui lòng đăng nhập'})
    
    product_id = int(request.form['product_id'])
    quantity = int(request.form.get('quantity', 1))
    
    product = db.get_product_by_id(product_id)
    if not product:
        return jsonify({'success': False, 'message': 'Sản phẩm không tồn tại'})
    
    if 'cart' not in session:
        session['cart'] = {}
    
    cart = session['cart']
    if str(product_id) in cart:
        cart[str(product_id)]['quantity'] += quantity
    else:
        cart[str(product_id)] = {
            'name': product['name'],
            'price': float(product['price']),
            'quantity': quantity
        }
    
    session['cart'] = cart
    return jsonify({'success': True, 'message': 'Đã thêm vào giỏ hàng'})

@app.route('/cart')
def cart():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    cart = session.get('cart', {})
    total = sum(item['price'] * item['quantity'] for item in cart.values())
    
    return render_template('cart.html', cart=cart, total=total, shop_name=SHOP_DISPLAY_NAME)

@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    cart = session.get('cart', {})
    if not cart:
        flash('Giỏ hàng trống!', 'error')
        return redirect(url_for('index'))
    
    total = sum(item['price'] * item['quantity'] for item in cart.values())
    discount_amount = 0
    coupon_code = None
    
    if request.method == 'POST':
        coupon_code = request.form.get('coupon_code', '').strip()
        
        if coupon_code:
            coupon_result = validate_coupon(coupon_code, total)
            if coupon_result['valid']:
                discount_amount = coupon_result['discount_amount']
                flash(f'Áp dụng mã giảm giá {coupon_code} thành công! Giảm {coupon_result["discount_percent"]}%', 'success')
            else:
                flash(coupon_result['message'], 'error')
                return render_template('checkout.html', cart=cart, total=total, shop_name=SHOP_DISPLAY_NAME)
        
        final_price = total - discount_amount
        
        # Create order
        order_id = db.create_order(session['user_id'], total, discount_amount, final_price, coupon_code)
        
        if order_id:
            # Create order items and update stock
            for product_id, item in cart.items():
                db.create_order_item(order_id, int(product_id), item['quantity'], item['price'])
                db.update_product_stock(int(product_id), item['quantity'])
            
            if coupon_code and discount_amount > 0:
                redeem_coupon(coupon_code, order_id, session['user_id'], discount_amount)
            
            session.pop('cart', None)
            flash(f'Đặt hàng thành công! Mã đơn hàng: {order_id}', 'success')
            return redirect(url_for('index'))
        else:
            flash('Có lỗi xảy ra khi đặt hàng!', 'error')
    
    return render_template('checkout.html', cart=cart, total=total, shop_name=SHOP_DISPLAY_NAME)

@app.route('/admin')
def admin_dashboard():
    if 'user_id' not in session or session.get('role') != 'admin':
        flash('Bạn không có quyền truy cập!', 'error')
        return redirect(url_for('index'))
    
    return render_template('admin_dashboard.html', shop_name=SHOP_DISPLAY_NAME, shop_code=SHOP_NAME)

@app.route('/admin/add_product', methods=['POST'])
def add_product():
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Không có quyền'})
    
    name = request.form['name']
    price = float(request.form['price'])
    description = request.form['description']
    stock = int(request.form['stock'])
    
    product_id = db.create_product(name, price, description, stock)
    if product_id:
        return jsonify({'success': True, 'message': 'Thêm sản phẩm thành công'})
    else:
        return jsonify({'success': False, 'message': 'Có lỗi xảy ra'})

@app.route('/admin/add_coupon', methods=['POST'])
def add_coupon():
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({'success': False, 'message': 'Không có quyền'})
    
    code = request.form['code']
    discount_percent = int(request.form['discount_percent'])
    expires_at = request.form['expires_at']
    max_uses = int(request.form.get('max_uses', 1))
    
    try:
        response = requests.post(f"{API_GATEWAY_CONFIG['coupon_gateway_url']}/create_coupon",
                               json={
                                   'code': code,
                                   'discount_percent': discount_percent,
                                   'expires_at': expires_at,
                                   'issued_by_shop': SHOP_NAME,
                                   'max_uses': max_uses
                               }, timeout=5)
        if response.status_code == 200:
            return jsonify({'success': True, 'message': 'Tạo mã giảm giá thành công'})
        else:
            return jsonify({'success': False, 'message': 'Có lỗi xảy ra khi tạo coupon'})
    except requests.RequestException:
        return jsonify({'success': False, 'message': 'Không thể kết nối đến coupon service'})

@app.route('/health')
def health_check():
    return jsonify({'status': 'healthy', 'service': 'mypham'})

@app.route('/api/products')
def api_products():
    products = db.get_products()
    return jsonify(products)

if __name__ == '__main__':
    app.run(debug=True, port=5002)
