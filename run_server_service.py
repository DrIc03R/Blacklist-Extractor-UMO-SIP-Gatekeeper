#!/usr/bin/env python3
"""
Windows Service Wrapper for UMO SIP Blacklist Monitor HTTP Server.
This wrapper provides better error handling and logging for Windows Task Scheduler.
"""

import os
import sys
import time
import logging
import subprocess
from pathlib import Path


def setup_logging():
    """Setup logging for the service wrapper."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    log_file = os.path.join(script_dir, 'service_wrapper.log')
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    
    return log_file


def main():
    """Main wrapper function."""
    log_file = setup_logging()
    
    try:
        # Log startup
        logging.info("=" * 50)
        logging.info("SIP Blacklist Monitor Service Wrapper Starting")
        logging.info("=" * 50)
        
        # Get script directory and change to it
        script_dir = os.path.dirname(os.path.abspath(__file__))
        original_cwd = os.getcwd()
        
        logging.info(f"Script directory: {script_dir}")
        logging.info(f"Original working directory: {original_cwd}")
        logging.info(f"Python executable: {sys.executable}")
        logging.info(f"Log file: {log_file}")
        
        # Change to script directory
        os.chdir(script_dir)
        logging.info(f"Changed to working directory: {os.getcwd()}")
        
        # Check if main.py exists
        main_script = os.path.join(script_dir, 'main.py')
        if not os.path.exists(main_script):
            logging.error(f"main.py not found at: {main_script}")
            return 1
        
        logging.info(f"Found main.py at: {main_script}")
        
        # Check if config.json exists
        config_file = os.path.join(script_dir, 'config.json')
        if not os.path.exists(config_file):
            logging.error(f"config.json not found at: {config_file}")
            return 1
        
        logging.info(f"Found config.json at: {config_file}")
        
        # Test Python import of main modules
        try:
            sys.path.insert(0, script_dir)
            import config_manager
            logging.info("Successfully imported config_manager")
        except Exception as e:
            logging.error(f"Failed to import config_manager: {e}")
            return 1
        
        # Log environment info
        logging.info(f"PATH: {os.environ.get('PATH', 'Not set')}")
        logging.info(f"PYTHONPATH: {os.environ.get('PYTHONPATH', 'Not set')}")
        logging.info(f"Current user: {os.environ.get('USERNAME', 'Unknown')}")
        
        # Prepare command - include monitoring for complete functionality
        cmd = [sys.executable, 'main.py']
        logging.info(f"Executing command: {' '.join(cmd)}")
        logging.info("Starting HTTP server WITH log monitoring (full functionality)")
        
        # Test command first
        try:
            test_result = subprocess.run(
                [sys.executable, 'main.py', '--help'],
                capture_output=True,
                text=True,
                cwd=script_dir,
                timeout=10
            )
            if test_result.returncode == 0:
                logging.info("main.py --help test successful")
            else:
                logging.error(f"main.py --help failed: {test_result.stderr}")
                return 1
        except Exception as e:
            logging.error(f"Failed to test main.py: {e}")
            return 1
        
        # Start the server process
        logging.info("Starting HTTP server process...")
        
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            cwd=script_dir
        )
        
        logging.info(f"Process started with PID: {process.pid}")
        
        # Monitor the process
        line_count = 0
        while True:
            # Check if process is still running
            if process.poll() is not None:
                # Process has terminated
                stdout, stderr = process.communicate()
                logging.error(f"Process terminated unexpectedly with exit code: {process.returncode}")
                if stdout:
                    logging.error(f"STDOUT: {stdout}")
                if stderr:
                    logging.error(f"STDERR: {stderr}")
                return process.returncode
            
            # Read output line by line
            line = process.stdout.readline()
            if line:
                line = line.strip()
                logging.info(f"SERVER: {line}")
                line_count += 1
                
                # Log that we're receiving output
                if line_count == 1:
                    logging.info("Successfully receiving output from server process")
            
            # Small delay to prevent busy waiting
            time.sleep(0.1)
            
    except KeyboardInterrupt:
        logging.info("Service wrapper interrupted by user")
        if 'process' in locals() and process.poll() is None:
            logging.info("Terminating server process...")
            process.terminate()
            process.wait()
        return 0
        
    except Exception as e:
        logging.error(f"Unexpected error in service wrapper: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())