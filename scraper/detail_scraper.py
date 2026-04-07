"""
PCPartPicker Scraper - Detail Page Scraper
============================================
Scrapes individual product pages for full spec sheets and multi-vendor pricing.
"""

from bs4 import BeautifulSoup
from typing import List, Optional
import logging
import re

from .models import ProductDetail, ProductListing, Price
from .browser import wait_for_cloudflare, random_delay

logger = logging.getLogger(__name__)


def scrape_product_detail(driver, product: ProductListing) -> Optional[ProductDetail]:
    """
    Scrape a single product's detail page for full specs and pricing.
    
    Args:
        driver: The UC Chrome driver.
        product: A ProductListing with the URL to scrape.
    
    Returns:
        ProductDetail with full specs and pricing, or None on failure.
    """
    url = product.full_url
    logger.info(f"Scraping detail: {product.name} -> {url}")
    
    try:
        driver.get(url)
        html = wait_for_cloudflare(driver)
        
        soup = BeautifulSoup(html, 'html.parser')
        
        detail = ProductDetail(
            name="",
            url=product.url,
            category=product.category,
            product_id=product.product_id,
        )
        
        # ── Product Title ──
        title = soup.select_one('h1.pageTitle')
        if title:
            detail.name = title.get_text(strip=True)
        else:
            detail.name = product.name
        
        # ── Specifications ──
        detail.specs = _extract_specs(soup)
        
        # ── Pricing ──
        detail.prices = _extract_prices(soup)
        
        # ── Images ──
        detail.image_urls = _extract_images(soup)
        
        # ── Rating ──
        rating_el = soup.select_one('.product--rating .ratingCount, .actionBox__ratings')
        if rating_el:
            detail.rating = rating_el.get_text(strip=True)
        
        logger.info(
            f"  Extracted: {len(detail.specs)} specs, "
            f"{len(detail.prices)} prices, "
            f"{len(detail.image_urls)} images"
        )
        
        return detail
    
    except Exception as e:
        logger.error(f"Failed to scrape {product.name}: {e}")
        return None


def scrape_product_details_batch(
    driver, 
    products: List[ProductListing],
    delay_range: tuple = (3.0, 6.0),
    on_progress=None,
) -> List[ProductDetail]:
    """
    Scrape detail pages for a batch of products.
    
    Args:
        driver: The UC Chrome driver.
        products: List of ProductListing objects to scrape.
        delay_range: (min, max) seconds to wait between requests.
        on_progress: Optional callback(current, total, product_name).
    
    Returns:
        List of successfully scraped ProductDetail objects.
    """
    details = []
    total = len(products)
    
    for i, product in enumerate(products):
        if on_progress:
            on_progress(i + 1, total, product.name)
        
        detail = scrape_product_detail(driver, product)
        if detail:
            details.append(detail)
        
        # Rate limiting between requests
        if i < total - 1:
            random_delay(*delay_range)
    
    logger.info(f"Batch complete: {len(details)}/{total} products scraped successfully")
    return details


def _extract_specs(soup: BeautifulSoup) -> dict:
    """Extract all specifications from a product detail page."""
    specs = {}
    
    # Primary selector: .group--spec with h3 + div
    for spec in soup.select('.group--spec'):
        label = spec.select_one('h3')
        value = spec.select_one('div')
        if label and value:
            key = label.get_text(strip=True)
            val = value.get_text(strip=True)
            if key and val and key != val:
                specs[key] = val
    
    # Fallback: .specs .group with .group__title + .group__content
    if not specs:
        for group in soup.select('.specs .group'):
            title_el = group.select_one('.group__title')
            content_el = group.select_one('.group__content')
            if title_el and content_el:
                key = title_el.get_text(strip=True)
                val = content_el.get_text(strip=True)
                if key and val:
                    specs[key] = val
    
    return specs


def _extract_prices(soup: BeautifulSoup) -> List[Price]:
    """Extract multi-vendor pricing from the #prices section."""
    prices = []
    
    prices_section = soup.select_one('#prices')
    if not prices_section:
        return prices
    
    for row in prices_section.select('tr'):
        cells = row.select('td')
        if len(cells) < 3:
            continue
        
        # Merchant name (from logo alt text)
        merchant_img = row.select_one('td.td__logo img')
        vendor = merchant_img.get('alt', 'Unknown') if merchant_img else 'Unknown'
        
        # Skip header rows
        if vendor == 'Unknown' and not row.select_one('td.td__finalPrice'):
            continue
        
        # Prices
        base_el = row.select_one('td.td__base')
        final_el = row.select_one('td.td__finalPrice')
        shipping_el = row.select_one('td.td__shipping')
        avail_el = row.select_one('td.td__availability')
        buy_el = row.select_one('td.td__buy a')
        
        if not final_el:
            continue
        
        price = Price(
            vendor=vendor.strip(),
            base_price=base_el.get_text(strip=True) if base_el else '',
            final_price=final_el.get_text(strip=True) if final_el else '',
            shipping=shipping_el.get_text(strip=True) if shipping_el else '',
            availability=avail_el.get_text(strip=True) if avail_el else '',
            buy_url=buy_el.get('href', '') if buy_el else '',
        )
        prices.append(price)
    
    return prices


def _extract_images(soup: BeautifulSoup) -> List[str]:
    """Extract product image URLs."""
    images = []
    
    # Look for product-specific images (not nav/logo images)
    for img in soup.select('img[src*="cdna.pcpartpicker.com"]'):
        src = img.get('src', '')
        # Filter out navigation icons and logos
        if '/static/' in src or 'nav-' in src or 'logo' in src.lower():
            continue
        if src and src not in images:
            # Normalize protocol
            if src.startswith('//'):
                src = 'https:' + src
            images.append(src)
    
    return images
