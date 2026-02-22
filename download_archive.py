#!/usr/bin/env python3
"""
Download archived website from Internet Archive Wayback Machine.
Downloads a snapshot from July 2024 and follows all internal links.
"""

import os
import re
import time
import requests
import json
from urllib.parse import urljoin, urlparse, urlunparse
from pathlib import Path
from collections import deque

# Configuration
BASE_URL = "https://www.stevensmfg.com"
WAYBACK_BASE = "https://web.archive.org"
TARGET_DATE = "20240809091056"  # Specific snapshot: August 9, 2024 09:10:56
OUTPUT_DIR = "stevensmfg_archive"
DELAY = 65  # Delay between requests in seconds (>60s for rate limiting)
MAX_RETRIES = 3
RETRY_DELAY = 120  # Wait 2 minutes before retrying
PROGRESS_FILE = "download_progress.json"

visited = set()
to_visit = deque()


def load_progress():
    """Load previously downloaded URLs from progress file."""
    if os.path.exists(PROGRESS_FILE):
        try:
            with open(PROGRESS_FILE, 'r') as f:
                data = json.load(f)
                downloaded = set(data.get('downloaded', []))
                queued = data.get('queued', [])
                print(f"Resuming: {len(downloaded)} files already downloaded, {len(queued)} in queue")
                return downloaded, queued
        except Exception as e:
            print(f"Warning: Could not load progress file: {e}")
    return set(), []


def save_progress():
    """Save current progress to disk."""
    try:
        data = {
            'downloaded': list(visited),
            'queued': list(to_visit),
            'last_updated': time.strftime('%Y-%m-%d %H:%M:%S')
        }
        with open(PROGRESS_FILE, 'w') as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"Warning: Could not save progress: {e}")


def get_wayback_url(url, timestamp=TARGET_DATE):
    """Construct Wayback Machine URL for a given URL and timestamp."""
    return f"{WAYBACK_BASE}/web/{timestamp}/{url}"


def get_original_url_from_wayback(wayback_url):
    """Extract original URL from Wayback Machine URL."""
    match = re.search(r'/web/\d+/(.*)', wayback_url)
    return match.group(1) if match else None


def normalize_url(url, base_url):
    """Normalize URL to absolute form."""
    # Remove fragment
    parsed = urlparse(url)
    url = urlunparse(parsed._replace(fragment=''))
    
    # Make absolute
    if not url.startswith('http'):
        url = urljoin(base_url, url)
    
    return url


def is_asset(url):
    """Check if URL is a static asset (CSS, JS, image)."""
    parsed = urlparse(url)
    path = parsed.path.lower()
    asset_extensions = ('.css', '.js', '.jpg', '.jpeg', '.png', '.gif', '.svg', '.ico', '.webp', '.bmp')
    return any(path.endswith(ext) for ext in asset_extensions)


def is_internal_link(url, base_domain):
    """Check if URL belongs to the target domain."""
    parsed = urlparse(url)
    return parsed.netloc == '' or base_domain in parsed.netloc


def save_file(content, filepath):
    """Save content to file, creating directories as needed."""
    filepath = Path(filepath)
    filepath.parent.mkdir(parents=True, exist_ok=True)
    
    with open(filepath, 'wb') as f:
        f.write(content)
    print(f"  → Saved to: {filepath}")


def get_local_path(url, base_url, output_dir):
    """Convert URL to local file path."""
    parsed = urlparse(url)
    path = parsed.path
    
    if not path or path == '/':
        path = '/index.html'
    elif not os.path.splitext(path)[1]:
        path = path.rstrip('/') + '/index.html'
    
    # Remove leading slash
    path = path.lstrip('/')
    
    return os.path.join(output_dir, path)


