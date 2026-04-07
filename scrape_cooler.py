import os
import sys
import io
import time
import logging

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

from scraper import PCPPScraper

logging.basicConfig(level=logging.INFO, format='[%(asctime)s] %(message)s', datefmt='%H:%M:%S')
logger = logging.getLogger('scrape_cooler')

def run_cooler_scrape():
    cat = "cpu-cooler"
    with PCPPScraper(headless=False) as scraper:
        logger.info(f"\n{'='*40}")
        logger.info(f"  STARTING CATEGORY: {cat.upper()}")
        logger.info(f"{'='*40}")
        try:
            # Scrape top 100
            listings = scraper.scrape_listings(cat, max_pages=1)
            logger.info(f"Found {len(listings)} listings for {cat}")
            
            # Details
            details = scraper.scrape_details(listings)
            
            # Save
            csv_path = scraper.save_csv(details, cat)
            logger.info(f"SUCCESS: Saved {len(details)} {cat} products to {csv_path}")
            
        except Exception as e:
            logger.error(f"FAILED to scrape {cat}: {e}")

if __name__ == "__main__":
    run_cooler_scrape()
