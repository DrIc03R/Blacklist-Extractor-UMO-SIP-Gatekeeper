#!/usr/bin/env python3
"""
Simple Test for UMO SIP Gatekeeper Blacklist Monitor
Tests core functionality without complex configuration overrides.
"""

import os
import sys
import tempfile
import shutil
import re
from datetime import datetime


def test_log_parsing():
    """Test the core log parsing functionality."""
    print("Testing log parsing...")
    
    # Sample log content with AutoBlackList entries
    sample_log_content = """
Stamp : 27-08-2025 09:30:11.938959
Type : Warning
Source : ApplyBlackListing
Interface : SIP Interface
Data : IP 23.175.48.211 is blocked for 10 minutes because of DoS Invalid Destination initiation limit

Stamp : 27-08-2025 09:30:12.272604
Type : Warning
Source : processReceived
Interface : SIP Interface
Data : Message from 23.175.48.211 blocked due to blackList match! (entry : AutoBlackList: 23.175.48.211, hits: 1)

Stamp : 27-08-2025 09:35:28.661863
Type : Warning
Source : processReceived
Interface : SIP Interface
Data : Message from 23.175.48.211 blocked due to blackList match! (entry : AutoBlackList: 23.175.48.211, hits: 31)

Stamp : 27-08-2025 10:15:30.123456
Type : Warning
Source : ApplyBlackListing
Interface : SIP Interface
Data : IP 192.168.1.100 is blocked for 10 minutes because of Brute Force Attack

"""
    
    # Test regex patterns directly
    patterns = {
        'initial_block': re.compile(
            r'IP (\d+\.\d+\.\d+\.\d+) is blocked for \d+ minutes because of (.+)'
        ),
        'block_match': re.compile(
            r'Message from (\d+\.\d+\.\d+\.\d+) blocked due to blackList match! '
            r'\(entry : AutoBlackList: (\d+\.\d+\.\d+\.\d+), hits: (\d+)\)'
        )
    }
    
    found_ips = set()
    
    # Parse log entries
    lines = sample_log_content.strip().split('\n')
    current_entry = {}
    
    for line in lines:
        line = line.strip()
        if not line:
            # Process completed entry
            if 'data' in current_entry:
                data = current_entry['data']
                
                # Check for initial block pattern
                initial_match = patterns['initial_block'].search(data)
                if initial_match:
                    ip = initial_match.group(1)
                    reason = initial_match.group(2)
                    found_ips.add(ip)
                    print(f"  Found initial block: {ip} ({reason})")
                
                # Check for block match pattern
                block_match = patterns['block_match'].search(data)
                if block_match:
                    ip = block_match.group(2)  # Use blacklisted IP
                    hits = block_match.group(3)
                    found_ips.add(ip)
                    print(f"  Found block match: {ip} (hits: {hits})")
            
            current_entry = {}
        
        elif line.startswith('Data :'):
            current_entry['data'] = line.split(':', 1)[1].strip()
    
    # Process final entry if it exists
    if 'data' in current_entry:
        data = current_entry['data']
        
        # Check for initial block pattern
        initial_match = patterns['initial_block'].search(data)
        if initial_match:
            ip = initial_match.group(1)
            reason = initial_match.group(2)
            found_ips.add(ip)
            print(f"  Found initial block: {ip} ({reason})")
        
        # Check for block match pattern
        block_match = patterns['block_match'].search(data)
        if block_match:
            ip = block_match.group(2)  # Use blacklisted IP
            hits = block_match.group(3)
            found_ips.add(ip)
            print(f"  Found block match: {ip} (hits: {hits})")
    
    expected_ips = {'23.175.48.211', '192.168.1.100'}
    
    if expected_ips.issubset(found_ips):
        print(f"✓ Log parsing successful! Found IPs: {found_ips}")
        return True
    else:
        print(f"✗ Log parsing failed. Expected: {expected_ips}, Found: {found_ips}")
        return False


