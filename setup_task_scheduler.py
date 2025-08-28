#!/usr/bin/env python3
"""
Windows Task Scheduler Setup for UMO SIP Gatekeeper Blacklist Monitor
Creates scheduled tasks for automated monitoring and HTTP server.
"""

import os
import sys
import subprocess
import logging
from pathlib import Path


class TaskSchedulerSetup:
    """Handles Windows Task Scheduler configuration."""
    
    def __init__(self, script_dir=None):
        self.script_dir = script_dir or os.path.dirname(os.path.abspath(__file__))
        self.python_exe = sys.executable
        self.main_script = os.path.join(self.script_dir, 'main.py')
        self.service_wrapper = os.path.join(self.script_dir, 'run_server_service.py')
        
        logging.info(f"TaskSchedulerSetup initialized with script_dir: {self.script_dir}")
    
    def create_monitoring_task(self, task_name="SIP_Blacklist_Monitor", interval_minutes=5):
        """
        Create a scheduled task for log monitoring.
        
        Args:
            task_name: Name of the scheduled task
            interval_minutes: How often to run the monitoring (in minutes)
        """
        try:
            # Create the schtasks command for monitoring - remove /sd for compatibility with minute schedule
            schtasks_cmd = [
                'schtasks', '/create',
                '/tn', task_name,
                '/tr', f'cd /d "{self.script_dir}" && "{self.python_exe}" "{self.main_script}" --once --no-server',
                '/sc', 'minute',
                '/mo', str(interval_minutes),
                '/ru', 'SYSTEM',
                '/rl', 'HIGHEST',
                '/f'  # Force overwrite if exists
            ]
            
            logging.info(f"Creating monitoring task: {task_name}")
            logging.debug(f"Command: {' '.join(schtasks_cmd)}")
            
            result = subprocess.run(schtasks_cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', check=True)
            
            if result.returncode == 0:
                logging.info(f"Successfully created monitoring task: {task_name}")
                return True
            else:
                logging.error(f"Failed to create monitoring task: {result.stderr}")
                return False
                
        except subprocess.CalledProcessError as e:
            logging.error(f"Error creating monitoring task: {e.stderr}")
            return False
        except Exception as e:
            logging.error(f"Unexpected error creating monitoring task: {e}")
            return False
    
    def create_http_server_task(self, task_name="SIP_Blacklist_HTTP_Server"):
        """
        Create a scheduled task for the HTTP server (runs at startup).
        
        Args:
            task_name: Name of the scheduled task
        """
        try:
            # Use service wrapper for better Windows Task Scheduler compatibility
            service_wrapper = os.path.join(self.script_dir, 'run_server_service.py')
            
            # Create the schtasks command for HTTP server - remove /sd for onstart compatibility
            schtasks_cmd = [
                'schtasks', '/create',
                '/tn', task_name,
                '/tr', f'cd /d "{self.script_dir}" && "{self.python_exe}" "{service_wrapper}"',
                '/sc', 'onstart',
                '/ru', 'SYSTEM',
                '/rl', 'HIGHEST',
                '/f'  # Force overwrite if exists
            ]
            
            logging.info(f"Creating HTTP server task: {task_name}")
            logging.debug(f"Command: {' '.join(schtasks_cmd)}")
            
            result = subprocess.run(schtasks_cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', check=True)
            
            if result.returncode == 0:
                logging.info(f"Successfully created HTTP server task: {task_name}")
                return True
            else:
                logging.error(f"Failed to create HTTP server task: {result.stderr}")
                return False
                
        except subprocess.CalledProcessError as e:
            logging.error(f"Error creating HTTP server task: {e.stderr}")
            return False
        except Exception as e:
            logging.error(f"Unexpected error creating HTTP server task: {e}")
            return False
    
    def delete_task(self, task_name):
        """
        Delete a scheduled task.
        
        Args:
            task_name: Name of the task to delete
        """
        try:
            schtasks_cmd = ['schtasks', '/delete', '/tn', task_name, '/f']
            
            logging.info(f"Deleting task: {task_name}")
            
            result = subprocess.run(schtasks_cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
            
            if result.returncode == 0:
                logging.info(f"Successfully deleted task: {task_name}")
                return True
            else:
                logging.warning(f"Task {task_name} may not exist or failed to delete: {result.stderr}")
                return False
                
        except Exception as e:
            logging.error(f"Error deleting task {task_name}: {e}")
            return False
    
    def start_task(self, task_name):
        """
        Start a scheduled task immediately.
        
        Args:
            task_name: Name of the task to start
        """
        try:
            schtasks_cmd = ['schtasks', '/run', '/tn', task_name]
            
            logging.info(f"Starting task: {task_name}")
            
            result = subprocess.run(schtasks_cmd, capture_output=True, text=True, encoding='utf-8', errors='replace', check=True)
            
            if result.returncode == 0:
                logging.info(f"Successfully started task: {task_name}")
                return True
            else:
                logging.error(f"Failed to start task: {result.stderr}")
                return False
                
        except subprocess.CalledProcessError as e:
            logging.error(f"Error starting task: {e.stderr}")
            return False
        except Exception as e:
            logging.error(f"Unexpected error starting task: {e}")
            return False
    
    def query_task(self, task_name):
        """
        Query information about a scheduled task.
        
        Args:
            task_name: Name of the task to query
            
        Returns:
            Task information as string or None if not found
        """
        try:
            schtasks_cmd = ['schtasks', '/query', '/tn', task_name, '/fo', 'list', '/v']
            
            result = subprocess.run(schtasks_cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
            
            if result.returncode == 0:
                return result.stdout
            else:
                return None
                
        except Exception as e:
            logging.error(f"Error querying task {task_name}: {e}")
            return None
    
    def list_all_tasks(self):
        """List all scheduled tasks related to SIP monitoring."""
        try:
            schtasks_cmd = ['schtasks', '/query', '/fo', 'table']
            
            result = subprocess.run(schtasks_cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
            
            if result.returncode == 0:
                # Filter for our tasks
                lines = result.stdout.split('\n')
                sip_tasks = [line for line in lines if 'SIP_' in line or 'Blacklist' in line]
                return '\n'.join(sip_tasks) if sip_tasks else "No SIP blacklist tasks found"
            else:
                return f"Error listing tasks: {result.stderr}"
                
        except Exception as e:
            logging.error(f"Error listing tasks: {e}")
            return f"Error: {e}"


def validate_requirements():
    """Validate that required files exist."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    required_files = [
        'main.py',
        'run_server_service.py',
        'config.json',
        'config_manager.py',
        'log_parser.py',
        'blacklist_manager.py'
    ]
    
    missing_files = []
    for filename in required_files:
        filepath = os.path.join(script_dir, filename)
        if not os.path.exists(filepath):
            missing_files.append(filename)
    
    if missing_files:
        print(f"ERROR: Missing required files: {', '.join(missing_files)}")
        return False
    
    return True


def check_admin_privileges():
    """Check if running with administrator privileges."""
    try:
        import ctypes
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False


def main():
    """Main function for task scheduler setup."""
    import argparse
    
    parser = argparse.ArgumentParser(description='Setup Windows Task Scheduler for SIP Blacklist Monitor')
    parser.add_argument('--create', action='store_true', help='Create scheduled tasks (monitoring + HTTP server)')
    parser.add_argument('--create-hybrid', action='store_true', help='Create monitoring task only (for use with Windows Service)')
    parser.add_argument('--delete', action='store_true', help='Delete scheduled tasks')
    parser.add_argument('--start', action='store_true', help='Start scheduled tasks')
    parser.add_argument('--query', action='store_true', help='Query task status')
    parser.add_argument('--list', action='store_true', help='List all SIP-related tasks')
    parser.add_argument('--interval', type=int, default=5, help='Monitoring interval in minutes (default: 5)')
    
    args = parser.parse_args()
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Check admin privileges
    if not check_admin_privileges():
        print("ERROR: This script requires administrator privileges.")
        print("Please run as administrator (Right-click -> Run as administrator)")
        return 1
    
    # Validate requirements
    if not validate_requirements():
        return 1
    
    # Initialize task scheduler setup
    scheduler = TaskSchedulerSetup()
    
    monitoring_task = "SIP_Blacklist_Monitor"
    http_server_task = "SIP_Blacklist_HTTP_Server"
    
    try:
        if args.create:
            print("Creating scheduled tasks (monitoring + HTTP server)...")
            
            # Create monitoring task
            monitoring_success = scheduler.create_monitoring_task(monitoring_task, args.interval)
            if monitoring_success:
                print(f"✓ Created monitoring task: {monitoring_task}")
            else:
                print(f"✗ Failed to create monitoring task: {monitoring_task}")
            
            # Create HTTP server task
            server_success = scheduler.create_http_server_task(http_server_task)
            if server_success:
                print(f"✓ Created HTTP server task: {http_server_task}")
            else:
                print(f"✗ Failed to create HTTP server task: {http_server_task}")
            
            # Only show success if both tasks were created
            if monitoring_success and server_success:
                print(f"\n✅ All tasks created successfully!")
                print(f"Monitoring interval: {args.interval} minutes")
                print(f"HTTP/HTTPS server will start automatically at system boot.")
                print(f"Server task runs: python run_server_service.py (wraps main.py --no-monitoring)")
                print(f"Monitor task runs: python main.py --once --no-server (every {args.interval} minutes)")
                print(f"\nService wrapper provides detailed logging in: service_wrapper.log")
                print(f"If the task fails, check this log file for diagnostics.")
            else:
                print(f"\n❌ Some tasks failed to create!")
                print(f"This is usually due to:")
                print(f"  1. Not running as Administrator")
                print(f"  2. Unicode encoding issues with non-English Windows")
                print(f"  3. Task name conflicts (try deleting existing tasks first)")
                print(f"\nTry running: python setup_task_scheduler.py --delete")
                print(f"Then retry with: python setup_task_scheduler.py --create --interval {args.interval}")
                return 1
                
        elif args.create_hybrid:
            print("🏆 Creating HYBRID setup - monitoring task only (use with Windows Service)...")
            
            # Create only monitoring task for hybrid setup
            monitoring_success = scheduler.create_monitoring_task(monitoring_task, args.interval)
            if monitoring_success:
                print(f"✓ Created monitoring task: {monitoring_task}")
                print(f"\n✅ HYBRID setup complete!")
                print(f"📋 Configuration:")
                print(f"   • Windows Service: Handles HTTP/HTTPS server")
                print(f"   • Task Scheduler: Handles log monitoring every {args.interval} minutes")
                print(f"\n🚀 Next steps:")
                print(f"   1. Ensure Windows Service is installed and running:")
                print(f"      install_windows_service.bat")
                print(f"      net start BlacklistExtractorUMO")
                print(f"   2. Monitoring task will run: python main.py --once --no-server")
                print(f"   3. Check logs: service.log (service) and Windows Event Viewer (task)")
                print(f"\n🎯 This hybrid approach provides:")
                print(f"   ✅ Better reliability (components separated)")
                print(f"   ✅ Resource efficiency (periodic monitoring)")
                print(f"   ✅ Easier troubleshooting")
            else:
                print(f"✗ Failed to create monitoring task: {monitoring_task}")
                print(f"\n❌ Hybrid setup failed!")
                print(f"Try running: python setup_task_scheduler.py --delete")
                print(f"Then retry with: python setup_task_scheduler.py --create-hybrid --interval {args.interval}")
                return 1
            
        elif args.delete:
            print("Deleting scheduled tasks...")
            
            scheduler.delete_task(monitoring_task)
            scheduler.delete_task(http_server_task)
            
            print("Tasks deleted.")
            
        elif args.start:
            print("Starting scheduled tasks...")
            
            if scheduler.start_task(http_server_task):
                print(f"✓ Started HTTP server task")
            else:
                print(f"✗ Failed to start HTTP server task")
            
            if scheduler.start_task(monitoring_task):
                print(f"✓ Started monitoring task")
            else:
                print(f"✗ Failed to start monitoring task")
            
        elif args.query:
            print("Querying task status...")
            
            print(f"\n--- {monitoring_task} ---")
            monitor_info = scheduler.query_task(monitoring_task)
            print(monitor_info if monitor_info else "Task not found")
            
            print(f"\n--- {http_server_task} ---")
            server_info = scheduler.query_task(http_server_task)
            print(server_info if server_info else "Task not found")
            
        elif args.list:
            print("SIP Blacklist Monitor Tasks:")
            print("=" * 50)
            print(scheduler.list_all_tasks())
            
        else:
            parser.print_help()
            print("\nExample usage:")
            print("  🏆 HYBRID (recommended): python setup_task_scheduler.py --create-hybrid --interval 5")
            print("  📦 FULL SETUP:          python setup_task_scheduler.py --create --interval 5")
            print("  🔧 MANAGEMENT:          python setup_task_scheduler.py --start")
            print("                          python setup_task_scheduler.py --query")
            print("                          python setup_task_scheduler.py --delete")
            print("\nHybrid setup requires Windows Service to be installed separately:")
            print("  install_windows_service.bat")
        
        return 0
        
    except Exception as e:
        logging.error(f"Error: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())