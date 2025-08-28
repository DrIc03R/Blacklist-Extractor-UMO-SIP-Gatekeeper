#!/usr/bin/env python3
"""
HTTP/HTTPS Server for UMO SIP Gatekeeper Blacklist Monitor
Serves CSV blacklist to firewall systems via HTTP or HTTPS.
"""

import os
import sys
import ssl
import threading
import logging
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from datetime import datetime
from config_manager import config
from blacklist_manager import BlacklistManager


class BlacklistHTTPHandler(BaseHTTPRequestHandler):
    """HTTP request handler for serving blacklist data."""
    
    # Class variable to hold the blacklist manager
    blacklist_manager = None
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """Handle GET requests."""
        try:
            parsed_path = urlparse(self.path)
            path = parsed_path.path
            
            if path == '/blacklist.csv' or path == '/':
                self._serve_blacklist()
            elif path == '/status':
                self._serve_status()
            elif path == '/stats':
                self._serve_stats()
            else:
                self._serve_404()
                
        except Exception as e:
            logging.error(f"Error handling GET request: {e}")
            self._serve_500()
    
    def _serve_blacklist(self):
        """Serve the CSV blacklist content."""
        try:
            content = self.__class__.blacklist_manager.get_blacklist_content()
            
            self.send_response(200)
            self.send_header('Content-Type', 'text/csv')
            self.send_header('Content-Disposition', 'attachment; filename="blacklist.csv"')
            self.send_header('Cache-Control', 'no-cache, must-revalidate')
            self.send_header('Content-Length', str(len(content.encode('utf-8'))))
            self.end_headers()
            
            self.wfile.write(content.encode('utf-8'))
            
            logging.debug(f"Served blacklist to {self.client_address[0]}")
            
        except Exception as e:
            logging.error(f"Error serving blacklist: {e}")
            self._serve_500()
    
    def _serve_status(self):
        """Serve server status information."""
        try:
            stats = self.__class__.blacklist_manager.get_stats()
            
            status_info = {
                'status': 'healthy',
                'timestamp': datetime.now().isoformat(),
                'blacklist_count': stats['ip_count'],
                'last_modified': stats['last_modified'].isoformat() if stats['last_modified'] else None
            }
            
            # Simple JSON-like response (without importing json)
            response = f"""{{
    "status": "{status_info['status']}",
    "timestamp": "{status_info['timestamp']}",
    "blacklist_count": {status_info['blacklist_count']},
    "last_modified": "{status_info['last_modified']}"
}}"""
            
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Content-Length', str(len(response.encode('utf-8'))))
            self.end_headers()
            
            self.wfile.write(response.encode('utf-8'))
            
        except Exception as e:
            logging.error(f"Error serving status: {e}")
            self._serve_500()
    
    def _serve_stats(self):
        """Serve detailed statistics."""
        try:
            stats = self.__class__.blacklist_manager.get_stats()
            
            # Simple text response with stats
            response = f"""Blacklist Statistics
====================
IP Count: {stats['ip_count']}
File Size: {stats['file_size_bytes']} bytes
Last Modified: {stats['last_modified']}
File Path: {stats['file_path']}
Server Time: {datetime.now().isoformat()}
"""
            
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain')
            self.send_header('Cache-Control', 'no-cache')
            self.send_header('Content-Length', str(len(response.encode('utf-8'))))
            self.end_headers()
            
            self.wfile.write(response.encode('utf-8'))
            
        except Exception as e:
            logging.error(f"Error serving stats: {e}")
            self._serve_500()
    
    def _serve_404(self):
        """Serve 404 Not Found response."""
        response = "404 Not Found\n\nAvailable endpoints:\n- /blacklist.csv - Download blacklist\n- /status - Server status\n- /stats - Detailed statistics"
        
        self.send_response(404)
        self.send_header('Content-Type', 'text/plain')
        self.send_header('Content-Length', str(len(response.encode('utf-8'))))
        self.end_headers()
        
        self.wfile.write(response.encode('utf-8'))
    
    def _serve_500(self):
        """Serve 500 Internal Server Error response."""
        response = "500 Internal Server Error\n\nAn error occurred processing your request."
        
        self.send_response(500)
        self.send_header('Content-Type', 'text/plain')
        self.send_header('Content-Length', str(len(response.encode('utf-8'))))
        self.end_headers()
        
        self.wfile.write(response.encode('utf-8'))
    
    def log_message(self, format, *args):
        """Override to use our logging system."""
        logging.debug(f"{self.client_address[0]} - {format % args}")


