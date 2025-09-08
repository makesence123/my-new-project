# Database configuration for microservices architecture
import os

# CircleK Service Database
CIRCLEK_DB_CONFIG = {
    'host': os.getenv('CIRCLEK_DB_HOST', 'localhost'),
    'user': os.getenv('CIRCLEK_DB_USER', 'root'),
    'password': os.getenv('CIRCLEK_DB_PASSWORD', ''),
    'database': 'circlek_db',
    'port': int(os.getenv('CIRCLEK_DB_PORT', 3306))
}

# MyPham Service Database
MYPHAM_DB_CONFIG = {
    'host': os.getenv('MYPHAM_DB_HOST', 'localhost'),
    'user': os.getenv('MYPHAM_DB_USER', 'root'),
    'password': os.getenv('MYPHAM_DB_PASSWORD', ''),
    'database': 'mypham_db',
    'port': int(os.getenv('MYPHAM_DB_PORT', 3306))
}

# Coupon Gateway Database
COUPON_GATEWAY_DB_CONFIG = {
    'host': os.getenv('COUPON_GATEWAY_DB_HOST', 'localhost'),
    'user': os.getenv('COUPON_GATEWAY_DB_USER', 'root'),
    'password': os.getenv('COUPON_GATEWAY_DB_PASSWORD', ''),
    'database': 'coupon_gateway_db',
    'port': int(os.getenv('COUPON_GATEWAY_DB_PORT', 3306))
}

# API Gateway Configuration
API_GATEWAY_CONFIG = {
    'port': int(os.getenv('API_GATEWAY_PORT', 5000)),
    'circlek_service_url': os.getenv('CIRCLEK_SERVICE_URL', 'http://localhost:5001'),
    'mypham_service_url': os.getenv('MYPHAM_SERVICE_URL', 'http://localhost:5002'),
    'coupon_gateway_url': os.getenv('COUPON_GATEWAY_URL', 'http://localhost:5003')
}
