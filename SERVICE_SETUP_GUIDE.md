# Windows Service Setup Guide

## Overview

Blacklist-Extractor-UMO-SIP-Gatekeeper offers multiple deployment options to suit different reliability and performance needs.

## 🏆 Recommended: Hybrid Setup

**Best reliability and performance - separates HTTP server from monitoring**

### Quick Hybrid Installation

1. **Right-click** on `install_hybrid_setup.bat`
2. **Select "Run as administrator"**
3. **Follow the prompts**

The script will:
- Install Windows Service for HTTP/HTTPS server
- Create Task Scheduler for log monitoring
- Configure both components automatically

### Manual Hybrid Installation

```cmd
# Run Command Prompt as Administrator

# Step 1: Install Windows Service (HTTP server)
pip install pywin32
python windows_service.py install
net start BlacklistExtractorUMO

# Step 2: Create monitoring task
python setup_task_scheduler.py --create-hybrid --interval 5
```

## Alternative: All-in-One Service

### Method 1: Automated Installation

1. **Right-click** on `install_windows_service.bat`
2. **Select "Run as administrator"**
3. **Follow the prompts**

### Method 2: Manual Installation

```cmd
# Run Command Prompt as Administrator
pip install pywin32
python windows_service.py install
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

## Deployment Comparison

| Feature | Hybrid Setup | All-in-One Service | Task Scheduler Only |
|---------|-------------|-------------------|-------------------|
| **Reliability** | ✅ Excellent | ✅ Good | ⚠️ Moderate |
| **Resource Usage** | ✅ Efficient | ⚠️ Higher | ✅ Efficient |
| **Troubleshooting** | ✅ Easy | ⚠️ Complex | ✅ Easy |
| **German Windows** | ✅ Compatible | ✅ Compatible | ❌ Issues |
| **Management** | ✅ Separate components | ⚠️ Single component | ⚠️ Multiple tasks |
| **HTTP Server** | ✅ Always running | ✅ Always running | ⚠️ Can fail |
| **Monitoring** | ✅ Periodic | ✅ Continuous | ✅ Periodic |

### Why Hybrid is Recommended:
- **Better Reliability**: If monitoring fails, HTTP server continues serving last blacklist
- **Resource Efficiency**: Monitoring runs every 5 minutes, frees memory between runs
- **Easier Debugging**: Separate logs for HTTP server and monitoring
- **Flexible Scheduling**: Easy to adjust monitoring interval
- **German Windows**: XML task configuration avoids localization issues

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