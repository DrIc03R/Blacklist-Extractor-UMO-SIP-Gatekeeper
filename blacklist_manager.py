#!/usr/bin/env python3
"""
Blacklist Manager for UMO SIP Gatekeeper Blacklist Monitor
Manages CSV-based IP blacklist with duplicate prevention and thread-safe operations.
"""

import csv
import os
import logging
import threading
import tempfile
import shutil
from datetime import datetime
from typing import Set, List, Dict, Optional
from config_manager import config


class BlacklistManager:
    """Manages the CSV-based IP blacklist with thread-safe operations."""
    
    def __init__(self):
        self.blacklist_file = config.get_blacklist_file()
        self.lock = threading.Lock()
        self._ensure_blacklist_file_exists()
        logging.info(f"BlacklistManager initialized with file: {self.blacklist_file}")
    
    def _ensure_blacklist_file_exists(self) -> None:
        """Ensure the blacklist CSV file exists with proper header."""
        try:
            if not os.path.exists(self.blacklist_file):
                # Create directory if it doesn't exist (only if there's a directory path)
                dir_path = os.path.dirname(self.blacklist_file)
                if dir_path:  # Only create directory if there's a path
                    os.makedirs(dir_path, exist_ok=True)
                
                # Create file with header
                with open(self.blacklist_file, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(['ip_address'])  # Simple header
                
                logging.info(f"Created new blacklist file: {self.blacklist_file}")
        except Exception as e:
            logging.error(f"Failed to create blacklist file: {e}")
            raise
    
    def load_existing_ips(self) -> Set[str]:
        """
        Load existing IP addresses from the blacklist file.
        
        Returns:
            Set of IP addresses currently in the blacklist
        """
        existing_ips = set()
        
        try:
            with self.lock:
                existing_ips = self._load_existing_ips_unlocked()
            
            logging.debug(f"Loaded {len(existing_ips)} existing IPs from blacklist")
            return existing_ips
            
        except Exception as e:
            logging.error(f"Failed to load existing IPs: {e}")
            return set()
    
    def _load_existing_ips_unlocked(self) -> Set[str]:
        """
        Load existing IP addresses from the blacklist file (without locking).
        
        Returns:
            Set of IP addresses currently in the blacklist
        """
        existing_ips = set()
        
        try:
            if os.path.exists(self.blacklist_file):
                with open(self.blacklist_file, 'r', encoding='utf-8') as f:
                    reader = csv.reader(f)
                    
                    # Skip header row
                    try:
                        next(reader)
                    except StopIteration:
                        # Empty file
                        return existing_ips
                    
                    # Read IP addresses
                    for row in reader:
                        if row and len(row) > 0:
                            ip = row[0].strip()
                            if ip and self._is_valid_ip(ip):
                                existing_ips.add(ip)
            
            return existing_ips
            
        except Exception as e:
            logging.error(f"Failed to load existing IPs (unlocked): {e}")
            return set()
    
    def _is_valid_ip(self, ip: str) -> bool:
        """
        Validate IP address format.
        
        Args:
            ip: IP address string to validate
            
        Returns:
            True if valid IP format, False otherwise
        """
        try:
            parts = ip.split('.')
            if len(parts) != 4:
                return False
            
            for part in parts:
                num = int(part)
                if not 0 <= num <= 255:
                    return False
            
            return True
        except (ValueError, AttributeError):
            return False
    
    def _is_private_ip(self, ip: str) -> bool:
        """
        Check if IP address is in private/internal range (RFC 1918).
        Private IPs should not be blacklisted as they are internal network addresses.
        
        Args:
            ip: IP address string to check
            
        Returns:
            True if IP is private/internal, False if public
        """
        try:
            parts = [int(x) for x in ip.split('.')]
            
            # 10.0.0.0/8 (10.0.0.0 to 10.255.255.255)
            if parts[0] == 10:
                return True
            
            # 172.16.0.0/12 (172.16.0.0 to 172.31.255.255)
            if parts[0] == 172 and 16 <= parts[1] <= 31:
                return True
            
            # 192.168.0.0/16 (192.168.0.0 to 192.168.255.255)
            if parts[0] == 192 and parts[1] == 168:
                return True
            
            # 127.0.0.0/8 (localhost)
            if parts[0] == 127:
                return True
            
            # 169.254.0.0/16 (link-local)
            if parts[0] == 169 and parts[1] == 254:
                return True
            
            # 224.0.0.0/4 (multicast)
            if parts[0] >= 224 and parts[0] <= 239:
                return True
            
            # 0.0.0.0/8 (reserved)
            if parts[0] == 0:
                return True
            
            return False
        except (ValueError, IndexError):
            return True  # If we can't parse it, treat as private to be safe
    
    def add_ips(self, new_ips: List[str]) -> int:
        """
        Add new IP addresses to the blacklist, avoiding duplicates.
        
        Args:
            new_ips: List of IP addresses to add
            
        Returns:
            Number of new IPs actually added
        """
        if not new_ips:
            return 0
        
        try:
            with self.lock:
                # Load existing IPs
                existing_ips = self._load_existing_ips_unlocked()
                
                # Filter out duplicates, invalid IPs, and private IPs
                unique_new_ips = []
                private_ips_filtered = []
                for ip in new_ips:
                    ip = ip.strip()
                    if ip and self._is_valid_ip(ip):
                        if self._is_private_ip(ip):
                            private_ips_filtered.append(ip)
                            logging.debug(f"Filtered private IP: {ip}")
                        elif ip not in existing_ips:
                            unique_new_ips.append(ip)
                            existing_ips.add(ip)  # Add to set to catch duplicates within new_ips
                
                if private_ips_filtered:
                    logging.info(f"Filtered {len(private_ips_filtered)} private IP addresses from blacklist")
                
                if not unique_new_ips:
                    logging.debug("No new unique IPs to add")
                    return 0
                
                # Append new IPs to file atomically
                self._append_ips_atomic(unique_new_ips)
                
                logging.info(f"Added {len(unique_new_ips)} new IPs to blacklist")
                return len(unique_new_ips)
                
        except Exception as e:
            logging.error(f"Failed to add IPs to blacklist: {e}")
            return 0
    
    def _append_ips_atomic(self, ips: List[str]) -> None:
        """
        Atomically append IPs to the blacklist file.
        
        Args:
            ips: List of IP addresses to append
        """
        try:
            # Create temporary file
            dir_path = os.path.dirname(self.blacklist_file)
            temp_fd, temp_path = tempfile.mkstemp(
                suffix='.csv',
                dir=dir_path if dir_path else '.'
            )
            
            try:
                with os.fdopen(temp_fd, 'w', newline='', encoding='utf-8') as temp_f:
                    writer = csv.writer(temp_f)
                    
                    # Copy existing content
                    if os.path.exists(self.blacklist_file):
                        with open(self.blacklist_file, 'r', encoding='utf-8') as orig_f:
                            reader = csv.reader(orig_f)
                            for row in reader:
                                writer.writerow(row)
                    else:
                        # Write header if file doesn't exist
                        writer.writerow(['ip_address'])
                    
                    # Append new IPs
                    for ip in ips:
                        writer.writerow([ip])
                
                # Atomically replace original file
                shutil.move(temp_path, self.blacklist_file)
                logging.debug(f"Atomically updated blacklist file with {len(ips)} new IPs")
                
            except Exception:
                # Clean up temp file on error
                try:
                    os.unlink(temp_path)
                except OSError:
                    pass
                raise
                
        except Exception as e:
            logging.error(f"Failed to append IPs atomically: {e}")
            raise
    
    def get_blacklist_content(self) -> str:
        """
        Get the current blacklist content as a string for HTTP serving.
        
        Returns:
            CSV content as string
        """
        try:
            with self.lock:
                if os.path.exists(self.blacklist_file):
                    with open(self.blacklist_file, 'r', encoding='utf-8') as f:
                        return f.read()
                else:
                    # Return empty CSV with header
                    return "ip_address\n"
        except Exception as e:
            logging.error(f"Failed to read blacklist content: {e}")
            return "ip_address\n"
    
    def get_blacklist_count(self) -> int:
        """
        Get the number of IPs in the blacklist.
        
        Returns:
            Number of IPs in blacklist
        """
        try:
            existing_ips = self.load_existing_ips()
            return len(existing_ips)
        except Exception:
            return 0
    
    def remove_ip(self, ip_to_remove: str) -> bool:
        """
        Remove an IP address from the blacklist.
        
        Args:
            ip_to_remove: IP address to remove
            
        Returns:
            True if IP was removed, False if not found or error
        """
        if not self._is_valid_ip(ip_to_remove):
            return False
        
        try:
            with self.lock:
                existing_ips = self._load_existing_ips_unlocked()
                
                if ip_to_remove not in existing_ips:
                    logging.debug(f"IP {ip_to_remove} not found in blacklist")
                    return False
                
                # Remove IP and rewrite file
                existing_ips.remove(ip_to_remove)
                self._rewrite_blacklist(list(existing_ips))
                
                logging.info(f"Removed IP {ip_to_remove} from blacklist")
                return True
                
        except Exception as e:
            logging.error(f"Failed to remove IP {ip_to_remove}: {e}")
            return False
    
    def _rewrite_blacklist(self, ips: List[str]) -> None:
        """
        Rewrite the entire blacklist file with given IPs.
        
        Args:
            ips: List of IP addresses to write
        """
        try:
            # Create temporary file
            dir_path = os.path.dirname(self.blacklist_file)
            temp_fd, temp_path = tempfile.mkstemp(
                suffix='.csv',
                dir=dir_path if dir_path else '.'
            )
            
            try:
                with os.fdopen(temp_fd, 'w', newline='', encoding='utf-8') as temp_f:
                    writer = csv.writer(temp_f)
                    
                    # Write header
                    writer.writerow(['ip_address'])
                    
                    # Write IPs
                    for ip in sorted(ips):  # Sort for consistency
                        writer.writerow([ip])
                
                # Atomically replace original file
                shutil.move(temp_path, self.blacklist_file)
                logging.debug(f"Rewrote blacklist file with {len(ips)} IPs")
                
            except Exception:
                # Clean up temp file on error
                try:
                    os.unlink(temp_path)
                except OSError:
                    pass
                raise
                
        except Exception as e:
            logging.error(f"Failed to rewrite blacklist: {e}")
            raise
    
    def clear_blacklist(self) -> bool:
        """
        Clear all IPs from the blacklist.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            with self.lock:
                self._rewrite_blacklist([])
                logging.info("Cleared all IPs from blacklist")
                return True
        except Exception as e:
            logging.error(f"Failed to clear blacklist: {e}")
            return False
    
    def get_stats(self) -> Dict[str, any]:
        """
        Get blacklist statistics.
        
        Returns:
            Dictionary with blacklist statistics
        """
        try:
            count = self.get_blacklist_count()
            file_size = os.path.getsize(self.blacklist_file) if os.path.exists(self.blacklist_file) else 0
            last_modified = None
            
            if os.path.exists(self.blacklist_file):
                last_modified = datetime.fromtimestamp(os.path.getmtime(self.blacklist_file))
            
            return {
                'ip_count': count,
                'file_size_bytes': file_size,
                'last_modified': last_modified,
                'file_path': self.blacklist_file
            }
        except Exception as e:
            logging.error(f"Failed to get blacklist stats: {e}")
            return {
                'ip_count': 0,
                'file_size_bytes': 0,
                'last_modified': None,
                'file_path': self.blacklist_file
            }


# Example usage and testing
if __name__ == "__main__":
    # Setup logging for testing
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Test the blacklist manager
    manager = BlacklistManager()
    
    # Test adding IPs
    test_ips = ['192.168.1.1', '10.0.0.1', '172.16.0.1']
    added_count = manager.add_ips(test_ips)
    print(f"Added {added_count} new IPs")
    
    # Test stats
    stats = manager.get_stats()
    print(f"Blacklist stats: {stats}")
    
    # Test content
    content = manager.get_blacklist_content()
    print(f"Blacklist content:\n{content}")