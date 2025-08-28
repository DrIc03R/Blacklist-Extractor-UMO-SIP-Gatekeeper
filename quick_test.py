#!/usr/bin/env python3
"""
Quick targeted test of HTTP server fix
"""

import threading
import time
import urllib.request
from http_server import BlacklistHTTPServer
from blacklist_manager import BlacklistManager

def quick_test():
    print("🔧 Quick HTTP Server Test")
    print("=" * 40)
    
    try:
        # Create blacklist manager
        print("1. Creating blacklist manager...")
        manager = BlacklistManager()
        manager.add_ips(['192.168.1.100', '10.0.0.5'])
        print("   ✓ Blacklist manager ready")
        
        # Create server
        print("2. Creating HTTP server...")
        server = BlacklistHTTPServer(manager, port=8082)
        print(f"   ✓ Server created for {server.get_url()}")
        
        # Start server in thread
        print("3. Starting server...")
        server_thread = threading.Thread(target=server.start, daemon=True)
        server_thread.start()
        
        # Give server time to start
        time.sleep(1)
        
        # Test basic connectivity
        print("4. Testing connectivity...")
        try:
            with urllib.request.urlopen('http://localhost:8082/status', timeout=5) as response:
                data = response.read().decode('utf-8')
                print(f"   ✓ SUCCESS! Got response: {len(data)} bytes")
                if '"status"' in data:
                    print("   ✓ Response contains expected JSON")
                return True
        except Exception as e:
            print(f"   ✗ FAILED: {e}")
            return False
            
    except Exception as e:
        print(f"✗ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = quick_test()
    print(f"\nResult: {'✅ PASS' if success else '❌ FAIL'}")