@echo off
REM Installation script for UMO SIP Gatekeeper Blacklist Monitor on Windows

echo ========================================
echo UMO SIP Gatekeeper Blacklist Monitor
echo Installation Script for Windows
echo ========================================

REM Check if running as administrator
net session >nul 2>&1
if %errorLevel% == 0 (
    echo Running as Administrator: YES
) else (
    echo ERROR: This script must be run as Administrator
    echo Right-click and select "Run as administrator"
    pause
    exit /b 1
)

REM Create logs directory
echo Creating logs directory...
if not exist "logs" mkdir logs

REM Check Python installation
echo Checking Python installation...
python --version >nul 2>&1
if %errorLevel% == 0 (
    echo Python is installed
) else (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.7+ and add to PATH
    pause
    exit /b 1
)

REM Test the configuration
echo Testing configuration...
python main.py --once --stats
if %errorLevel% == 0 (
    echo Configuration test PASSED
) else (
    echo WARNING: Configuration test failed
    echo Please check config.json paths
)

REM Setup Windows Task Scheduler
echo Setting up Windows Task Scheduler...
python setup_task_scheduler.py --create --interval 5
if %errorLevel% == 0 (
    echo Task Scheduler setup COMPLETED
) else (
    echo WARNING: Task Scheduler setup failed
    echo You may need to configure manually
)

REM Start the HTTP server task
echo Starting HTTP server...
python setup_task_scheduler.py --start
if %errorLevel% == 0 (
    echo HTTP server started
) else (
    echo WARNING: Failed to start HTTP server
)

echo.
echo ========================================
echo Installation Summary:
echo ========================================
echo 1. Configuration file: config.json
echo 2. Blacklist file: C:\UMOLogwatcher\blacklist.csv
echo 3. Application logs: C:\UMOLogwatcher\logs\application.log
echo 4. HTTP server: http://localhost:8080/blacklist.csv
echo 5. Task Scheduler: SIP_Blacklist_Monitor (every 5 minutes)
echo.
echo To verify installation:
echo - Check Task Scheduler for SIP_Blacklist_Monitor task
echo - Visit http://localhost:8080/status
echo - Check logs\application.log for errors
echo.
echo Installation completed!
pause