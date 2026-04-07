"""
PCPartPicker Scraper - Listing Page Scraper
=============================================
Scrapes product listing/search pages to get summary data for all products.
"""

from bs4 import BeautifulSoup
from typing import List, Optional
import logging
import re

from .models import ProductListing
from .categories import Category
from .browser import wait_for_cloudflare, random_delay

logger = logging.getLogger(__name__)


def scrape_listing_page(driver, category: Category, page: int = 1) -> List[ProductListing]:
    """
    Scrape a single listing page for a category.
    
    Args:
        driver: The UC Chrome driver.
        category: The category to scrape.
        page: Page number (1-indexed).
    
    Returns:
        List of ProductListing objects found on this page.
    """
    url = category.listing_page_url(page)
    logger.info(f"Scraping listing: {category.name} page {page} -> {url}")
    
    driver.get(url)
    html = wait_for_cloudflare(driver)
    
    soup = BeautifulSoup(html, 'html.parser')
    
    # ── Verify we are on the correct page ──
    # PCPartPicker has a setting for items per page or might wrap around
    active_page_el = soup.select_one('.pagination .active a, .pagination .current')
    if active_page_el and active_page_el.get_text(strip=True).isdigit():
        actual_page = int(active_page_el.get_text(strip=True))
        if actual_page != page:
            logger.warning(f"  Requested page {page}, but site shows page {actual_page} as active. Likely wrapped around.")
            return []
    
    products = []
    
    rows = soup.select('tr[class*="tr__product"]')
    logger.info(f"  Found {len(rows)} product rows on page {page}")
    
    for row in rows:
        product = _parse_listing_row(row, category)
        if product:
            products.append(product)
    
    return products


def scrape_all_listing_pages(
    driver, 
    category: Category, 
    max_pages: Optional[int] = None
) -> List[ProductListing]:
    """
    Scrape ALL listing pages for a category.
    
    Args:
        driver: The UC Chrome driver.
        category: The category to scrape.
        max_pages: Optional cap on number of pages to scrape.
    
    Returns:
        Combined list of all ProductListing objects across all pages.
    """
    all_products = []
    seen_urls = set()  # Track product URLs to detect pagination wrap-around
    page = 1
    
    while True:
        if max_pages and page > max_pages:
            logger.info(f"  Reached max_pages limit ({max_pages})")
            break
        
        products = scrape_listing_page(driver, category, page)
        
        if not products:
            logger.info(f"  No products found on page {page}, stopping pagination")
            break
        
        # Check for duplicate products (PCPartPicker silently returns page 1
        # content when you request a page beyond the last one)
        new_products = []
        for p in products:
            if p.url not in seen_urls:
                seen_urls.add(p.url)
                new_products.append(p)
        
        duplicate_count = len(products) - len(new_products)
        if duplicate_count > len(products) * 0.5:
            # More than 50% duplicates = we've wrapped around
            logger.info(
                f"  Page {page} has {duplicate_count}/{len(products)} duplicates "
                f"-- pagination wrapped around, stopping"
            )
            break
        
        if new_products:
            all_products.extend(new_products)
            if duplicate_count > 0:
                logger.info(f"  Added {len(new_products)} new products (skipped {duplicate_count} duplicates)")
        
        logger.info(f"  Total so far: {len(all_products)} unique products")
        
        page += 1
        random_delay(3.0, 6.0)
    
    logger.info(f"Finished {category.name}: {len(all_products)} unique products across {page - 1} pages")
    return all_products


def get_total_pages(driver, category: Category) -> int:
    """
    Get the total number of pages for a category by checking pagination.
    
    Args:
        driver: The UC Chrome driver.
        category: The category to check.
    
    Returns:
        Total number of pages.
    """
    url = category.listing_url
    driver.get(url)
    html = wait_for_cloudflare(driver)
    
    soup = BeautifulSoup(html, 'html.parser')
    
    pagination = soup.select('.pagination a')
    if pagination:
        page_numbers = []
        for a in pagination:
            text = a.get_text(strip=True)
            if text.isdigit():
                page_numbers.append(int(text))
        if page_numbers:
            return max(page_numbers)
    
    return 1


def _parse_listing_row(row, category: Category) -> Optional[ProductListing]:
    """Parse a single <tr> from the listing table into a ProductListing."""
    try:
        # Product name and URL
        name_el = row.select_one('td.td__name a')
        if not name_el:
            return None
        
        name = name_el.get_text(strip=True)
        url = name_el.get('href', '')
        
        if not name or not url:
            return None
        
        # Rating count (appears in the name text or rating column)
        rating_count = ""
        rating_el = row.select_one('td.td__rating')
        if rating_el:
            rating_count = rating_el.get_text(strip=True)
        
        # Clean name (remove rating count from end if present)
        name_clean = re.sub(r'\(\d+\)\s*$', '', name).strip()
        
        # Price
        price = ""
        price_el = row.select_one('td.td__price')
        if price_el:
            price_text = price_el.get_text(strip=True)
            # Extract just the dollar amount
            price_match = re.search(r'\$[\d,]+\.?\d*', price_text)
            if price_match:
                price = price_match.group(0)
        
        # Summary specs from td__spec columns
        summary_specs = {}
        spec_cells = row.select('td[class*="td__spec"]')
        col_names = category.listing_columns
        
        for i, cell in enumerate(spec_cells):
            cell_text = cell.get_text(strip=True)
            if cell_text:
                # The cell text often has the label concatenated with the value
                # e.g., "Core Count8" -> we need to split this
                col_name = col_names[i] if i < len(col_names) else f"spec_{i}"
                
                # Try to extract just the value by removing the column name
                value = cell_text
                if col_name in cell_text:
                    value = cell_text.replace(col_name, '', 1).strip()
                
                if value:
                    summary_specs[col_name] = value
        
        return ProductListing(
            name=name_clean,
            url=url,
            category=category.slug,
            listing_price=price,
            rating_count=rating_count,
            summary_specs=summary_specs,
        )
    
    except Exception as e:
        logger.warning(f"Failed to parse listing row: {e}")
        return None
