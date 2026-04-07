"""
PCPartPicker Explorer
=====================
Explores the structure of PCPartPicker to map out:
1. What categories exist (CPU, GPU, RAM, etc.)
2. What data is on a product listing page
3. What specs are on an individual product page
4. What price/availability data is present

Saves raw HTML snapshots to ./exploration/ for offline analysis.
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import undetected_chromedriver as uc
from bs4 import BeautifulSoup
import time
import random
import os
import json

# ─── Config ───────────────────────────────────────────────────────
BRAVE_PATH = os.path.join(
    os.environ['USERPROFILE'], 
    'AppData', 'Local', 'BraveSoftware', 
    'Brave-Browser', 'Application', 'brave.exe'
)
EXPLORE_DIR = os.path.join(os.path.dirname(__file__), 'exploration')
os.makedirs(EXPLORE_DIR, exist_ok=True)

# ─── Browser Setup ────────────────────────────────────────────────
def create_driver():
    """Create and return an undetected Chrome driver using Brave."""
    options = uc.ChromeOptions()
    driver = uc.Chrome(
        options=options,
        browser_executable_path=BRAVE_PATH,
        version_main=146,
        headless=False
    )
    return driver

def wait_for_cloudflare(driver, max_wait=20):
    """Wait for Cloudflare challenge to resolve."""
    time.sleep(random.uniform(3, 5))
    if "Just a moment" in driver.title or "Cloudflare" in driver.page_source[:2000]:
        print("  ⏳ Cloudflare challenge detected, waiting...")
        time.sleep(max_wait)
    return driver.page_source

def save_html(filename, html):
    """Save HTML to exploration directory."""
    path = os.path.join(EXPLORE_DIR, filename)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"  💾 Saved: {path}")

# ─── Explorations ─────────────────────────────────────────────────

def explore_categories(driver):
    """
    Explore the main /products page to discover all hardware categories
    (CPU, GPU, Motherboard, RAM, etc.) and their URLs.
    """
    print("\n" + "="*60)
    print("🔍 PHASE 1: Discovering Product Categories")
    print("="*60)
    
    url = "https://pcpartpicker.com/products/"
    print(f"  Navigating to {url}")
    driver.get(url)
    html = wait_for_cloudflare(driver)
    save_html("categories_page.html", html)
    
    soup = BeautifulSoup(html, 'html.parser')
    
    categories = {}
    # Look for category links
    for link in soup.select('a[href*="/products/"]'):
        href = link.get('href', '')
        text = link.get_text(strip=True)
        if text and '/products/' in href and href != '/products/':
            cat_slug = href.rstrip('/').split('/')[-1]
            if cat_slug and cat_slug != 'products' and len(text) < 50:
                categories[cat_slug] = {
                    'name': text,
                    'url': f"https://pcpartpicker.com{href}" if href.startswith('/') else href
                }
    
    print(f"\n  📋 Found {len(categories)} categories:")
    for slug, info in sorted(categories.items()):
        print(f"     • {info['name']:30s} → {slug}")
    
    return categories

def explore_product_listing(driver, category_url, category_name):
    """
    Explore a category listing page (e.g., /products/cpu/)
    to understand the table structure, filters, and available columns.
    """
    print(f"\n" + "="*60)
    print(f"🔍 PHASE 2: Exploring '{category_name}' Listing Page")
    print("="*60)
    
    print(f"  Navigating to {category_url}")
    driver.get(category_url)
    html = wait_for_cloudflare(driver)
    save_html(f"listing_{category_name.lower().replace(' ', '_')}.html", html)
    
    soup = BeautifulSoup(html, 'html.parser')
    
    # ── Extract table headers (columns available) ──
    headers = []
    header_row = soup.select_one('tr.tr__header')
    if header_row:
        for th in header_row.select('td, th'):
            col_text = th.get_text(strip=True)
            if col_text:
                headers.append(col_text)
    
    print(f"\n  📊 Table Columns ({len(headers)}):")
    for h in headers:
        print(f"     • {h}")
    
    # ── Extract first few product rows ──
    rows = soup.select('tr[class*="tr__product"]')
    print(f"\n  📦 Found {len(rows)} products on this page")
    
    products_sample = []
    for row in rows[:3]:  # Just first 3 for exploration
        product = {}
        
        # Product name
        name_el = row.select_one('.td__name a, .td__nameWrapper a')
        if name_el:
            product['name'] = name_el.get_text(strip=True)
            product['url'] = name_el.get('href', '')
        
        # All td cells
        cells = row.select('td')
        for i, cell in enumerate(cells):
            col_name = headers[i] if i < len(headers) else f"col_{i}"
            cell_text = cell.get_text(strip=True)
            if cell_text and col_name not in product:
                product[col_name] = cell_text
        
        if product:
            products_sample.append(product)
    
    if products_sample:
        print(f"\n  📝 Sample Product Data:")
        for p in products_sample:
            print(f"     ─────────────────────────")
            for k, v in p.items():
                print(f"     {k}: {v}")
    
    # ── Extract available filters / specs sidebar ──
    filters = []
    for spec_group in soup.select('.specGroup, .filter, [class*="filter"]'):
        label = spec_group.select_one('h4, label, .filterLabel')
        if label:
            filters.append(label.get_text(strip=True))
    
    if filters:
        print(f"\n  🔧 Available Filters ({len(filters)}):")
        for f in filters:
            print(f"     • {f}")
    
    # ── Check pagination ──
    pagination = soup.select('.pagination a, .pageNav a')
    if pagination:
        last_page = max([int(a.get_text(strip=True)) for a in pagination if a.get_text(strip=True).isdigit()], default=1)
        print(f"\n  📄 Pagination: {last_page} pages found")
    
    return products_sample

def explore_product_detail(driver, product_url, product_name):
    """
    Explore an individual product page to map out ALL available specs,
    pricing, images, and compatibility info.
    """
    print(f"\n" + "="*60)
    print(f"🔍 PHASE 3: Exploring Product Detail Page")
    print(f"   Product: {product_name}")
    print("="*60)
    
    full_url = f"https://pcpartpicker.com{product_url}" if product_url.startswith('/') else product_url
    print(f"  Navigating to {full_url}")
    driver.get(full_url)
    html = wait_for_cloudflare(driver)
    
    slug = product_url.rstrip('/').split('/')[-1]
    save_html(f"product_{slug}.html", html)
    
    soup = BeautifulSoup(html, 'html.parser')
    
    result = {
        'name': None,
        'specs': {},
        'prices': [],
        'images': [],
        'rating': None,
        'compatible_parts': []
    }
    
    # ── Product Title ──
    title = soup.select_one('h1.pageTitle')
    if title:
        result['name'] = title.get_text(strip=True)
        print(f"\n  🏷️  Name: {result['name']}")
    
    # ── Specs Table ──
    print(f"\n  📐 Specifications:")
    specs_section = soup.select('.specs .group, .group--spec, .spec-group')
    if not specs_section:
        # Try alternative selectors
        specs_section = soup.select('.specs tr, .specTable tr')
    
    for spec in specs_section:
        label = spec.select_one('h3, .spec-label, td:first-child')
        value = spec.select_one('div, .spec-value, td:last-child')
        if label and value:
            key = label.get_text(strip=True)
            val = value.get_text(strip=True)
            if key and val and key != val:
                result['specs'][key] = val
                print(f"     {key}: {val}")
    
    # Also try the .specs section with a different structure
    if not result['specs']:
        for row in soup.select('.specs .group'):
            title_el = row.select_one('.group__title')
            content_el = row.select_one('.group__content')
            if title_el and content_el:
                key = title_el.get_text(strip=True)
                val = content_el.get_text(strip=True)
                result['specs'][key] = val
                print(f"     {key}: {val}")
    
    # ── Pricing Table ──
    print(f"\n  💰 Pricing:")
    price_rows = soup.select('tr.tr__product')
    for row in price_rows:
        vendor = row.select_one('.td__logo img, .td__seller')
        price = row.select_one('.td__finalPrice, .td__price')
        stock = row.select_one('.td__stock, .td__availability')
        
        price_info = {}
        if vendor:
            price_info['vendor'] = vendor.get('alt', '') or vendor.get_text(strip=True)
        if price:
            price_info['price'] = price.get_text(strip=True)
        if stock:
            price_info['stock'] = stock.get_text(strip=True)
        
        if price_info:
            result['prices'].append(price_info)
            vendor_name = price_info.get('vendor', 'Unknown')
            price_val = price_info.get('price', 'N/A')
            print(f"     {vendor_name}: {price_val}")
    
    # ── Images ──
    images = soup.select('.single_image_gallery_box img, .productImage img')
    for img in images:
        src = img.get('src', '')
        if src:
            result['images'].append(src)
    print(f"\n  🖼️  Images found: {len(result['images'])}")
    
    # ── Rating ──
    rating = soup.select_one('.product--rating, .ratingCount')
    if rating:
        result['rating'] = rating.get_text(strip=True)
        print(f"  ⭐ Rating: {result['rating']}")
    
    # ── Save structured data ──
    json_path = os.path.join(EXPLORE_DIR, f"product_{slug}_data.json")
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    print(f"\n  💾 Structured data saved: {json_path}")
    
    return result

# ─── Main Exploration Flow ────────────────────────────────────────

def main():
    print("=" * 50)
    print("   PCPartPicker Structure Explorer")
    print("=" * 50)
    
    driver = create_driver()
    
    try:
        # Phase 1: Discover categories
        categories = explore_categories(driver)
        
        # Phase 2: Explore CPU listing page (most relevant for your project)
        cpu_url = "https://pcpartpicker.com/products/cpu/"
        cpu_products = explore_product_listing(driver, cpu_url, "CPU")
        
        # Phase 3: Explore a specific product detail page
        # Use the AMD Ryzen 7 5800XT we already know works
        test_product_url = "https://pcpartpicker.com/product/fN88TW"
        explore_product_detail(driver, test_product_url, "AMD Ryzen 7 5800XT")
        
        # ── Summary ──
        print("\n" + "="*60)
        print("📊 EXPLORATION SUMMARY")
        print("="*60)
        print(f"  Categories discovered: {len(categories)}")
        print(f"  Listing products sampled: {len(cpu_products)}")
        print(f"  HTML snapshots saved to: {EXPLORE_DIR}")
        print(f"\n  Next steps:")
        print(f"  1. Review the saved HTML files to refine CSS selectors")
        print(f"  2. Explore more categories (GPU, Motherboard, RAM, etc.)")
        print(f"  3. Build the structured scraper module")
        
    except Exception as e:
        print(f"\n❌ Error during exploration: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\n🔒 Closing browser...")
        driver.quit()

if __name__ == "__main__":
    main()
