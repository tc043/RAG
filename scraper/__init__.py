"""
PCPartPicker Scraper Module
============================
A modular scraper for PCPartPicker hardware data.

Usage:
    from scraper import PCPPScraper
    
    with PCPPScraper() as scraper:
        # Scrape CPU listings (page 1 only)
        listings = scraper.scrape_listings("cpu", max_pages=1)
        
        # Scrape full details for those products
        details = scraper.scrape_details(listings)
        
        # Save to CSV
        csv_path = scraper.save_csv(details, "cpu")
        
        # Load as Polars DataFrame
        df = scraper.load_dataframe(csv_path)
        print(df)
"""

import logging
import sys

from .browser import create_driver, random_delay
from .categories import CATEGORIES, get_category, all_category_slugs, Category
from .models import ProductListing, ProductDetail, Price
from .listing_scraper import scrape_listing_page, scrape_all_listing_pages, get_total_pages
from .detail_scraper import scrape_product_detail, scrape_product_details_batch
from .storage import save_to_csv, save_to_json, load_polars_dataframe, load_all_category_dataframes

__all__ = [
    'PCPPScraper',
    'ProductListing', 
    'ProductDetail', 
    'Price',
    'CATEGORIES',
]


class PCPPScraper:
    """
    Main scraper class. Use as a context manager to manage browser lifecycle.
    
    Example:
        with PCPPScraper() as scraper:
            listings = scraper.scrape_listings("cpu", max_pages=1)
            details = scraper.scrape_details(listings)
            csv_path = scraper.save_csv(details, "cpu")
    """
    
    def __init__(self, headless: bool = False, log_level: int = logging.INFO):
        self.headless = headless
        self.driver = None
        
        # Configure logging
        logging.basicConfig(
            level=log_level,
            format='[%(levelname)s] %(name)s: %(message)s',
            stream=sys.stdout,
        )
        self.logger = logging.getLogger('scraper')
    
    def __enter__(self):
        self.driver = create_driver(headless=self.headless)
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
        return False
    
    def scrape_listings(
        self, 
        category_slug: str, 
        max_pages: int = None
    ) -> list:
        """
        Scrape product listings for a category.
        
        Args:
            category_slug: Category to scrape (e.g., "cpu", "video-card").
            max_pages: Max pages to scrape (None = all pages).
        
        Returns:
            List of ProductListing objects.
        """
        category = get_category(category_slug)
        return scrape_all_listing_pages(self.driver, category, max_pages)
    
    def scrape_details(
        self, 
        listings: list,
        delay_range: tuple = (3.0, 6.0),
    ) -> list:
        """
        Scrape detail pages for a list of product listings.
        
        Args:
            listings: List of ProductListing objects.
            delay_range: (min, max) delay between requests in seconds.
        
        Returns:
            List of ProductDetail objects.
        """
        def progress(current, total, name):
            self.logger.info(f"  [{current}/{total}] {name}")
        
        return scrape_product_details_batch(
            self.driver, listings, delay_range, on_progress=progress
        )
    
    def save_csv(self, details: list, category_slug: str, data_dir: str = None) -> str:
        """Save product details to CSV. Returns the file path."""
        return save_to_csv(details, category_slug, data_dir)
    
    def save_json(self, details: list, category_slug: str, data_dir: str = None) -> str:
        """Save product details to JSON. Returns the file path."""
        return save_to_json(details, category_slug, data_dir)
    
    def load_dataframe(self, csv_path: str):
        """Load a CSV into a Polars DataFrame."""
        return load_polars_dataframe(csv_path)
    
    @staticmethod
    def available_categories() -> list:
        """Return all available category slugs."""
        return all_category_slugs()
