#!/usr/bin/env python3
"""
Remove injected content from archived HTML files.
Removes suspicious div elements with id="g12g33l63s98t15" and associated scripts.
"""

import os
import re
from pathlib import Path

# Configuration
ARCHIVE_DIR = "stevensmfg_archive"
BACKUP_DIR = "stevensmfg_archive_backup"
INJECTED_DIV_ID = "g12g33l63s98t15"


def backup_file(filepath):
    """Create a backup of the file before cleaning."""
    backup_path = Path(BACKUP_DIR) / Path(filepath).relative_to(ARCHIVE_DIR)
    backup_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(filepath, 'rb') as src:
        with open(backup_path, 'wb') as dst:
            dst.write(src.read())
    
    return backup_path


def remove_injected_content(html_content):
    """Remove injected div and script elements with the suspicious ID."""
    
    # Pattern to match the injected div block (including nested div)
    # Matches: <div id="g12g33l63s98t15">\n<div>.....</div>\n</div>
    # The outer div has the ID, inner div contains the spam
    div_pattern = rf'<div id="{INJECTED_DIV_ID}">\s*<div>.*?</div>\s*</div>\s*'
    
    # Pattern to match the associated script with malformed </p> tag
    # Matches: <script>function g12g33l63s98t15(){{...}}</script></p>
    script_pattern = rf'<script>function {INJECTED_DIV_ID}\(\){{.*?}}{INJECTED_DIV_ID}\(\);</script>(?:</p>)?\s*'
    
    # Remove all occurrences (there may be multiple)
    cleaned = re.sub(div_pattern, '', html_content, flags=re.DOTALL)
    cleaned = re.sub(script_pattern, '', cleaned, flags=re.DOTALL)
    
    # Clean up any extra blank lines left behind (more than 2 consecutive newlines)
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
    
    return cleaned


def count_injections(html_content):
    """Count how many injected elements are in the content."""
    div_count = len(re.findall(rf'<div id="{INJECTED_DIV_ID}">', html_content))
    script_count = len(re.findall(rf'<script>function {INJECTED_DIV_ID}\(\)', html_content))
    return div_count, script_count


def clean_file(filepath):
    """Clean a single HTML file."""
    try:
        with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
            original_content = f.read()
        
        # Check if file contains injected content
        div_count, script_count = count_injections(original_content)
        
        if div_count == 0 and script_count == 0:
            return None  # No injection found
        
        # Backup original file
        backup_path = backup_file(filepath)
        
        # Clean the content
        cleaned_content = remove_injected_content(original_content)
        
        # Verify cleaning worked
        new_div_count, new_script_count = count_injections(cleaned_content)
        
        # Write cleaned content
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(cleaned_content)
        
        return {
            'file': filepath,
            'backup': backup_path,
            'removed_divs': div_count - new_div_count,
            'removed_scripts': script_count - new_script_count,
            'remaining_divs': new_div_count,
            'remaining_scripts': new_script_count
        }
        
    except Exception as e:
        print(f"Error processing {filepath}: {e}")
        return None


def scan_for_injections():
    """Scan all HTML files and report which ones contain injections."""
    print(f"Scanning {ARCHIVE_DIR} for injected content...")
    print(f"Looking for elements with id='{INJECTED_DIV_ID}'")
    print("-" * 60)
    
    infected_files = []
    
    for root, dirs, files in os.walk(ARCHIVE_DIR):
        for filename in files:
            if filename.endswith(('.html', '.htm', '.asp', '.aspx', '.php')):
                filepath = os.path.join(root, filename)
                
                try:
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                    
                    div_count, script_count = count_injections(content)
                    
                    if div_count > 0 or script_count > 0:
                        infected_files.append({
                            'path': filepath,
                            'divs': div_count,
                            'scripts': script_count
                        })
                        print(f"✗ {filepath}")
                        print(f"  Found: {div_count} injected div(s), {script_count} script(s)")
                
                except Exception as e:
                    print(f"Error reading {filepath}: {e}")
    
    print("-" * 60)
    print(f"Total infected files: {len(infected_files)}")
    
    return infected_files


def clean_all_files(dry_run=False):
    """Clean all infected files in the archive directory."""
    
    if dry_run:
        print("DRY RUN MODE - No files will be modified")
        print()
    
    infected_files = scan_for_injections()
    
    if not infected_files:
        print("\nNo injected content found!")
        return
    
    if dry_run:
        print("\nDry run complete. Run with dry_run=False to clean files.")
        return
    
    print("\nCleaning infected files...")
    print("-" * 60)
    
    cleaned_count = 0
    failed_count = 0
    
    for file_info in infected_files:
        result = clean_file(file_info['path'])
        
        if result:
            cleaned_count += 1
            print(f"✓ Cleaned: {result['file']}")
            print(f"  Removed: {result['removed_divs']} div(s), {result['removed_scripts']} script(s)")
            print(f"  Backup: {result['backup']}")
            
            if result['remaining_divs'] > 0 or result['remaining_scripts'] > 0:
                print(f"  WARNING: {result['remaining_divs']} div(s) and {result['remaining_scripts']} script(s) still remain!")
        else:
            failed_count += 1
    
    print("-" * 60)
    print(f"Cleaned: {cleaned_count} files")
    print(f"Failed: {failed_count} files")
    print(f"Backups saved to: {BACKUP_DIR}")


if __name__ == "__main__":
    import sys
    
    # Check command line arguments
    if len(sys.argv) > 1:
        if sys.argv[1] == "scan":
            # Just scan and report
            scan_for_injections()
        elif sys.argv[1] == "clean":
            # Clean all files
            clean_all_files(dry_run=False)
        elif sys.argv[1] == "dry-run":
            # Dry run - scan but don't modify
            clean_all_files(dry_run=True)
        else:
            print("Usage:")
            print("  python clean_injected_content.py scan      - Scan for injected content")
            print("  python clean_injected_content.py dry-run   - Scan and show what would be cleaned")
            print("  python clean_injected_content.py clean     - Clean all infected files")
    else:
        # Default: scan only
        print("Usage:")
        print("  python clean_injected_content.py scan      - Scan for injected content")
        print("  python clean_injected_content.py dry-run   - Scan and show what would be cleaned")
        print("  python clean_injected_content.py clean     - Clean all infected files")
        print()
        print("Running scan by default...")
        print()
        scan_for_injections()