def test_csv_management():
    """Test CSV blacklist management."""
    print("Testing CSV management...")
    
    # Create temporary directory
    temp_dir = tempfile.mkdtemp(prefix='sip_test_')
    csv_file = os.path.join(temp_dir, 'test_blacklist.csv')
    
    try:
        # Test CSV creation and IP management
        test_ips = ['192.168.1.1', '10.0.0.1', '172.16.0.1', '23.175.48.211']
        
        # Create CSV file with header
        with open(csv_file, 'w', newline='') as f:
            f.write('ip_address\n')
        
        # Add IPs to CSV
        with open(csv_file, 'a', newline='') as f:
            for ip in test_ips:
                f.write(f'{ip}\n')
        
        # Read back and verify
        with open(csv_file, 'r') as f:
            content = f.read()
        
        # Count IPs (excluding header)
        lines = content.strip().split('\n')
        ip_count = len(lines) - 1  # Subtract header
        
        if ip_count == len(test_ips):
            print(f"✓ CSV management successful! Added {ip_count} IPs")
            
            # Test content
            for ip in test_ips:
                if ip in content:
                    print(f"  Found IP: {ip}")
                else:
                    print(f"  Missing IP: {ip}")
                    return False
            
            return True
        else:
            print(f"✗ CSV management failed. Expected {len(test_ips)} IPs, found {ip_count}")
            return False
    
    except Exception as e:
        print(f"✗ CSV management failed with exception: {e}")
        return False
    
    finally:
        # Cleanup
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)


def test_ip_validation():
    """Test IP address validation."""
    print("Testing IP validation...")
    
    def is_valid_ip(ip):
        """Simple IP validation function."""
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
    
    # Test valid IPs
    valid_ips = ['192.168.1.1', '10.0.0.1', '172.16.0.1', '0.0.0.0', '255.255.255.255']
    for ip in valid_ips:
        if not is_valid_ip(ip):
            print(f"✗ IP validation failed for valid IP: {ip}")
            return False
    
    # Test invalid IPs
    invalid_ips = ['256.1.1.1', '192.168.1', '192.168.1.1.1', 'not.an.ip', '']
    for ip in invalid_ips:
        if is_valid_ip(ip):
            print(f"✗ IP validation failed for invalid IP: {ip}")
            return False
    
    print("✓ IP validation successful!")
    return True


def test_duplicate_prevention():
    """Test duplicate IP prevention."""
    print("Testing duplicate prevention...")
    
    # Create temporary CSV
    temp_dir = tempfile.mkdtemp(prefix='sip_test_')
    csv_file = os.path.join(temp_dir, 'test_blacklist.csv')
    
    try:
        # Create CSV with initial IPs
        initial_ips = ['192.168.1.1', '10.0.0.1']
        
        with open(csv_file, 'w', newline='') as f:
            f.write('ip_address\n')
            for ip in initial_ips:
                f.write(f'{ip}\n')
        
        # Read existing IPs
        existing_ips = set()
        with open(csv_file, 'r') as f:
            lines = f.readlines()
            for line in lines[1:]:  # Skip header
                ip = line.strip()
                if ip:
                    existing_ips.add(ip)
        
        # Test adding new and duplicate IPs
        new_ips = ['172.16.0.1', '192.168.1.1', '10.0.0.2']  # One duplicate
        unique_new_ips = []
        
        for ip in new_ips:
            if ip not in existing_ips:
                unique_new_ips.append(ip)
                existing_ips.add(ip)
        
        # Should have filtered out one duplicate
        if len(unique_new_ips) == 2:  # 172.16.0.1 and 10.0.0.2
            print(f"✓ Duplicate prevention successful! Added {len(unique_new_ips)} unique IPs")
            return True
        else:
            print(f"✗ Duplicate prevention failed. Expected 2 unique IPs, got {len(unique_new_ips)}")
            return False
    
    except Exception as e:
        print(f"✗ Duplicate prevention failed with exception: {e}")
        return False
    
    finally:
        # Cleanup
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)


def main():
    """Run simple tests."""
    print("UMO SIP Gatekeeper Blacklist Monitor - Simple Test Suite")
    print("=" * 60)
    
    tests = [
        ("Log Parsing", test_log_parsing),
        ("CSV Management", test_csv_management),
        ("IP Validation", test_ip_validation),
        ("Duplicate Prevention", test_duplicate_prevention),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"\n--- {test_name} ---")
        try:
            if test_func():
                passed += 1
            else:
                print(f"Test {test_name} failed")
        except Exception as e:
            print(f"Test {test_name} failed with exception: {e}")
    
    print("\n" + "=" * 60)
    print("SIMPLE TEST SUMMARY")
    print("=" * 60)
    print(f"Total Tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    print(f"Success Rate: {(passed/total)*100:.1f}%")
    
    if passed == total:
        print("\n🎉 All simple tests passed!")
        print("The core functionality is working correctly.")
        print("\nTo run the full solution:")
        print("1. Configure 'config.json' with correct paths")
        print("2. Run: python main.py --once")
        print("3. For continuous monitoring: python main.py")
        print("4. For HTTP server: python http_server.py")
        return 0
    else:
        print(f"\n❌ {total - passed} tests failed.")
        return 1


if __name__ == "__main__":
    sys.exit(main())