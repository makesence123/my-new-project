#!/usr/bin/env python3
"""
Script to start all microservices for the coupon system
"""
import subprocess
import sys
import time
import os

def start_service(service_name, script_path, port):
    """Start a service in a separate process"""
    print(f"Starting {service_name} on port {port}...")
    try:
        process = subprocess.Popen([
            sys.executable, script_path
        ], cwd=os.path.dirname(os.path.abspath(__file__)))
        return process
    except Exception as e:
        print(f"Error starting {service_name}: {e}")
        return None

def main():
    print("🚀 Starting Coupon System Microservices...")
    print("=" * 50)
    
    services = [
        ("Coupon Gateway", "services/run_coupon_gateway.py", 5003),
        ("CircleK Service", "services/run_circlek.py", 5001),
        ("MyPham Service", "services/run_mypham.py", 5002),
        ("API Gateway", "services/run_api_gateway.py", 5000),
    ]
    
    processes = []
    
    for service_name, script_path, port in services:
        process = start_service(service_name, script_path, port)
        if process:
            processes.append((service_name, process))
            time.sleep(2)  # Wait between service starts
    
    print("\n" + "=" * 50)
    print("✅ All services started!")
    print("\n📋 Service URLs:")
    print("   • API Gateway (Main): http://localhost:5000")
    print("   • CircleK Shop: http://localhost:5000/circlek")
    print("   • MyPham Shop: http://localhost:5000/mypham")
    print("   • Admin Dashboard: http://localhost:5000/admin")
    print("   • Coupon Gateway API: http://localhost:5003")
    print("\n🔧 Direct Service URLs (for development):")
    print("   • CircleK Service: http://localhost:5001")
    print("   • MyPham Service: http://localhost:5002")
    print("\n💡 Press Ctrl+C to stop all services")
    
    try:
        # Keep the script running
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\n🛑 Stopping all services...")
        for service_name, process in processes:
            print(f"Stopping {service_name}...")
            process.terminate()
        
        # Wait for processes to terminate
        time.sleep(2)
        
        # Force kill if still running
        for service_name, process in processes:
            if process.poll() is None:
                print(f"Force killing {service_name}...")
                process.kill()
        
        print("✅ All services stopped!")

if __name__ == "__main__":
    main()
