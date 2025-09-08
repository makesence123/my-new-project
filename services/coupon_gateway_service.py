from flask import Flask, request, jsonify
import mysql.connector
from datetime import datetime, timedelta
import uuid
import json

app = Flask(__name__)
app.secret_key = 'coupon_gateway_secret_key_change_in_production'

from config.database_config import COUPON_GATEWAY_DB_CONFIG

class CouponGatewayDatabase:
    def __init__(self):
        self.config = COUPON_GATEWAY_DB_CONFIG
    
    def get_connection(self):
        return mysql.connector.connect(**self.config)
    
    def get_coupon_by_code(self, coupon_code):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM coupons WHERE code = %s AND is_active = TRUE AND expires_at > NOW()",
            (coupon_code,)
        )
        coupon = cursor.fetchone()
        cursor.close()
        conn.close()
        return coupon
    
    def create_coupon(self, code, discount_percent, expires_at, issued_by_shop, max_uses=1):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO coupons (code, discount_percent, expires_at, issued_by_shop, max_uses) VALUES (%s, %s, %s, %s, %s)",
                (code, discount_percent, expires_at, issued_by_shop, max_uses)
            )
            conn.commit()
            coupon_id = cursor.lastrowid
            cursor.close()
            conn.close()
            return coupon_id
        except mysql.connector.Error as e:
            cursor.close()
            conn.close()
            return None
    
    def validate_coupon_usage(self, coupon_id):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT current_uses, max_uses FROM coupons WHERE id = %s",
            (coupon_id,)
        )
        result = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if result and result['current_uses'] < result['max_uses']:
            return True
        return False
    
    def redeem_coupon(self, coupon_id, redeemed_in_shop, redeemed_by_user, order_id, discount_amount):
        conn = self.get_connection()
        cursor = conn.cursor()
        try:
            # Insert redemption record
            cursor.execute(
                "INSERT INTO coupon_redemptions (coupon_id, redeemed_in_shop, redeemed_by_user, order_id, discount_amount) VALUES (%s, %s, %s, %s, %s)",
                (coupon_id, redeemed_in_shop, redeemed_by_user, order_id, discount_amount)
            )
            
            # Update coupon usage count
            cursor.execute(
                "UPDATE coupons SET current_uses = current_uses + 1 WHERE id = %s",
                (coupon_id,)
            )
            
            conn.commit()
            cursor.close()
            conn.close()
            return True
        except mysql.connector.Error:
            cursor.close()
            conn.close()
            return False
    
    def get_coupon_stats(self, shop=None):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        
        if shop:
            cursor.execute(
                "SELECT COUNT(*) as total_coupons, SUM(current_uses) as total_redemptions FROM coupons WHERE issued_by_shop = %s",
                (shop,)
            )
        else:
            cursor.execute(
                "SELECT COUNT(*) as total_coupons, SUM(current_uses) as total_redemptions FROM coupons"
            )
        
        stats = cursor.fetchone()
        cursor.close()
        conn.close()
        return stats
    
    def get_cross_platform_redemptions(self):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("""
            SELECT 
                c.issued_by_shop,
                cr.redeemed_in_shop,
                COUNT(*) as redemption_count,
                SUM(cr.discount_amount) as total_discount
            FROM coupon_redemptions cr
            JOIN coupons c ON cr.coupon_id = c.id
            WHERE c.issued_by_shop != cr.redeemed_in_shop
            GROUP BY c.issued_by_shop, cr.redeemed_in_shop
        """)
        results = cursor.fetchall()
        cursor.close()
        conn.close()
        return results
    
    def create_session(self, username, shop_origin):
        conn = self.get_connection()
        cursor = conn.cursor()
        session_token = str(uuid.uuid4())
        expires_at = datetime.now() + timedelta(hours=24)
        
        try:
            cursor.execute(
                "INSERT INTO user_sessions (username, session_token, shop_origin, expires_at) VALUES (%s, %s, %s, %s)",
                (username, session_token, shop_origin, expires_at)
            )
            conn.commit()
            cursor.close()
            conn.close()
            return session_token
        except mysql.connector.Error:
            cursor.close()
            conn.close()
            return None
    
    def validate_session(self, session_token):
        conn = self.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT * FROM user_sessions WHERE session_token = %s AND expires_at > NOW()",
            (session_token,)
        )
        session = cursor.fetchone()
        cursor.close()
        conn.close()
        return session

db = CouponGatewayDatabase()

@app.route('/health')
def health_check():
    return jsonify({'status': 'healthy', 'service': 'coupon_gateway'})

@app.route('/validate_coupon', methods=['POST'])
def validate_coupon():
    data = request.get_json()
    coupon_code = data.get('coupon_code')
    shop = data.get('shop')
    total_amount = data.get('total_amount', 0)
    
    if not coupon_code or not shop:
        return jsonify({'valid': False, 'message': 'Missing required parameters'}), 400
    
    coupon = db.get_coupon_by_code(coupon_code)
    
    if not coupon:
        return jsonify({'valid': False, 'message': 'Mã giảm giá không hợp lệ hoặc đã hết hạn'}), 404
    
    # Check if coupon has remaining uses
    if not db.validate_coupon_usage(coupon['id']):
        return jsonify({'valid': False, 'message': 'Mã giảm giá đã hết lượt sử dụng'}), 400
    
    # Calculate discount
    discount_amount = total_amount * (coupon['discount_percent'] / 100)
    
    return jsonify({
        'valid': True,
        'coupon_id': coupon['id'],
        'discount_percent': coupon['discount_percent'],
        'discount_amount': discount_amount,
        'issued_by_shop': coupon['issued_by_shop'],
        'cross_platform': coupon['issued_by_shop'] != shop
    })

