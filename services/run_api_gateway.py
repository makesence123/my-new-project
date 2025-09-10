import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api_gateway import app

if __name__ == '__main__':
    print("Starting API Gateway on port 5000...")
    app.run(debug=True, port=5000, host='0.0.0.0')
