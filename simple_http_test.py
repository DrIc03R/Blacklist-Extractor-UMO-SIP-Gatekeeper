#!/usr/bin/env python3
"""
Simple HTTP server test
"""

import time
import sys
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.request

class SimpleHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/plain')
        self.end_headers()
        self.wfile.write(b'Hello World')
    
    def log_message(self, format, *args):
        # Suppress default logging
        pass

def test_simple_server():
    print("Testing simple HTTP server...")
    
    # Start server
    server = HTTPServer(('localhost', 8081), SimpleHandler)
    
    print("Starting server on port 8081...")
    
    import threading
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    
    time.sleep(1)
    
    try:
        with urllib.request.urlopen('http://localhost:8081/', timeout=3) as response:
            data = response.read().decode()
            print(f"✓ Simple server works: {data}")
            server.shutdown()
            return True
    except Exception as e:
        print(f"✗ Simple server failed: {e}")
        server.shutdown()
        return False

if __name__ == "__main__":
    success = test_simple_server()
    sys.exit(0 if success else 1)