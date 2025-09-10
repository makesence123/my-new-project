import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from circlek_service import app

if __name__ == '__main__':
    print("Starting CircleK Service on port 5001...")
    app.run(debug=True, port=5001, host='0.0.0.0')
