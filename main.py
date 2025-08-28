#!/usr/bin/env python3
"""
Main Monitor for UMO SIP Gatekeeper Blacklist Monitor
Coordinates log parsing, blacklist management, and HTTP serving.
"""

import os
import sys
import time
import signal
import logging
import threading
from datetime import datetime
from logging.handlers import RotatingFileHandler
from config_manager import config
from log_parser import LogParser
from blacklist_manager import BlacklistManager
from http_server import BlacklistHTTPServer


class SIPBlacklistMonitor:
    """Main monitoring class that coordinates all components."""
    
    def __init__(self):
        self.setup_logging()
        self.log_parser = LogParser()
        self.blacklist_manager = BlacklistManager()
        self.http_server = None
        self.running = False
        self.monitor_thread = None
        
        # Statistics
        self.stats = {
            'start_time': datetime.now(),
            'total_ips_processed': 0,
            'total_ips_added': 0,
            'monitoring_cycles': 0,
            'last_check_time': None,
            'errors': 0
        }
        
        logging.info("SIPBlacklistMonitor initialized")
    
    def setup_logging(self):
        """Setup application logging with rotation."""
        try:
            # Create logs directory if it doesn't exist
            log_file = config.get_log_file()
            dir_path = os.path.dirname(log_file)
            if dir_path:  # Only create directory if there's a path
                os.makedirs(dir_path, exist_ok=True)
            
            # Configure logging
            log_level = getattr(logging, config.get_log_level().upper(), logging.INFO)
            
            # Create formatter
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            
            # Setup rotating file handler
            file_handler = RotatingFileHandler(
                log_file,
                maxBytes=config.get_log_max_size_mb() * 1024 * 1024,
                backupCount=config.get_log_backup_count(),
                encoding='utf-8'
            )
            file_handler.setFormatter(formatter)
            
            # Setup console handler
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setFormatter(formatter)
            
            # Configure root logger
            logging.basicConfig(
                level=log_level,
                handlers=[file_handler, console_handler]
            )
            
            logging.info(f"Logging configured: level={config.get_log_level()}, file={log_file}")
            
        except Exception as e:
            print(f"Failed to setup logging: {e}")
            # Fallback to basic logging
            logging.basicConfig(
                level=logging.INFO,
                format='%(asctime)s - %(levelname)s - %(message)s'
            )
    
    def start_http_server(self):
        """Start the HTTP/HTTPS server for serving blacklist."""
        try:
            # Check if SSL is enabled
            use_ssl = config.is_ssl_enabled()
            if use_ssl:
                # Use SSL port and certificates
                port = config.get_ssl_port()
                cert_file = config.get_ssl_cert_file()
                key_file = config.get_ssl_key_file()
                
                self.http_server = BlacklistHTTPServer(
                    blacklist_manager=self.blacklist_manager,
                    use_ssl=True,
                    cert_file=cert_file,
                    key_file=key_file
                )
                # Override the port for SSL
                self.http_server.port = port
            else:
                # Use regular HTTP
                self.http_server = BlacklistHTTPServer(self.blacklist_manager)
            
            self.http_server.start(threaded=True)
            
            # Wait a moment for server to start
            time.sleep(1)
            
            if self.http_server.is_running():
                protocol = "HTTPS" if use_ssl else "HTTP"
                logging.info(f"{protocol} server started successfully on {self.http_server.get_url()}")
                return True
            else:
                protocol = "HTTPS" if use_ssl else "HTTP"
                logging.error(f"{protocol} server failed to start")
                return False
                
        except Exception as e:
            protocol = "HTTPS" if config.is_ssl_enabled() else "HTTP"
            logging.error(f"Failed to start {protocol} server: {e}")
            return False
    
    def stop_http_server(self):
        """Stop the HTTP server."""
        if self.http_server:
            try:
                self.http_server.stop()
                logging.info("HTTP server stopped")
            except Exception as e:
                logging.error(f"Error stopping HTTP server: {e}")
    
    def monitor_logs_once(self):
        """Perform one monitoring cycle."""
        try:
            logging.debug("Starting monitoring cycle")
            self.stats['monitoring_cycles'] += 1
            self.stats['last_check_time'] = datetime.now()
            
            # Parse logs for new AutoBlackList entries
            extracted_entries = self.log_parser.parse_all_recent_files()
            
            if not extracted_entries:
                logging.debug("No new AutoBlackList entries found")
                return
            
            # Extract unique IP addresses
            new_ips = []
            for entry in extracted_entries:
                if 'ip' in entry and entry['ip']:
                    new_ips.append(entry['ip'])
            
            self.stats['total_ips_processed'] += len(new_ips)
            
            if new_ips:
                # Add to blacklist
                added_count = self.blacklist_manager.add_ips(new_ips)
                self.stats['total_ips_added'] += added_count
                
                if added_count > 0:
                    logging.info(f"Added {added_count} new IPs to blacklist from {len(extracted_entries)} log entries")
                    
                    # Log the new IPs for audit trail
                    for ip in set(new_ips):  # Remove duplicates for logging
                        logging.info(f"Blacklisted IP: {ip}")
                else:
                    logging.debug(f"All {len(new_ips)} IPs were already in blacklist")
            
        except Exception as e:
            logging.error(f"Error during monitoring cycle: {e}")
            self.stats['errors'] += 1
            raise
    
    def monitor_continuously(self):
        """Monitor logs continuously in a separate thread."""
        interval_minutes = config.get_check_interval()
        interval_seconds = interval_minutes * 60
        
        logging.info(f"Starting continuous monitoring (interval: {interval_minutes} minutes)")
        
        while self.running:
            try:
                self.monitor_logs_once()
                
                # Sleep for the configured interval
                for _ in range(interval_seconds):
                    if not self.running:
                        break
                    time.sleep(1)
                    
            except Exception as e:
                logging.error(f"Error in monitoring loop: {e}")
                # Sleep a bit before retrying
                time.sleep(30)
    
    def start_monitoring(self, continuous=True):
        """
        Start the monitoring process.
        
        Args:
            continuous: If True, monitor continuously. If False, run once and exit.
        """
        self.running = True
        
        if continuous:
            self.monitor_thread = threading.Thread(
                target=self.monitor_continuously,
                daemon=True,
                name="LogMonitor"
            )
            self.monitor_thread.start()
            logging.info("Continuous monitoring started")
        else:
            logging.info("Running single monitoring cycle")
            self.monitor_logs_once()
            self.running = False
    
    def stop_monitoring(self):
        """Stop the monitoring process."""
        logging.info("Stopping monitoring...")
        self.running = False
        
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=10)
            if self.monitor_thread.is_alive():
                logging.warning("Monitor thread did not stop gracefully")
    
    def get_stats(self):
        """Get monitoring statistics."""
        stats = self.stats.copy()
        stats['uptime_seconds'] = (datetime.now() - stats['start_time']).total_seconds()
        stats['blacklist_count'] = self.blacklist_manager.get_blacklist_count()
        stats['http_server_running'] = self.http_server.is_running() if self.http_server else False
        return stats
    
    def print_stats(self):
        """Print current statistics."""
        stats = self.get_stats()
        print("\n" + "="*50)
        print("SIP BLACKLIST MONITOR STATISTICS")
        print("="*50)
        print(f"Start Time:           {stats['start_time']}")
        print(f"Uptime:               {stats['uptime_seconds']:.0f} seconds")
        print(f"Monitoring Cycles:    {stats['monitoring_cycles']}")
        print(f"Last Check:           {stats['last_check_time']}")
        print(f"IPs Processed:        {stats['total_ips_processed']}")
        print(f"IPs Added:            {stats['total_ips_added']}")
        print(f"Current Blacklist:    {stats['blacklist_count']} IPs")
        print(f"HTTP Server:          {'Running' if stats['http_server_running'] else 'Stopped'}")
        print(f"Errors:               {stats['errors']}")
        
        if self.http_server:
            print(f"Blacklist URL:        {self.http_server.get_url()}/blacklist.csv")
        
        print("="*50)


