"""
Scrape Extras: Case and Storage
==============================
Scrapes the top 100 (Page 1) for cases and SSDs/HDDs.
"""

from scraper import PCPPScraper
import logging
import time

logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(message)s', datefmt='%H:%M:%S')
logger = logging.getLogger('scrape_extras')

EXTRA_CATEGORIES = [
    "case",
    "storage"
]

def run_extras():
    with PCPPScraper(headless=False) as scraper:
        for cat in EXTRA_CATEGORIES:
            logger.info(f"\n{'='*40}")
            logger.info(f"  STARTING CATEGORY: {cat.upper()}")
            logger.info(f"{'='*40}")
            
            try:
                listings = scraper.scrape_listings(cat, max_pages=1)
                logger.info(f"Found {len(listings)} listings for {cat}")
                
                details = scraper.scrape_details(listings)
                
                csv_path = scraper.save_csv(details, cat)
                logger.info(f"SUCCESS: Saved {len(details)} {cat} products to {csv_path}")
                
                time.sleep(10)
                
            except Exception as e:
                logger.error(f"FAILED to scrape {cat}: {e}")

if __name__ == "__main__":
    run_extras()
