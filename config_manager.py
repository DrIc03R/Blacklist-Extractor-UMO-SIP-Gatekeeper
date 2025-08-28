#!/usr/bin/env python3
"""
Configuration Manager for UMO SIP Gatekeeper Blacklist Monitor
Handles loading and validation of configuration from JSON file.
"""

import json
import os
import logging
from typing import Dict, Any


class ConfigManager:
    """Manages configuration loading and validation."""
    
    def __init__(self, config_file: str = "config.json"):
        self.config_file = config_file
        self.config = {}
        self.load_config()
    
    def load_config(self) -> None:
        """Load configuration from JSON file."""
        try:
            if not os.path.exists(self.config_file):
                raise FileNotFoundError(f"Configuration file {self.config_file} not found")
            
            with open(self.config_file, 'r', encoding='utf-8') as f:
                self.config = json.load(f)
            
            self._validate_config()
            logging.info(f"Configuration loaded successfully from {self.config_file}")
            
        except Exception as e:
            logging.error(f"Failed to load configuration: {e}")
            raise
    
    def _validate_config(self) -> None:
        """Validate required configuration keys."""
        required_keys = [
            'log_directory',
            'blacklist_file', 
            'http_server',
            'monitoring',
            'logging'
        ]
        
        for key in required_keys:
            if key not in self.config:
                raise ValueError(f"Missing required configuration key: {key}")
        
        # Validate http_server section
        if 'port' not in self.config['http_server']:
            raise ValueError("Missing 'port' in http_server configuration")
        
        # Validate monitoring section
        if 'check_interval_minutes' not in self.config['monitoring']:
            raise ValueError("Missing 'check_interval_minutes' in monitoring configuration")
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Get configuration value using dot notation.
        
        Args:
            key_path: Dot-separated path to config value (e.g., 'http_server.port')
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        keys = key_path.split('.')
        value = self.config
        
        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default
    
    def get_log_directory(self) -> str:
        """Get the log directory path."""
        return self.config['log_directory']
    
    def get_blacklist_file(self) -> str:
        """Get the blacklist CSV file path."""
        return self.config['blacklist_file']
    
    def get_http_port(self) -> int:
        """Get HTTP server port."""
        return self.config['http_server']['port']
    
    def get_http_host(self) -> str:
        """Get HTTP server host."""
        return self.config['http_server'].get('host', '0.0.0.0')
    
    def get_check_interval(self) -> int:
        """Get monitoring check interval in minutes."""
        return self.config['monitoring']['check_interval_minutes']
    
    def get_max_log_age_hours(self) -> int:
        """Get maximum log age in hours."""
        return self.config['monitoring'].get('max_log_age_hours', 24)
    
    def get_log_level(self) -> str:
        """Get logging level."""
        return self.config['logging'].get('level', 'INFO')
    
    def get_log_file(self) -> str:
        """Get log file path."""
        return self.config['logging'].get('file', 'logs/application.log')
    
    def get_log_max_size_mb(self) -> int:
        """Get log file max size in MB."""
        return self.config['logging'].get('max_size_mb', 10)
    
    def get_log_backup_count(self) -> int:
        """Get number of log backup files to keep."""
        return self.config['logging'].get('backup_count', 5)
    
    def is_ssl_enabled(self) -> bool:
        """Check if SSL is enabled for HTTP server."""
        return self.config['http_server'].get('ssl', {}).get('enabled', False)
    
    def get_ssl_port(self) -> int:
        """Get HTTPS server port."""
        return self.config['http_server'].get('ssl', {}).get('port', 8443)
    
    def get_ssl_cert_file(self) -> str:
        """Get SSL certificate file path."""
        return self.config['http_server'].get('ssl', {}).get('cert_file', './ssl/cert.pem')
    
    def get_ssl_key_file(self) -> str:
        """Get SSL private key file path."""
        return self.config['http_server'].get('ssl', {}).get('key_file', './ssl/key.pem')


# Global configuration instance
config = ConfigManager()