# Windows Service Setup Guide

## Overview

Instead of using Windows Task Scheduler, Blacklist-Extractor-UMO-SIP-Gatekeeper can now run as a proper Windows Service. This provides better reliability, automatic startup, and easier management.

## Quick Installation

### Method 1: Automated Installation (Recommended)

1. **Right-click** on `install_windows_service.bat`
2. **Select "Run as administrator"**
3. **Follow the prompts**

The script will:
- Install required dependencies (`pywin32`)
- Install the Windows service
- Optionally start the service immediately

### Method 2: Manual Installation

```cmd
# Run Command Prompt as Administrator
# Install dependencies
pip install pywin32

# Install the service
python windows_service.py install

# Start the service
net start BlacklistExtractorUMO
```

## Service Management

### Using Windows Commands:
```cmd
# Start service
net start BlacklistExtractorUMO

# Stop service
net stop BlacklistExtractorUMO

# Check service status
sc query BlacklistExtractorUMO
```

### Using Python Script:
```cmd
# Start service
python windows_service.py start

# Stop service
python windows_service.py stop

# Restart service
python windows_service.py restart

# Remove service
python windows_service.py remove
```

### Using Windows Services Manager:
1. Press `Win + R`, type `services.msc`
2. Find "Blacklist Extractor UMO SIP Gatekeeper"
3. Right-click for options (Start, Stop, Properties, etc.)

## Service Features

### ✅ **Automatic Startup**
- Starts automatically when Windows boots
- No manual intervention required
- Runs before user login

### ✅ **HTTPS Support**
- Serves blacklist via HTTPS for Sophos firewall
- Self-signed certificates generated automatically
- Available at: `https://your-server:8443/blacklist.csv`

### ✅ **Continuous Monitoring**
- Monitors UMO SIP Gatekeeper logs continuously
- Automatic restart if monitoring fails
- Background processing without user interaction

### ✅ **Comprehensive Logging**
- Service logs written to `service.log`
- Windows Event Log integration
- Detailed error reporting and diagnostics

### ✅ **Robust Operation**
- Proper Windows service lifecycle management
- Graceful shutdown and cleanup
- Self-recovery from errors

## Configuration

The service uses the same `config.json` file as the standalone application:

```json
{
  "ssl": {
    "enabled": true,
    "port": 8443,
    "cert_file": "./ssl/cert.pem",
    "key_file": "./ssl/key.pem"
  },
  "monitoring": {
    "check_interval": 5,
    "log_directory": "C:/path/to/umo/logs"
  }
}
```

## Sophos Firewall Configuration

Once the service is running, configure your Sophos firewall to use:
- **URL**: `https://your-server-ip:8443/blacklist.csv`
- **Update Interval**: Every 5-15 minutes (recommended)
- **SSL Verification**: Disable (for self-signed certificates)

## Troubleshooting

### Service Won't Start
1. Check `service.log` for error details
2. Verify all required files are present
3. Ensure `config.json` is valid
4. Check Windows Event Viewer for service errors

### Dependencies Missing
```cmd
pip install pywin32
```

### Permission Issues
- Ensure Command Prompt is run as Administrator
- Check file permissions in the Blacklist-Extractor-UMO-SIP-Gatekeeper directory

### Port Conflicts
- Check if port 8443 is already in use
- Modify `config.json` to use a different port if needed

## Advantages Over Task Scheduler

| Feature | Windows Service | Task Scheduler |
|---------|----------------|----------------|
| **Reliability** | ✅ High | ⚠️ Moderate |
| **Startup** | ✅ Automatic | ⚠️ Can fail |
| **Management** | ✅ Services.msc | ❌ Task Scheduler UI |
| **Logging** | ✅ Comprehensive | ⚠️ Limited |
| **Recovery** | ✅ Automatic | ❌ Manual |
| **User Session** | ✅ Independent | ❌ Depends on login |
| **German Windows** | ✅ Compatible | ❌ Localization issues |

## Uninstallation

To remove the service:

```cmd
# Stop the service first
net stop BlacklistExtractorUMO

# Remove the service
python windows_service.py remove
```

Or use the Services Manager to stop and delete the service.

## Support

- **Service Logs**: Check `service.log` in the application directory
- **Windows Event Log**: Look for "BlacklistExtractorUMO" entries
- **Test Manually**: Run `python main.py --no-monitoring` to test outside service

The Windows Service provides a much more reliable and professional solution compared to Task Scheduler, especially for production environments and German Windows systems.