def setup_signal_handlers(monitor):
    """Setup signal handlers for graceful shutdown."""
    def signal_handler(signum, frame):
        logging.info(f"Received signal {signum}, shutting down...")
        monitor.stop_monitoring()
        monitor.stop_http_server()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)


def main():
    """Main function."""
    import argparse
    
    parser = argparse.ArgumentParser(description='UMO SIP Gatekeeper Blacklist Monitor')
    parser.add_argument('--once', action='store_true',
                       help='Run once and exit (default: continuous monitoring)')
    parser.add_argument('--no-server', action='store_true',
                       help='Skip starting HTTP server')
    parser.add_argument('--no-monitoring', action='store_true',
                       help='Run only HTTP server without log monitoring')
    parser.add_argument('--stats', action='store_true',
                       help='Print statistics and exit')
    parser.add_argument('--config', default='config.json',
                       help='Configuration file path')
    
    args = parser.parse_args()
    
    try:
        # Initialize monitor
        monitor = SIPBlacklistMonitor()
        
        # Handle --stats option
        if args.stats:
            monitor.print_stats()
            return
        
        # Start HTTP server unless disabled
        if not args.no_server:
            if not monitor.start_http_server():
                logging.error("Failed to start HTTP server")
                return 1
        
        # Setup signal handlers for graceful shutdown
        setup_signal_handlers(monitor)
        
        # Start monitoring or run server-only mode
        if args.no_monitoring:
            # Server-only mode - no log monitoring
            logging.info("Running in server-only mode (no log monitoring)")
            print(f"\nSIP Blacklist HTTP Server started!")
            print(f"Server mode: HTTP/HTTPS server only")
            print(f"Blacklist file: {config.get_blacklist_file()}")
            
            if monitor.http_server:
                protocol = "HTTPS" if config.is_ssl_enabled() else "HTTP"
                print(f"{protocol} server: {monitor.http_server.get_url()}")
                print(f"  - Blacklist: {monitor.http_server.get_url()}/blacklist.csv")
                print(f"  - Status: {monitor.http_server.get_url()}/status")
                print(f"  - Stats: {monitor.http_server.get_url()}/stats")
            
            print("\nServer running continuously...")
            print("Press Ctrl+C to stop")
            
            # Keep server running indefinitely
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                pass
                
        elif args.once:
            # Run once and exit
            logging.info("Running single monitoring cycle...")
            monitor.start_monitoring(continuous=False)
            logging.info("Single cycle completed")
        else:
            # Continuous monitoring
            monitor.start_monitoring(continuous=True)
            
            # Print startup information
            print(f"\nSIP Blacklist Monitor started successfully!")
            print(f"Log monitoring interval: {config.get_check_interval()} minutes")
            print(f"Log directory: {config.get_log_directory()}")
            print(f"Blacklist file: {config.get_blacklist_file()}")
            
            if monitor.http_server:
                protocol = "HTTPS" if config.is_ssl_enabled() else "HTTP"
                print(f"{protocol} server: {monitor.http_server.get_url()}")
                print(f"  - Blacklist: {monitor.http_server.get_url()}/blacklist.csv")
                print(f"  - Status: {monitor.http_server.get_url()}/status")
                print(f"  - Stats: {monitor.http_server.get_url()}/stats")
            
            print("\nPress Ctrl+C to stop")
            
            # Keep main thread alive
            try:
                while monitor.running:
                    time.sleep(1)
            except KeyboardInterrupt:
                pass
        
        # Cleanup
        monitor.stop_monitoring()
        monitor.stop_http_server()
        
        # Print final statistics
        if not args.once:
            monitor.print_stats()
        
        logging.info("SIP Blacklist Monitor stopped")
        return 0
        
    except Exception as e:
        logging.error(f"Fatal error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())