@echo off
echo UMO Logwatcher Windows Service Installation
echo ==========================================

:: Check for administrator privileges
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: This script requires administrator privileges.
    echo Please run as administrator (Right-click -^> Run as administrator^)
    pause
    exit /b 1
)

echo.
echo [OK] Administrator privileges confirmed

:: Check Python installation
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found. Please install Python first.
    pause
    exit /b 1
)

echo [OK] Python found

:: Install required Windows service packages
echo.
echo Installing Windows service dependencies...
pip install pywin32

if %errorlevel% neq 0 (
    echo [ERROR] Failed to install pywin32
    pause
    exit /b 1
)

echo [OK] Windows service dependencies installed

:: Install the service
echo.
echo Installing UMO Logwatcher Windows Service...
python windows_service.py install

if %errorlevel% neq 0 (
    echo [ERROR] Failed to install service
    echo Check the error message above for details
    pause
    exit /b 1
)

echo.
echo [SUCCESS] Service installed successfully!
echo.
echo Service Management Commands:
echo ============================
echo Start service:    net start UMOLogwatcher
echo Stop service:     net stop UMOLogwatcher  
echo Restart service:  python windows_service.py restart
echo Remove service:   python windows_service.py remove
echo.
echo The service will automatically:
echo - Start when Windows boots
echo - Monitor UMO logs continuously
echo - Serve blacklist via HTTPS for Sophos firewall
echo.
echo Service logs are written to: service.log
echo.

:: Ask if user wants to start the service now
set /p start_now="Start the service now? (y/n): "
if /i "%start_now%"=="y" (
    echo.
    echo Starting UMO Logwatcher service...
    net start UMOLogwatcher
    if %errorlevel% equ 0 (
        echo [SUCCESS] Service started successfully!
        echo.
        echo Your Sophos firewall can now access:
        echo https://this-server:8443/blacklist.csv
        echo.
        echo Service Status Commands:
        echo - Check status: sc query UMOLogwatcher
        echo - Stop service: net stop UMOLogwatcher
        echo - View logs: type service.log
    ) else (
        echo [ERROR] Failed to start service
        echo.
        echo Troubleshooting:
        echo 1. Check service.log for error details
        echo 2. Verify all required files are present
        echo 3. Check Windows Event Viewer for service errors
        echo 4. Try: sc query UMOLogwatcher
    )
)

echo.
echo Installation completed. Press any key to exit...
pause >nul