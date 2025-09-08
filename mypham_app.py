from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from db import Database
from datetime import datetime
import json

app = Flask(__name__)
app.secret_key = 'mypham_secret_key_change_in_production'

db = Database()
SHOP_NAME = 'mypham'
SHOP_DISPLAY_NAME = 'MyPhamShop'

@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    products = db.get_products_by_shop(SHOP_NAME)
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
            coupon = db.get_coupon_by_code(coupon_code)
            if coupon:
                discount_amount = total * (coupon['discount_percent'] / 100)
                flash(f'Áp dụng mã giảm giá {coupon_code} thành công! Giảm {coupon["discount_percent"]}%', 'success')
            else:
                flash('Mã giảm giá không hợp lệ hoặc đã hết hạn!', 'error')
                return render_template('checkout.html', cart=cart, total=total, shop_name=SHOP_DISPLAY_NAME)
        
        final_price = total - discount_amount
        
        # Create order
        order_id = db.create_order(session['user_id'], SHOP_NAME, total, discount_amount, final_price)
        
        if order_id:
            # Create order items and update stock
            for product_id, item in cart.items():
                db.create_order_item(order_id, int(product_id), item['quantity'], item['price'])
                db.update_product_stock(int(product_id), item['quantity'])
            
            # Use coupon if applied
            if coupon_code and discount_amount > 0:
                coupon = db.get_coupon_by_code(coupon_code)
                if coupon:
                    db.use_coupon(coupon['id'], order_id, session['user_id'], SHOP_NAME)
            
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
    
    product_id = db.create_product(name, price, SHOP_NAME, description, stock)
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
    
    coupon_id = db.create_coupon(code, discount_percent, expires_at, SHOP_NAME)
    if coupon_id:
        return jsonify({'success': True, 'message': 'Tạo mã giảm giá thành công'})
    else:
        return jsonify({'success': False, 'message': 'Có lỗi xảy ra'})

if __name__ == '__main__':
    app.run(debug=True, port=5002)
