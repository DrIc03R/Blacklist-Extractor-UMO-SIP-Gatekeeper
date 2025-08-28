@echo off
REM ============================================================================
REM Hybrid Setup for Blacklist-Extractor-UMO-SIP-Gatekeeper
REM 
REM This script installs the RECOMMENDED hybrid deployment:
REM - Windows Service: Reliable 24/7 HTTPS server
REM - Task Scheduler: Efficient periodic log monitoring
REM ============================================================================

title Blacklist-Extractor-UMO-SIP-Gatekeeper - Hybrid Setup

echo.
echo ============================================================================
echo           Blacklist-Extractor-UMO-SIP-Gatekeeper
echo                    HYBRID SETUP (RECOMMENDED)
echo ============================================================================
echo.
echo This will install:
echo   [1] Windows Service  : HTTP/HTTPS server (24/7 reliable)
echo   [2] Task Scheduler   : Log monitoring (every 5 minutes)
echo.
echo Benefits:
echo   ✓ Better reliability (components separated)
echo   ✓ Resource efficiency (periodic monitoring)  
echo   ✓ Easier troubleshooting
echo   ✓ German Windows compatible
echo.

REM Check for Administrator privileges
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo ❌ ERROR: This script requires Administrator privileges.
    echo.
    echo Please right-click this file and select "Run as administrator"
    echo.
    pause
    exit /b 1
)

echo ✓ Running with Administrator privileges
echo.

REM Change to script directory
cd /d "%~dp0"
echo ✓ Working directory: %CD%
echo.

REM Check if Python is available
python --version >nul 2>&1
if %errorLevel% neq 0 (
    echo ❌ ERROR: Python is not available in PATH
    echo.
    echo Please install Python 3.7+ and ensure it's in your PATH
    echo Download from: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

echo ✓ Python is available
python --version
echo.

REM Check if required files exist
if not exist "main.py" (
    echo ❌ ERROR: main.py not found
    echo Please ensure you're running this from the correct directory
    pause
    exit /b 1
)

if not exist "windows_service.py" (
    echo ❌ ERROR: windows_service.py not found
    echo Please ensure you're running this from the correct directory
    pause
    exit /b 1
)

if not exist "setup_task_scheduler.py" (
    echo ❌ ERROR: setup_task_scheduler.py not found
    echo Please ensure you're running this from the correct directory
    pause
    exit /b 1
)

echo ✓ All required files found
echo.

echo ============================================================================
echo STEP 1: Installing Windows Service (HTTP/HTTPS Server)
echo ============================================================================
echo.

REM Install dependencies first
echo Installing Python dependencies...
pip install pywin32 >nul 2>&1
if %errorLevel% neq 0 (
    echo ⚠️  Warning: Failed to install pywin32, but continuing...
)

REM Install Windows Service
echo Installing Windows Service...
python windows_service.py install
if %errorLevel% neq 0 (
    echo ❌ ERROR: Failed to install Windows Service
    echo.
    echo Common solutions:
    echo   1. Ensure you're running as Administrator
    echo   2. Try: pip install pywin32
    echo   3. Check Windows Event Viewer for details
    echo.
    pause
    exit /b 1
)

echo ✓ Windows Service installed successfully
echo.

REM Start the service
echo Starting Windows Service...
net start BlacklistExtractorUMO
if %errorLevel% neq 0 (
    echo ⚠️  Warning: Failed to start service automatically
    echo You can start it manually with: net start BlacklistExtractorUMO
    echo.
) else (
    echo ✓ Windows Service started successfully
    echo.
)

echo ============================================================================
echo STEP 2: Creating Task Scheduler (Log Monitoring)
echo ============================================================================
echo.

REM Create hybrid task scheduler setup
echo Creating monitoring task (5-minute interval)...
python setup_task_scheduler.py --create-hybrid --interval 5
if %errorLevel% neq 0 (
    echo ❌ ERROR: Failed to create monitoring task
    echo.
    echo Common solutions:
    echo   1. Ensure you're running as Administrator
    echo   2. Check Task Scheduler for conflicts
    echo   3. Try deleting existing tasks first
    echo.
    pause
    exit /b 1
)

echo.
echo ============================================================================
echo                            INSTALLATION COMPLETE!
echo ============================================================================
echo.
echo ✅ Hybrid setup installed successfully!
echo.
echo CONFIGURATION:
echo   🔧 Windows Service    : BlacklistExtractorUMO (HTTPS server)
echo   📅 Task Scheduler     : SIP_Blacklist_Monitor (every 5 minutes)
echo.
echo MANAGEMENT COMMANDS:
echo   Service:  net start BlacklistExtractorUMO
echo            net stop BlacklistExtractorUMO
echo            sc query BlacklistExtractorUMO
echo.
echo   Task:    schtasks /run /tn "SIP_Blacklist_Monitor"
echo            schtasks /end /tn "SIP_Blacklist_Monitor"
echo            schtasks /query /tn "SIP_Blacklist_Monitor"
echo.
echo LOG FILES:
echo   📄 Service logs       : service.log
echo   📄 Task logs          : Windows Event Viewer ^> Task Scheduler
echo.
echo SOPHOS FIREWALL URL:
echo   🌐 https://your-server-ip:8443/blacklist.csv
echo.
echo ⚠️  IMPORTANT: Update config.json with your UMO log directory path
echo.

REM Quick status check
echo ============================================================================
echo                              STATUS CHECK
echo ============================================================================
echo.

echo Service Status:
sc query BlacklistExtractorUMO | findstr "STATE"
echo.

echo Task Status:
schtasks /query /tn "SIP_Blacklist_Monitor" /fo list | findstr "Status"
echo.

echo Setup complete! Press any key to exit...
pause >nul