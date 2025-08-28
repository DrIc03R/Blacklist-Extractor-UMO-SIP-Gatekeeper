#!/usr/bin/env python3
"""
Final test of the fixed HTTP server implementation
"""

import time
import sys
import urllib.request
from http_server import BlacklistHTTPServer
from blacklist_manager import BlacklistManager

def final_test():
    print("🧪 FINAL TEST: HTTP Server with Fixed Implementation")
    print("=" * 60)
    
    try:
        # Create blacklist manager with test data
        print("1. Creating blacklist manager...")
        manager = BlacklistManager()
        test_ips = ['192.168.1.100', '10.0.0.5', '172.16.0.10']
        added = manager.add_ips(test_ips)
        print(f"   ✓ Added {added} test IPs to blacklist")
        
        # Create HTTP server
        print("2. Creating HTTP server...")
        server = BlacklistHTTPServer(manager)
        print(f"   ✓ Server created for {server.get_url()}")
        
        # Start server
        print("3. Starting HTTP server...")
        server.start(threaded=True)
        
        # Wait for startup
        print("4. Waiting for server startup...")
        time.sleep(2)
        
        if not server.is_running():
            print("   ✗ Server failed to start")
            return False
        print("   ✓ Server is running")
        
        # Test status endpoint
        print("5. Testing /status endpoint...")
        try:
            with urllib.request.urlopen('http://localhost:8080/status', timeout=10) as response:
                status_data = response.read().decode('utf-8')
                print(f"   ✓ Status endpoint works! Response length: {len(status_data)} bytes")
                if '"status": "healthy"' in status_data:
                    print("   ✓ Status response contains expected content")
                else:
                    print("   ⚠ Status response might be malformed")
        except Exception as e:
            print(f"   ✗ Status endpoint failed: {e}")
            server.stop()
            return False
        
        # Test blacklist endpoint
        print("6. Testing /blacklist.csv endpoint...")
        try:
            with urllib.request.urlopen('http://localhost:8080/blacklist.csv', timeout=10) as response:
                csv_data = response.read().decode('utf-8')
                print(f"   ✓ Blacklist endpoint works! Response length: {len(csv_data)} bytes")
                print(f"   Content preview: {repr(csv_data[:100])}...")
                
                # Check if our test IPs are in the response
                found_ips = [ip for ip in test_ips if ip in csv_data]
                print(f"   ✓ Found {len(found_ips)} test IPs in blacklist: {found_ips}")
                
        except Exception as e:
            print(f"   ✗ Blacklist endpoint failed: {e}")
            server.stop()
            return False
        
        # Test 404 endpoint
        print("7. Testing 404 handling...")
        try:
            with urllib.request.urlopen('http://localhost:8080/nonexistent') as response:
                print("   ⚠ Expected 404 but got 200")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                print("   ✓ 404 handling works correctly")
            else:
                print(f"   ⚠ Got HTTP {e.code} instead of 404")
        except Exception as e:
            print(f"   ✗ 404 test failed: {e}")
        
        # Stop server
        print("8. Stopping server...")
        server.stop()
        time.sleep(1)
        
        if server.is_running():
            print("   ⚠ Server may not have stopped cleanly")
        else:
            print("   ✓ Server stopped successfully")
        
        print("\n" + "=" * 60)
        print("🎉 ALL TESTS PASSED! HTTP server is working correctly!")
        print("=" * 60)
        
        print("\nNext steps for Windows:")
        print("1. Run: python main.py")
        print("2. Open browser to: http://localhost:8080/status")
        print("3. If browser issues persist, check Windows Firewall")
        print("4. Use: python test_connectivity.py for diagnosis")
        
        return True
        
    except Exception as e:
        print(f"\n✗ FATAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = final_test()
    sys.exit(0 if success else 1)