from flask import Flask, request, jsonify, redirect, render_template
import requests
from datetime import datetime
import json

app = Flask(__name__, template_folder='../templates')
app.secret_key = 'api_gateway_secret_key_change_in_production'

from config.database_config import API_GATEWAY_CONFIG

# Service URLs
CIRCLEK_SERVICE_URL = API_GATEWAY_CONFIG['circlek_service_url']
MYPHAM_SERVICE_URL = API_GATEWAY_CONFIG['mypham_service_url']
COUPON_GATEWAY_URL = API_GATEWAY_CONFIG['coupon_gateway_url']

class ServiceProxy:
    def __init__(self):
        self.services = {
            'circlek': CIRCLEK_SERVICE_URL,
            'mypham': MYPHAM_SERVICE_URL,
            'coupon_gateway': COUPON_GATEWAY_URL
        }
    
    def forward_request(self, service_name, path, method='GET', data=None, json_data=None, params=None):
        """Forward request to the appropriate service"""
        if service_name not in self.services:
            return {'error': 'Service not found'}, 404
        
        service_url = self.services[service_name]
        url = f"{service_url}{path}"
        
        try:
            if method == 'GET':
                response = requests.get(url, params=params, timeout=10)
            elif method == 'POST':
                if json_data:
                    response = requests.post(url, json=json_data, timeout=10)
                else:
                    response = requests.post(url, data=data, timeout=10)
            elif method == 'PUT':
                if json_data:
                    response = requests.put(url, json=json_data, timeout=10)
                else:
                    response = requests.put(url, data=data, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, timeout=10)
            else:
                return {'error': 'Method not supported'}, 405
            
            return response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text, response.status_code
            
        except requests.exceptions.Timeout:
            return {'error': f'{service_name} service timeout'}, 504
        except requests.exceptions.ConnectionError:
            return {'error': f'{service_name} service unavailable'}, 503
        except requests.exceptions.RequestException as e:
            return {'error': f'{service_name} service error: {str(e)}'}, 500
    
    def check_service_health(self, service_name):
        """Check if a service is healthy"""
        try:
            service_url = self.services[service_name]
            response = requests.get(f"{service_url}/health", timeout=5)
            return response.status_code == 200
        except:
            return False

proxy = ServiceProxy()

@app.route('/')
def index():
    """Main landing page showing both shops"""
    return render_template('gateway_home.html')

@app.route('/health')
def health_check():
    """Gateway health check and service status"""
    service_status = {}
    for service_name in proxy.services.keys():
        service_status[service_name] = proxy.check_service_health(service_name)
    
    overall_health = all(service_status.values())
    
    return jsonify({
        'status': 'healthy' if overall_health else 'degraded',
        'services': service_status,
        'timestamp': datetime.now().isoformat()
    })

# CircleK Service Routes
@app.route('/circlek')
@app.route('/circlek/')
def circlek_home():
    """Redirect to CircleK service"""
    return redirect(f"{CIRCLEK_SERVICE_URL}/")

@app.route('/circlek/<path:path>', methods=['GET', 'POST', 'PUT', 'DELETE'])
def circlek_proxy(path):
    """Proxy requests to CircleK service"""
    method = request.method
    data = request.form if request.form else None
    json_data = request.get_json() if request.is_json else None
    params = request.args
    
    result, status_code = proxy.forward_request('circlek', f"/{path}", method, data, json_data, params)
    return result, status_code

# MyPham Service Routes
@app.route('/mypham')
@app.route('/mypham/')
def mypham_home():
    """Redirect to MyPham service"""
    return redirect(f"{MYPHAM_SERVICE_URL}/")

@app.route('/mypham/<path:path>', methods=['GET', 'POST', 'PUT', 'DELETE'])
def mypham_proxy(path):
    """Proxy requests to MyPham service"""
    method = request.method
    data = request.form if request.form else None
    json_data = request.get_json() if request.is_json else None
    params = request.args
    
    result, status_code = proxy.forward_request('mypham', f"/{path}", method, data, json_data, params)
    return result, status_code

# Coupon Gateway Routes
@app.route('/coupon/<path:path>', methods=['GET', 'POST', 'PUT', 'DELETE'])
def coupon_proxy(path):
    """Proxy requests to Coupon Gateway service"""
    method = request.method
    data = request.form if request.form else None
    json_data = request.get_json() if request.is_json else None
    params = request.args
    
    result, status_code = proxy.forward_request('coupon_gateway', f"/{path}", method, data, json_data, params)
    return result, status_code