class BlacklistHTTPServer:
    """HTTP/HTTPS Server for serving blacklist data."""
    
    def __init__(self, blacklist_manager=None, use_ssl=False, cert_file=None, key_file=None):
        self.host = config.get_http_host()
        self.port = config.get_http_port()
        self.blacklist_manager = blacklist_manager or BlacklistManager()
        self.server = None
        self.server_thread = None
        self.running = False
        self.use_ssl = use_ssl
        self.cert_file = cert_file or "./ssl/cert.pem"
        self.key_file = key_file or "./ssl/key.pem"
        
        protocol = "HTTPS" if use_ssl else "HTTP"
        logging.info(f"Blacklist{protocol}Server initialized on {self.host}:{self.port}")
    
    def _create_handler_class(self):
        """Create a handler class with blacklist_manager bound."""
        manager = self.blacklist_manager
        
        class BoundHandler(BlacklistHTTPHandler):
            # Set the blacklist_manager as a class variable
            blacklist_manager = manager
        
        return BoundHandler
    
    def start(self, threaded=True):
        """
        Start the HTTP/HTTPS server.
        
        Args:
            threaded: If True, run server in background thread. If False, run in main thread.
        """
        try:
            handler_class = self._create_handler_class()
            self.server = HTTPServer((self.host, self.port), handler_class)
            
            # Configure SSL if requested
            if self.use_ssl:
                if not os.path.exists(self.cert_file) or not os.path.exists(self.key_file):
                    logging.warning("SSL certificates not found, creating self-signed certificates...")
                    self._create_self_signed_cert()
                
                context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
                context.load_cert_chain(self.cert_file, self.key_file)
                self.server.socket = context.wrap_socket(self.server.socket, server_side=True)
                logging.info(f"SSL enabled with cert: {self.cert_file}")
            
            self.running = True
            
            if threaded:
                protocol = "HTTPS" if self.use_ssl else "HTTP"
                self.server_thread = threading.Thread(
                    target=self._run_server,
                    daemon=True,
                    name=f"Blacklist{protocol}Server"
                )
                self.server_thread.start()
                logging.info(f"{protocol} server started in background on {self.host}:{self.port}")
            else:
                protocol = "HTTPS" if self.use_ssl else "HTTP"
                logging.info(f"Starting {protocol} server on {self.host}:{self.port}")
                self._run_server()
                
        except Exception as e:
            protocol = "HTTPS" if self.use_ssl else "HTTP"
            logging.error(f"Failed to start {protocol} server: {e}")
            self.running = False
            raise
    
    def _run_server(self):
        """Run the HTTP/HTTPS server."""
        try:
            protocol = "https" if self.use_ssl else "http"
            logging.info(f"Server listening on {protocol}://{self.host}:{self.port}")
            self.server.serve_forever()
        except Exception as e:
            if self.running:  # Only log if we didn't intentionally stop
                protocol = "HTTPS" if self.use_ssl else "HTTP"
                logging.error(f"{protocol} server error: {e}")
            self.running = False
    
    def stop(self):
        """Stop the HTTP server."""
        if self.server and self.running:
            self.running = False
            self.server.shutdown()
            self.server.server_close()
            
            if self.server_thread and self.server_thread.is_alive():
                self.server_thread.join(timeout=5)
            
            logging.info("HTTP server stopped")
    
    def is_running(self):
        """Check if server is running."""
        return self.running and (not self.server_thread or self.server_thread.is_alive())
    
    def get_url(self):
        """Get the server URL."""
        protocol = "https" if self.use_ssl else "http"
        return f"{protocol}://{self.host}:{self.port}"
    
    def _create_self_signed_cert(self):
        """Create self-signed SSL certificate for testing."""
        try:
            # Create ssl directory if it doesn't exist
            ssl_dir = os.path.dirname(self.cert_file)
            if ssl_dir and not os.path.exists(ssl_dir):
                os.makedirs(ssl_dir, exist_ok=True)
            
            # Use openssl command to create self-signed certificate
            import subprocess
            
            cmd = [
                'openssl', 'req', '-x509', '-newkey', 'rsa:2048',
                '-keyout', self.key_file, '-out', self.cert_file,
                '-days', '365', '-nodes',
                '-subj', '/C=US/ST=State/L=City/O=Organization/CN=localhost'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode == 0:
                logging.info(f"Self-signed certificate created: {self.cert_file}")
                # Set proper permissions
                os.chmod(self.cert_file, 0o600)
                os.chmod(self.key_file, 0o600)
            else:
                logging.error(f"Failed to create certificate: {result.stderr}")
                raise Exception("Could not create SSL certificate")
                
        except FileNotFoundError:
            logging.error("OpenSSL not found. Please install OpenSSL or provide SSL certificates manually.")
            raise Exception("OpenSSL required for SSL certificate generation")
        except Exception as e:
            logging.error(f"Error creating SSL certificate: {e}")
            raise


def main():
    """Main function for running the HTTP server standalone."""
    # Setup logging
    logging.basicConfig(
        level=getattr(logging, config.get_log_level().upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(config.get_log_file()),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    try:
        # Create blacklist manager
        blacklist_manager = BlacklistManager()
        
        # Create and start HTTP server
        server = BlacklistHTTPServer(blacklist_manager)
        
        print(f"Starting HTTP server on {server.get_url()}")
        print("Available endpoints:")
        print(f"  {server.get_url()}/blacklist.csv - Download blacklist")
        print(f"  {server.get_url()}/status - Server status")
        print(f"  {server.get_url()}/stats - Detailed statistics")
        print("\nPress Ctrl+C to stop the server")
        
        # Start server (blocking)
        server.start(threaded=False)
        
    except KeyboardInterrupt:
        print("\nShutting down server...")
        if 'server' in locals():
            server.stop()
    except Exception as e:
        logging.error(f"Server error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()