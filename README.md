# Blacklist-Extractor-UMO-SIP-Gatekeeper

This tool extracts "AutoBlackList" Events from the Enovation "UMO SIP Gatekeeper". The Tool Provides the Blacklist via HTTPS as CSV Blacklist. This Blacklist can be used as dynamic Blacklist in modern Firewalls.

## Features

- 🔍 **Real-time Log Monitoring** - Continuously monitors UMO SIP Gatekeeper logs
- 🚫 **IP Blacklist Management** - Extracts and manages blacklisted IP addresses
- 🔐 **HTTPS Server** - Serves blacklist via HTTPS for Sophos firewall
- 🖥️ **Windows Service** - Runs as a proper Windows service with automatic startup
- 📊 **Web Interface** - Status and statistics endpoints
- 🛡️ **Private IP Filtering** - Excludes internal network IPs from blacklist

## Quick Start

### Installation

1. **Clone the repository:**
   ```cmd
   git clone https://github.com/DrIc03R/Blacklist-Extractor-UMO-SIP-Gatekeeper.git
   cd Blacklist-Extractor-UMO-SIP-Gatekeeper
   ```

2. **Install Dependencies**
   ```cmd
   pip install -r requirements.txt
   ```

3. **Configure** - Edit `config.json` to set your UMO log directory:
   ```json
   {
     "log_directory": "C:/path/to/your/UMO/logs",
     ...
   }
   ```

## Deployment Options

### 🏆 **Recommended: Hybrid Approach**

**Best reliability and performance - separates HTTP server from monitoring**

#### Step 1: Install Windows Service for HTTP Server
```cmd
# Run as Administrator
install_windows_service.bat
```

#### Step 2: Create Task Scheduler for Log Monitoring
```cmd
# Run as Administrator
python setup_task_scheduler.py --create-hybrid --interval 5
```

This creates:
- **Windows Service**: Reliable 24/7 HTTPS server
- **Task Scheduler**: Efficient 5-minute log monitoring

### ⚡ **Alternative: All-in-One Service**
```cmd
# Single service handles everything (less reliable)
install_windows_service.bat --monitoring
```

### Why Hybrid Approach is Superior:
✅ **Better Reliability**: If monitoring fails, HTTP server continues
✅ **Resource Efficiency**: Monitoring runs periodically, not continuously
✅ **Easier Troubleshooting**: Separate logs for each component
✅ **Flexible Scheduling**: Easy to adjust monitoring interval
✅ **German Windows Compatible**: XML task avoids localization issues

## Configuration

### config.json
```json
{
  "log_directory": "./temp_logs",
  "blacklist_file": "./blacklist.csv",
  "http_server": {
    "port": 8080,
    "host": "0.0.0.0",
    "ssl": {
      "enabled": true,
      "port": 8443,
      "cert_file": "./ssl/cert.pem",
      "key_file": "./ssl/key.pem"
    }
  },
  "monitoring": {
    "check_interval_minutes": 5,
    "max_log_age_hours": 24
  }
}
```

## Service Management

### Windows Commands
```cmd
# Start service
net start BlacklistExtractorUMO

# Stop service
net stop BlacklistExtractorUMO

# Check status
sc query BlacklistExtractorUMO
```

### Python Commands
```cmd
# Install service
python windows_service.py install

# Remove service
python windows_service.py remove
```

## API Endpoints

- `GET /blacklist.csv` - Download blacklist in CSV format
- `GET /status` - Service status information
- `GET /stats` - Statistics and metrics

## Architecture

```
UMO SIP Gatekeeper Logs → Log Parser → Blacklist Manager → HTTPS Server → Sophos Firewall
```

### Core Components

- **log_parser.py** - Parses UMO SIP Gatekeeper log files for AutoBlackList entries
- **blacklist_manager.py** - Manages IP blacklist with private IP filtering
- **http_server.py** - HTTPS server for serving blacklist data
- **windows_service.py** - Windows service wrapper
- **main.py** - Main application coordinator

## Requirements

- Windows 10/Server 2016 or later
- Python 3.7+
- pywin32 package
- UMO SIP Gatekeeper log files

## Sophos Firewall Integration

1. Navigate to **Network Protection > Intrusion Prevention**
2. Add **External Blacklist** with URL: `https://your-server:8443/blacklist.csv`
3. Set update interval to 5-15 minutes
4. Disable SSL verification (for self-signed certificates)

## Troubleshooting

### Service won't start
- Check `service.log` for error details
- Verify `config.json` is valid
- Ensure log directory exists and is accessible

### No IPs detected
- Check log directory path in `config.json`
- Verify UMO log files exist and contain AutoBlackList entries
- Check service.log for parsing errors

### HTTPS certificate issues
- Certificates are auto-generated in `./ssl/` directory
- For production, replace with CA-signed certificates

## License

MIT License - see LICENSE file for details

## Support

For issues and questions, please check the service logs (`service.log`) and Windows Event Viewer for detailed error information.