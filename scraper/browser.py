"""
PCPartPicker Scraper - Browser Management
==========================================
Handles Brave browser lifecycle with undetected-chromedriver.
Auto-detects Brave version to avoid driver mismatch errors.
"""

import undetected_chromedriver as uc
import os
import re
import subprocess
import time
import random
import logging

logger = logging.getLogger(__name__)


def _detect_brave_version() -> int:
    """Auto-detect Brave browser major version from the executable."""
    brave_path = get_brave_path()
    try:
        # Read the version from Brave's parent directory structure
        app_dir = os.path.dirname(brave_path)
        for entry in os.listdir(app_dir):
            match = re.match(r'^(\d+)\.', entry)
            if match:
                version = int(match.group(1))
                if version > 50:  # Sanity check: Chrome-based versions are > 50
                    logger.info(f"Auto-detected Brave version: {version}")
                    return version
        
        # Fallback: run brave --version
        result = subprocess.run(
            [brave_path, '--version'],
            capture_output=True, text=True, timeout=10
        )
        match = re.search(r'(\d+)\.\d+\.\d+\.\d+', result.stdout)
        if match:
            version = int(match.group(1))
            logger.info(f"Auto-detected Brave version (via --version): {version}")
            return version
    except Exception as e:
        logger.warning(f"Could not auto-detect Brave version: {e}")
    
    # Last resort fallback
    logger.warning("Using fallback Brave version: 146")
    return 146


def get_brave_path() -> str:
    """Get the path to the Brave browser executable."""
    user_home = os.environ['USERPROFILE']
    path = os.path.join(
        user_home, 'AppData', 'Local', 'BraveSoftware',
        'Brave-Browser', 'Application', 'brave.exe'
    )
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Brave browser not found at: {path}\n"
            "Please install Brave or update the path."
        )
    return path


def create_driver(headless: bool = False) -> uc.Chrome:
    """
    Create and return an undetected Chrome driver using Brave.
    
    Args:
        headless: If True, run in headless mode (less reliable for Cloudflare).
    
    Returns:
        Configured undetected_chromedriver.Chrome instance.
    """
    brave_path = get_brave_path()
    version = _detect_brave_version()
    
    options = uc.ChromeOptions()
    
    driver = uc.Chrome(
        options=options,
        browser_executable_path=brave_path,
        version_main=version,
        headless=headless
    )
    
    logger.info(f"Browser launched (Brave v{version}, headless={headless})")
    return driver


def wait_for_cloudflare(driver, max_wait: int = 15) -> str:
    """
    Wait for Cloudflare challenge to resolve, then return page source.
    
    Args:
        driver: The Chrome driver instance.
        max_wait: Maximum seconds to wait for Cloudflare challenge.
    
    Returns:
        The page source HTML after Cloudflare resolution.
    """
    time.sleep(random.uniform(2, 4))
    
    try:
        title = driver.title
    except Exception:
        title = ""
    
    page_snippet = driver.page_source[:3000]
    
    if "Just a moment" in title or "Cloudflare" in page_snippet:
        logger.info(f"Cloudflare challenge detected, waiting up to {max_wait}s...")
        time.sleep(max_wait)
    
    return driver.page_source


def random_delay(min_s: float = 2.0, max_s: float = 5.0):
    """Sleep for a random duration to mimic human behavior."""
    delay = random.uniform(min_s, max_s)
    logger.debug(f"Sleeping {delay:.1f}s...")
    time.sleep(delay)
