#!/usr/bin/env python3
"""
Log Parser for UMO SIP Gatekeeper Blacklist Monitor
Parses AutoBlackList entries from UMO SIP Gatekeeper log files.
"""

import re
import os
import glob
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from config_manager import config


class LogParser:
    """Parses UMO SIP Gatekeeper log files for AutoBlackList entries."""
    
    def __init__(self):
        self.log_directory = config.get_log_directory()
        self.max_log_age_hours = config.get_max_log_age_hours()
        
        # Regex patterns for AutoBlackList entries
        self.patterns = {
            'initial_block': re.compile(
                r'IP (\d+\.\d+\.\d+\.\d+) is blocked for \d+ minutes because of (.+)'
            ),
            'block_match': re.compile(
                r'Message from (\d+\.\d+\.\d+\.\d+) blocked due to blackList match! '
                r'\(entry : AutoBlackList: (\d+\.\d+\.\d+\.\d+), hits: (\d+)\)'
            )
        }
        
        # Track last processed position for each file
        self.file_positions = {}
        
        logging.info("LogParser initialized")
    
    def find_newest_log_files(self) -> List[str]:
        """
        Find the newest UMO SIP Gatekeeper log files.
        
        Returns:
            List of log file paths sorted by modification time (newest first)
        """
        try:
            # Pattern for UMO SIP Gatekeeper log files (with and without .log extension)
            pattern1 = os.path.join(self.log_directory, "UMO SIP Gatekeeper *.log")
            pattern2 = os.path.join(self.log_directory, "UMO SIP Gatekeeper 2*")
            
            log_files = glob.glob(pattern1) + glob.glob(pattern2)
            # Remove duplicates if any
            log_files = list(set(log_files))
            
            if not log_files:
                logging.warning(f"No log files found in {self.log_directory}")
                return []
            
            # Filter files by age
            cutoff_time = datetime.now() - timedelta(hours=self.max_log_age_hours)
            recent_files = []
            
            for file_path in log_files:
                try:
                    mod_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                    if mod_time >= cutoff_time:
                        recent_files.append((file_path, mod_time))
                except OSError:
                    logging.warning(f"Could not get modification time for {file_path}")
            
            # Sort by modification time (newest first)
            recent_files.sort(key=lambda x: x[1], reverse=True)
            file_paths = [f[0] for f in recent_files]
            
            logging.info(f"Found {len(file_paths)} recent log files")
            return file_paths
            
        except Exception as e:
            logging.error(f"Error finding log files: {e}")
            return []
    
    def parse_timestamp(self, line: str) -> Optional[datetime]:
        """
        Parse timestamp from log line.
        
        Args:
            line: Log line containing timestamp
            
        Returns:
            datetime object or None if parsing fails
        """
        # Expected format: "Stamp : 27-08-2025 09:29:50.807095"
        timestamp_pattern = re.compile(r'Stamp : (\d{2}-\d{2}-\d{4} \d{2}:\d{2}:\d{2}\.\d+)')
        match = timestamp_pattern.search(line)
        
        if match:
            timestamp_str = match.group(1)
            try:
                # Parse the timestamp
                dt = datetime.strptime(timestamp_str.split('.')[0], '%d-%m-%Y %H:%M:%S')
                return dt
            except ValueError:
                logging.warning(f"Could not parse timestamp: {timestamp_str}")
        
        return None
    
    def parse_log_entry(self, lines: List[str]) -> Optional[Dict]:
        """
        Parse a complete log entry from multiple lines.
        
        Args:
            lines: List of lines forming a complete log entry
            
        Returns:
            Dictionary with parsed entry data or None
        """
        if not lines:
            return None
        
        entry = {}
        
        # Parse each line in the entry
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Parse timestamp
            if line.startswith('Stamp :'):
                entry['timestamp'] = self.parse_timestamp(line)
            
            # Parse type
            elif line.startswith('Type :'):
                entry['type'] = line.split(':', 1)[1].strip()
            
            # Parse source
            elif line.startswith('Source :'):
                entry['source'] = line.split(':', 1)[1].strip()
            
            # Parse data (this contains the actual message)
            elif line.startswith('Data :'):
                entry['data'] = line.split(':', 1)[1].strip()
        
        return entry if entry else None
    
    def extract_blacklist_ips(self, entry: Dict) -> List[Dict]:
        """
        Extract blacklisted IP addresses from a log entry.
        
        Args:
            entry: Parsed log entry dictionary
            
        Returns:
            List of dictionaries with IP and metadata
        """
        if not entry or 'data' not in entry:
            return []
        
        data = entry['data']
        results = []
        
        # Check for initial block pattern
        initial_match = self.patterns['initial_block'].search(data)
        if initial_match:
            ip = initial_match.group(1)
            reason = initial_match.group(2)
            results.append({
                'ip': ip,
                'timestamp': entry.get('timestamp'),
                'type': 'initial_block',
                'reason': reason,
                'hits': 1
            })
            logging.info(f"Found initial block for IP: {ip}, reason: {reason}")
        
        # Check for block match pattern
        block_match = self.patterns['block_match'].search(data)
        if block_match:
            ip_from = block_match.group(1)
            ip_blacklisted = block_match.group(2)
            hits = int(block_match.group(3))
            
            # Use the blacklisted IP (should be same as from IP)
            results.append({
                'ip': ip_blacklisted,
                'timestamp': entry.get('timestamp'),
                'type': 'block_match',
                'reason': 'AutoBlackList match',
                'hits': hits
            })
            logging.debug(f"Found block match for IP: {ip_blacklisted}, hits: {hits}")
        
        return results
    
    def parse_file_incremental(self, file_path: str) -> List[Dict]:
        """
        Parse log file incrementally from last known position.
        
        Args:
            file_path: Path to log file
            
        Returns:
            List of extracted IP entries
        """
        try:
            # Get file size and last position
            file_size = os.path.getsize(file_path)
            last_position = self.file_positions.get(file_path, 0)
            
            if last_position >= file_size:
                # File hasn't grown since last check
                return []
            
            extracted_ips = []
            
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                # Seek to last position
                f.seek(last_position)
                
                # Read new content
                current_entry_lines = []
                
                for line in f:
                    line = line.strip()
                    
                    if not line:
                        # Empty line indicates end of entry
                        if current_entry_lines:
                            entry = self.parse_log_entry(current_entry_lines)
                            if entry:
                                ips = self.extract_blacklist_ips(entry)
                                extracted_ips.extend(ips)
                            current_entry_lines = []
                    else:
                        current_entry_lines.append(line)
                
                # Process last entry if file doesn't end with empty line
                if current_entry_lines:
                    entry = self.parse_log_entry(current_entry_lines)
                    if entry:
                        ips = self.extract_blacklist_ips(entry)
                        extracted_ips.extend(ips)
                
                # Update file position
                self.file_positions[file_path] = f.tell()
            
            if extracted_ips:
                logging.info(f"Extracted {len(extracted_ips)} IP entries from {os.path.basename(file_path)}")
            
            return extracted_ips
            
        except Exception as e:
            logging.error(f"Error parsing file {file_path}: {e}")
            return []
    
    def parse_all_recent_files(self) -> List[Dict]:
        """
        Parse all recent log files for new AutoBlackList entries.
        
        Returns:
            List of all extracted IP entries
        """
        log_files = self.find_newest_log_files()
        all_extracted_ips = []
        
        for file_path in log_files:
            try:
                ips = self.parse_file_incremental(file_path)
                all_extracted_ips.extend(ips)
            except Exception as e:
                logging.error(f"Failed to parse {file_path}: {e}")
        
        logging.info(f"Total extracted IP entries: {len(all_extracted_ips)}")
        return all_extracted_ips
    
    def reset_file_positions(self) -> None:
        """Reset all file positions (useful for testing or reprocessing)."""
        self.file_positions.clear()
        logging.info("File positions reset")


# Example usage and testing
if __name__ == "__main__":
    # Setup logging for testing
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    parser = LogParser()
    extracted_ips = parser.parse_all_recent_files()
    
    print(f"Found {len(extracted_ips)} blacklisted IP entries:")
    for ip_data in extracted_ips:
        print(f"  IP: {ip_data['ip']}, Type: {ip_data['type']}, Hits: {ip_data['hits']}")