@app.route('/redeem_coupon', methods=['POST'])
def redeem_coupon():
    data = request.get_json()
    coupon_code = data.get('coupon_code')
    shop = data.get('shop')
    order_id = data.get('order_id')
    user_id = data.get('user_id')
    discount_amount = data.get('discount_amount')
    
    if not all([coupon_code, shop, order_id, user_id, discount_amount]):
        return jsonify({'success': False, 'message': 'Missing required parameters'}), 400
    
    coupon = db.get_coupon_by_code(coupon_code)
    
    if not coupon:
        return jsonify({'success': False, 'message': 'Coupon not found'}), 404
    
    # Check if coupon can still be used
    if not db.validate_coupon_usage(coupon['id']):
        return jsonify({'success': False, 'message': 'Coupon usage limit exceeded'}), 400
    
    # Redeem the coupon
    success = db.redeem_coupon(coupon['id'], shop, str(user_id), order_id, discount_amount)
    
    if success:
        return jsonify({
            'success': True,
            'message': 'Coupon redeemed successfully',
            'cross_platform': coupon['issued_by_shop'] != shop
        })
    else:
        return jsonify({'success': False, 'message': 'Failed to redeem coupon'}), 500

@app.route('/create_coupon', methods=['POST'])
def create_coupon():
    data = request.get_json()
    code = data.get('code')
    discount_percent = data.get('discount_percent')
    expires_at = data.get('expires_at')
    issued_by_shop = data.get('issued_by_shop')
    max_uses = data.get('max_uses', 1)
    
    if not all([code, discount_percent, expires_at, issued_by_shop]):
        return jsonify({'success': False, 'message': 'Missing required parameters'}), 400
    
    # Validate discount percent
    if not (1 <= discount_percent <= 100):
        return jsonify({'success': False, 'message': 'Discount percent must be between 1 and 100'}), 400
    
    # Parse expires_at datetime
    try:
        expires_datetime = datetime.strptime(expires_at, '%Y-%m-%d %H:%M:%S')
    except ValueError:
        try:
            expires_datetime = datetime.strptime(expires_at, '%Y-%m-%d')
        except ValueError:
            return jsonify({'success': False, 'message': 'Invalid date format'}), 400
    
    coupon_id = db.create_coupon(code, discount_percent, expires_datetime, issued_by_shop, max_uses)
    
    if coupon_id:
        return jsonify({
            'success': True,
            'message': 'Coupon created successfully',
            'coupon_id': coupon_id
        })
    else:
        return jsonify({'success': False, 'message': 'Failed to create coupon (code may already exist)'}), 500

@app.route('/stats')
def get_stats():
    overall_stats = db.get_coupon_stats()
    circlek_stats = db.get_coupon_stats('circlek')
    mypham_stats = db.get_coupon_stats('mypham')
    cross_platform_redemptions = db.get_cross_platform_redemptions()
    
    return jsonify({
        'overall': overall_stats,
        'circlek': circlek_stats,
        'mypham': mypham_stats,
        'cross_platform_redemptions': cross_platform_redemptions
    })

@app.route('/create_session', methods=['POST'])
def create_session():
    data = request.get_json()
    username = data.get('username')
    shop_origin = data.get('shop_origin')
    
    if not username or not shop_origin:
        return jsonify({'success': False, 'message': 'Missing required parameters'}), 400
    
    session_token = db.create_session(username, shop_origin)
    
    if session_token:
        return jsonify({
            'success': True,
            'session_token': session_token
        })
    else:
        return jsonify({'success': False, 'message': 'Failed to create session'}), 500

@app.route('/validate_session', methods=['POST'])
def validate_session():
    data = request.get_json()
    session_token = data.get('session_token')
    
    if not session_token:
        return jsonify({'valid': False, 'message': 'Missing session token'}), 400
    
    session = db.validate_session(session_token)
    
    if session:
        return jsonify({
            'valid': True,
            'username': session['username'],
            'shop_origin': session['shop_origin']
        })
    else:
        return jsonify({'valid': False, 'message': 'Invalid or expired session'}), 401

@app.route('/coupons')
def list_coupons():
    shop = request.args.get('shop')
    
    conn = db.get_connection()
    cursor = conn.cursor(dictionary=True)
    
    if shop:
        cursor.execute(
            "SELECT code, discount_percent, expires_at, issued_by_shop, current_uses, max_uses, is_active FROM coupons WHERE issued_by_shop = %s ORDER BY created_at DESC",
            (shop,)
        )
    else:
        cursor.execute(
            "SELECT code, discount_percent, expires_at, issued_by_shop, current_uses, max_uses, is_active FROM coupons ORDER BY created_at DESC"
        )
    
    coupons = cursor.fetchall()
    cursor.close()
    conn.close()
    
    # Convert datetime objects to strings for JSON serialization
    for coupon in coupons:
        coupon['expires_at'] = coupon['expires_at'].strftime('%Y-%m-%d %H:%M:%S')
    
    return jsonify(coupons)

if __name__ == '__main__':
    app.run(debug=True, port=5003)
