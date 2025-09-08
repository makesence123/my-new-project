import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mypham_service import app

if __name__ == '__main__':
    print("Starting MyPham Service on port 5002...")
    app.run(debug=True, port=5002, host='0.0.0.0')
