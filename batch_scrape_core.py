"""
Batch Scrape Core Categories
=============================
Scrapes the top 100 products (Page 1) for all 5 core categories.
Estimated time: ~40-50 minutes total.
"""

from scraper import PCPPScraper
import logging
import time

logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(message)s', datefmt='%H:%M:%S')
logger = logging.getLogger('batch_scrape')

CORE_CATEGORIES = [
    "cpu", 
    "video-card", 
    "motherboard", 
    "memory", 
    "power-supply"
]

def run_batch():
    with PCPPScraper(headless=False) as scraper:
        for cat in CORE_CATEGORIES:
            logger.info(f"\n{'='*40}")
            logger.info(f"  STARTING CATEGORY: {cat.upper()}")
            logger.info(f"{'='*40}")
            
            try:
                # 1. Scrape Page 1 (Top 100)
                listings = scraper.scrape_listings(cat, max_pages=1)
                logger.info(f"Found {len(listings)} listings for {cat}")
                
                # 2. Scrape full details for those 100
                details = scraper.scrape_details(listings)
                
                # 3. Save
                csv_path = scraper.save_csv(details, cat)
                logger.info(f"SUCCESS: Saved {len(details)} {cat} products to {csv_path}")
                
                # Small breather between categories
                time.sleep(10)
                
            except Exception as e:
                logger.error(f"FAILED to scrape {cat}: {e}")

if __name__ == "__main__":
    run_batch()
