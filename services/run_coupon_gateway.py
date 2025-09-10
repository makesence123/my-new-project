import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from coupon_gateway_service import app

if __name__ == '__main__':
    print("Starting Coupon Gateway Service on port 5003...")
    app.run(debug=True, port=5003, host='0.0.0.0')