def extract_links(html_content, base_url):
    """Extract all links from HTML content."""
    links = set()
    
    # Find href links
    href_pattern = r'href=["\']([^"\']+)["\']'
    links.update(re.findall(href_pattern, html_content))
    
    # Find src links (images, scripts, etc.)
    src_pattern = r'src=["\']([^"\']+)["\']'
    links.update(re.findall(src_pattern, html_content))
    
    # Find CSS links
    link_pattern = r'<link[^>]+href=["\']([^"\']+)["\']'
    links.update(re.findall(link_pattern, html_content))
    
    # Find script sources
    script_pattern = r'<script[^>]+src=["\']([^"\']+)["\']'
    links.update(re.findall(script_pattern, html_content))
    
    # Clean up Wayback Machine URLs
    cleaned_links = set()
    for link in links:
        # Skip archive.org infrastructure URLs
        if 'web-static.archive.org' in link or 'archive.org/_static' in link:
            continue
            
        # Extract original URL from Wayback URLs
        # Pattern: /web/YYYYMMDDhhmmssxx_/http://...
        if '/web/' in link and link.startswith('/web/'):
            match = re.search(r'/web/\d+[a-z_]+/(https?://[^"\']+)', link)
            if match:
                link = match.group(1)
            else:
                # Skip if it's a wayback URL we can't parse
                continue
        elif 'archive.org/web/' in link:
            # Full wayback URL
            match = re.search(r'archive\.org/web/\d+[a-z_]*/(https?://[^"\']+)', link)
            if match:
                link = match.group(1)
            else:
                continue
        
        # Skip mailto and javascript links
        if link.startswith(('mailto:', 'javascript:')):
            continue
            
        cleaned_links.add(link)
    
    return cleaned_links


def download_page(url):
    """Download a page from Wayback Machine with retry logic."""
    wayback_url = get_wayback_url(url)
    
    for attempt in range(MAX_RETRIES):
        try:
            response = requests.get(wayback_url, timeout=30)
            response.raise_for_status()
            print(f"  ✓ Downloaded successfully")
            return response.content
        except requests.RequestException as e:
            if attempt < MAX_RETRIES - 1:
                print(f"  ✗ Attempt {attempt + 1} failed, waiting {RETRY_DELAY}s before retry...")
                time.sleep(RETRY_DELAY)
            else:
                print(f"  ✗ Failed after {MAX_RETRIES} attempts: {str(e)[:100]}")
                return None
    
    return None


def process_url(url, base_url, base_domain):
    """Download and process a single URL."""
    if url in visited:
        return
    
    visited.add(url)
    
    print(f"\n[{len(visited)}/{len(visited) + len(to_visit)}] Processing: {url}")
    
    # Download content
    content = download_page(url)
    if not content:
        return
    
    # Save to file
    local_path = get_local_path(url, base_url, OUTPUT_DIR)
    save_file(content, local_path)
    
    # Save progress after each successful download
    save_progress()
    
    # Extract and queue links from HTML files
    is_html = (url.endswith(('.html', '.htm', '.asp', '.aspx', '.php')) or 
               '.' not in os.path.basename(urlparse(url).path))
    
    if is_html:
        try:
            html_content = content.decode('utf-8', errors='ignore')
            links = extract_links(html_content, url)
            
            new_links = 0
            for link in links:
                # Normalize link
                absolute_link = normalize_url(link, url)
                
                # Queue internal links and assets
                if is_internal_link(absolute_link, base_domain):
                    if absolute_link not in visited and absolute_link not in to_visit:
                        to_visit.append(absolute_link)
                        new_links += 1
            
            if new_links > 0:
                print(f"  Found {new_links} new links to download")
                save_progress()  # Save updated queue
        except Exception as e:
            print(f"  Error processing links: {e}")
    
    # Be nice to the server
    if to_visit:  # Only delay if there are more pages to download
        print(f"  Waiting {DELAY} seconds before next request...")
        time.sleep(DELAY)


def main():
    """Main function to orchestrate the download."""
    global visited, to_visit
    
    print(f"Starting download of {BASE_URL}")
    print(f"Wayback Machine snapshot: {TARGET_DATE}")
    print(f"Output directory: {OUTPUT_DIR}")
    print(f"Delay between requests: {DELAY} seconds")
    print("-" * 60)
    
    # Load previous progress
    visited, queued = load_progress()
    to_visit = deque(queued)
    
    # Start with the base URL if nothing in queue
    base_domain = urlparse(BASE_URL).netloc
    if not to_visit and BASE_URL not in visited:
        to_visit.append(BASE_URL)
    
    # Process queue
    try:
        while to_visit:
            url = to_visit.popleft()
            process_url(url, BASE_URL, base_domain)
    except KeyboardInterrupt:
        print("\n\nDownload interrupted by user")
        save_progress()
        print(f"Progress saved. Run the script again to resume.")
    
    print("-" * 60)
    print(f"Download complete! Total files: {len(visited)}")
    print(f"Files saved to: {OUTPUT_DIR}")
    print(f"Progress file: {PROGRESS_FILE}")


if __name__ == "__main__":
    main()