# Unified API Endpoints
@app.route('/api/products')
def get_all_products():
    """Get products from both shops"""
    circlek_products, circlek_status = proxy.forward_request('circlek', '/api/products')
    mypham_products, mypham_status = proxy.forward_request('mypham', '/api/products')
    
    result = {
        'circlek': {
            'products': circlek_products if circlek_status == 200 else [],
            'status': 'available' if circlek_status == 200 else 'unavailable'
        },
        'mypham': {
            'products': mypham_products if mypham_status == 200 else [],
            'status': 'available' if mypham_status == 200 else 'unavailable'
        }
    }
    
    return jsonify(result)

@app.route('/api/products/<shop>')
def get_shop_products(shop):
    """Get products from a specific shop"""
    if shop not in ['circlek', 'mypham']:
        return jsonify({'error': 'Invalid shop'}), 400
    
    products, status_code = proxy.forward_request(shop, '/api/products')
    return products, status_code

@app.route('/api/coupons')
def get_all_coupons():
    """Get all coupons from coupon gateway"""
    coupons, status_code = proxy.forward_request('coupon_gateway', '/coupons')
    return coupons, status_code

@app.route('/api/coupons/<shop>')
def get_shop_coupons(shop):
    """Get coupons for a specific shop"""
    if shop not in ['circlek', 'mypham']:
        return jsonify({'error': 'Invalid shop'}), 400
    
    coupons, status_code = proxy.forward_request('coupon_gateway', f'/coupons?shop={shop}')
    return coupons, status_code

@app.route('/api/stats')
def get_system_stats():
    """Get comprehensive system statistics"""
    coupon_stats, coupon_status = proxy.forward_request('coupon_gateway', '/stats')
    
    service_health = {}
    for service_name in proxy.services.keys():
        service_health[service_name] = proxy.check_service_health(service_name)
    
    return jsonify({
        'coupon_stats': coupon_stats if coupon_status == 200 else {},
        'service_health': service_health,
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/validate_coupon', methods=['POST'])
def validate_coupon():
    """Validate a coupon through the gateway"""
    json_data = request.get_json()
    if not json_data:
        return jsonify({'error': 'JSON data required'}), 400
    
    result, status_code = proxy.forward_request('coupon_gateway', '/validate_coupon', 'POST', json_data=json_data)
    return result, status_code

@app.route('/api/redeem_coupon', methods=['POST'])
def redeem_coupon():
    """Redeem a coupon through the gateway"""
    json_data = request.get_json()
    if not json_data:
        return jsonify({'error': 'JSON data required'}), 400
    
    result, status_code = proxy.forward_request('coupon_gateway', '/redeem_coupon', 'POST', json_data=json_data)
    return result, status_code

@app.route('/api/create_coupon', methods=['POST'])
def create_coupon():
    """Create a coupon through the gateway"""
    json_data = request.get_json()
    if not json_data:
        return jsonify({'error': 'JSON data required'}), 400
    
    result, status_code = proxy.forward_request('coupon_gateway', '/create_coupon', 'POST', json_data=json_data)
    return result, status_code

# Admin Dashboard
@app.route('/admin')
def admin_dashboard():
    """Unified admin dashboard"""
    return render_template('gateway_admin.html')

@app.route('/admin/services')
def admin_services():
    """Service management page"""
    service_status = {}
    for service_name in proxy.services.keys():
        service_status[service_name] = {
            'url': proxy.services[service_name],
            'healthy': proxy.check_service_health(service_name)
        }
    
    return jsonify(service_status)

# Error Handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500

@app.errorhandler(503)
def service_unavailable(error):
    return jsonify({'error': 'Service temporarily unavailable'}), 503

@app.errorhandler(504)
def gateway_timeout(error):
    return jsonify({'error': 'Gateway timeout'}), 504

if __name__ == '__main__':
    print("Starting API Gateway on port 5000...")
    print(f"CircleK Service: {CIRCLEK_SERVICE_URL}")
    print(f"MyPham Service: {MYPHAM_SERVICE_URL}")
    print(f"Coupon Gateway: {COUPON_GATEWAY_URL}")
    app.run(debug=True, port=5000, host='0.0.0.0')
