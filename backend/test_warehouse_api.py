"""
Test script - Kiểm tra endpoint /warehouse/deduct-ingredients
"""

import subprocess
import json
import time

def test_endpoint():
    """Test POST /warehouse/deduct-ingredients"""
    print("🧪 Testing /warehouse/deduct-ingredients endpoint...")
    
    # Sử dụng curl để test (curl có sẵn trong Windows 10+)
    data = {
        "menu_item_id": 1,
        "quantity": 1.0
    }
    
    curl_cmd = [
        "curl",
        "-X", "POST",
        "http://localhost:8000/warehouse/deduct-ingredients",
        "-H", "Content-Type: application/json",
        "-d", json.dumps(data)
    ]
    
    try:
        result = subprocess.run(curl_cmd, capture_output=True, text=True, timeout=10)
        print(f"\nStatus: {result.returncode}")
        print(f"Response:\n{result.stdout}")
        
        if result.stderr:
            print(f"Error:\n{result.stderr}")
        
        # Parse response
        try:
            response = json.loads(result.stdout)
            if response.get("success"):
                print("\n✅ Endpoint works!")
            else:
                print(f"\n❌ Error: {response.get('detail', 'Unknown error')}")
        except json.JSONDecodeError:
            print("\n❌ Invalid JSON response")
            
    except subprocess.TimeoutExpired:
        print("❌ Request timeout")
    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    test_endpoint()
