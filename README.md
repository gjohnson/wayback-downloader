# Wayback Machine Archive Downloader

This script downloads an archived snapshot of www.stevensmfg.com from the Internet Archive's Wayback Machine.

Current snapshot: August 9, 2024 09:10:56 (20240809091056)

## Setup

1. Install Python 3.6 or higher
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

Run the script:
```bash
python download_archive.py
```

The script will:
- Download the specified snapshot (20240809091056) from archive.org
- Start from the homepage and follow all internal links recursively
- Download HTML pages, CSS files, JavaScript files, and images
- Save all files to the `stevensmfg_archive/` directory
- Preserve the original directory structure
- Save progress to `download_progress.json` after each successful download

### Resuming Downloads

If the download is interrupted (rate limiting, network issues, or Ctrl+C), simply run the script again:
```bash
python download_archive.py
```

The script will automatically:
- Skip files that were already downloaded
- Resume from where it left off
- Continue processing the remaining queue

You can check `download_progress.json` to see what's been downloaded and what's still queued.

## Configuration

You can modify these variables in `download_archive.py`:
- `TARGET_DATE`: Change to a different snapshot timestamp (format: YYYYMMDDhhmmss)
- `OUTPUT_DIR`: Change the output directory name
- `DELAY`: Adjust delay between requests (default: 65 seconds to respect rate limits)
- `RETRY_DELAY`: Time to wait before retrying failed requests (default: 120 seconds)

## Notes

- The script downloads HTML pages, CSS, JavaScript, and images (jpg, png, gif, svg, etc.)
- A 65-second delay between requests respects the Internet Archive's rate limits
- Failed requests are retried up to 3 times with a 2-minute delay between attempts
- Only internal links (same domain) are followed
- The script will skip already-visited URLs to avoid duplicates
- Progress is saved after each successful download, so you can safely interrupt and resume
- If you hit rate limits, just wait a while and run the script again - it will resume automatically
