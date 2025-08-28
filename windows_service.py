#!/usr/bin/env python3
"""
Windows Service for UMO SIP Gatekeeper Blacklist Monitor
Runs as a proper Windows service instead of Task Scheduler.
"""

import os
import sys
import time
import logging
import threading
import win32serviceutil
import win32service
import win32event
import servicemanager
from pathlib import Path


class UMOLogwatcherService(win32serviceutil.ServiceFramework):
    """Windows Service for UMO Logwatcher."""
    
    _svc_name_ = "UMOLogwatcher"
    _svc_display_name_ = "UMO SIP Gatekeeper Blacklist Monitor"
    _svc_description_ = "Monitors UMO SIP Gatekeeper logs and serves blacklist via HTTPS for Sophos firewall"
    
    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
        self.is_alive = True
        self.monitor = None
        
        # Setup service logging
        self.setup_service_logging()
        
    def setup_service_logging(self):
        """Setup logging for the Windows service."""
        try:
            # Get script directory
            if hasattr(sys, 'frozen'):
                script_dir = os.path.dirname(sys.executable)
            else:
                script_dir = os.path.dirname(os.path.abspath(__file__))
            
            log_file = os.path.join(script_dir, 'service.log')
            
            # Configure logging
            logging.basicConfig(
                level=logging.INFO,
                format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                handlers=[
                    logging.FileHandler(log_file),
                    logging.StreamHandler()
                ]
            )
            
            logging.info("Service logging initialized")
            
        except Exception as e:
            # Fall back to basic logging
            logging.basicConfig(level=logging.INFO)
            logging.error(f"Failed to setup service logging: {e}")
    
    def SvcStop(self):
        """Called when the service is asked to stop."""
        logging.info("Service stop requested")
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        win32event.SetEvent(self.hWaitStop)
        self.is_alive = False
        
        # Stop the monitor
        if self.monitor:
            try:
                self.monitor.stop_monitoring()
                self.monitor.stop_http_server()
                logging.info("Monitor stopped successfully")
            except Exception as e:
                logging.error(f"Error stopping monitor: {e}")
    
    def SvcDoRun(self):
        """Called when the service is asked to start."""
        logging.info("UMO Logwatcher Service starting...")
        
        try:
            # Log to Windows Event Log
            servicemanager.LogMsg(
                servicemanager.EVENTLOG_INFORMATION_TYPE,
                servicemanager.PYS_SERVICE_STARTED,
                (self._svc_name_, '')
            )
            
            # Change to script directory
            if hasattr(sys, 'frozen'):
                script_dir = os.path.dirname(sys.executable)
            else:
                script_dir = os.path.dirname(os.path.abspath(__file__))
            
            os.chdir(script_dir)
            logging.info(f"Changed to directory: {script_dir}")
            
            # Add script directory to Python path
            if script_dir not in sys.path:
                sys.path.insert(0, script_dir)
            
            # Import and initialize the monitor
            from main import SIPBlacklistMonitor
            
            self.monitor = SIPBlacklistMonitor()
            
            # Start HTTP server
            if not self.monitor.start_http_server():
                raise Exception("Failed to start HTTP server")
            
            logging.info("HTTP server started successfully")
            
            # Start monitoring in background thread
            self.monitor.start_monitoring(continuous=True)
            logging.info("Log monitoring started")
            
            # Service main loop
            while self.is_alive:
                # Wait for stop event or timeout
                rc = win32event.WaitForSingleObject(self.hWaitStop, 5000)
                if rc == win32event.WAIT_OBJECT_0:
                    # Stop event was signaled
                    break
                
                # Check if monitor is still running
                if not self.monitor.running:
                    logging.error("Monitor stopped unexpectedly, restarting...")
                    try:
                        self.monitor.start_monitoring(continuous=True)
                        logging.info("Monitor restarted")
                    except Exception as e:
                        logging.error(f"Failed to restart monitor: {e}")
                        break
            
            logging.info("Service main loop ended")
            
        except Exception as e:
            logging.error(f"Service error: {e}", exc_info=True)
            servicemanager.LogErrorMsg(f"UMO Logwatcher Service error: {e}")
        
        finally:
            # Cleanup
            if self.monitor:
                try:
                    self.monitor.stop_monitoring()
                    self.monitor.stop_http_server()
                except Exception as e:
                    logging.error(f"Error during cleanup: {e}")
            
            logging.info("UMO Logwatcher Service stopped")
            servicemanager.LogMsg(
                servicemanager.EVENTLOG_INFORMATION_TYPE,
                servicemanager.PYS_SERVICE_STOPPED,
                (self._svc_name_, '')
            )


if __name__ == '__main__':
    try:
        # Handle command line arguments using win32serviceutil
        win32serviceutil.HandleCommandLine(UMOLogwatcherService)
    except Exception as e:
        print(f"Error: {e}")
        logging.error(f"Service main error: {e}", exc_info=True)