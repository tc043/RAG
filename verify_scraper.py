"""
PCPartPicker Scraper - VERIFICATION SCRIPT
============================================
This is the FIRST PRIORITY: verify that every component of the scraper
works correctly before running full scrapes.

Tests:
  1. Browser creation and Cloudflare bypass
  2. Listing scraper on CPU page 1 (first 3 products)
  3. Detail scraper on a known product (AMD Ryzen 7 5800XT)
  4. CSV output + Polars DataFrame loading
  5. Data accuracy spot-check
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import os
import logging
import traceback

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(levelname)s] %(message)s',
    stream=sys.stdout,
)
logger = logging.getLogger('verify')

# Track results
results = {}

def test(name):
    """Decorator to track test results."""
    def decorator(func):
        def wrapper(*args, **kwargs):
            print(f"\n{'='*60}")
            print(f"TEST: {name}")
            print(f"{'='*60}")
            try:
                result = func(*args, **kwargs)
                results[name] = 'PASS'
                print(f"\n  >> RESULT: PASS")
                return result
            except Exception as e:
                results[name] = f'FAIL: {e}'
                print(f"\n  >> RESULT: FAIL - {e}")
                traceback.print_exc()
                return None
        return wrapper
    return decorator


@test("1. Browser Creation")
def test_browser():
    """Test that we can create a browser and navigate."""
    from scraper.browser import create_driver, wait_for_cloudflare
    
    driver = create_driver(headless=False)
    print("  Browser created successfully")
    
    driver.get("https://pcpartpicker.com/")
    html = wait_for_cloudflare(driver)
    
    assert len(html) > 1000, f"Page HTML too short ({len(html)} chars)"
    assert "pcpartpicker" in html.lower(), "Not on PCPartPicker"
    print(f"  Homepage loaded: {len(html)} chars")
    print(f"  Title: {driver.title}")
    
    return driver


@test("2. Listing Scraper (CPU page 1)")
def test_listing(driver):
    """Test that listing scraper extracts products correctly."""
    from scraper.categories import get_category
    from scraper.listing_scraper import scrape_listing_page
    
    category = get_category("cpu")
    products = scrape_listing_page(driver, category, page=1)
    
    assert len(products) > 0, "No products found on CPU page 1"
    print(f"  Found {len(products)} products on page 1")
    
    # Verify first 3 products have required fields
    for i, p in enumerate(products[:3]):
        print(f"\n  Product {i+1}:")
        print(f"    Name:  {p.name}")
        print(f"    URL:   {p.url}")
        print(f"    Price: {p.listing_price}")
        print(f"    Specs: {p.summary_specs}")
        
        assert p.name, f"Product {i+1} has no name"
        assert p.url, f"Product {i+1} has no URL"
        assert p.url.startswith('/product/'), f"Product {i+1} URL invalid: {p.url}"
        assert p.listing_price, f"Product {i+1} has no price"
        assert '$' in p.listing_price, f"Product {i+1} price missing $: {p.listing_price}"
    
    return products


@test("3. Detail Scraper (AMD Ryzen 7 5800XT)")
def test_detail(driver):
    """Test detail scraper on a known product with expected data."""
    from scraper.models import ProductListing
    from scraper.detail_scraper import scrape_product_detail
    
    # Create a ProductListing for the known product
    known_product = ProductListing(
        name="AMD Ryzen 7 5800XT",
        url="/product/fN88TW/amd-ryzen-7-5800xt-38-ghz-8-core-processor-100-100001582box",
        category="cpu",
        listing_price="$239.00",
    )
    
    detail = scrape_product_detail(driver, known_product)
    
    assert detail is not None, "Detail scraper returned None"
    assert detail.name, "No product name extracted"
    print(f"  Name: {detail.name}")
    
    # Verify specs
    assert len(detail.specs) >= 10, f"Too few specs extracted: {len(detail.specs)}"
    print(f"  Specs extracted: {len(detail.specs)}")
    
    # Check critical spec fields for a CPU
    critical_specs = ['Socket', 'Core Count', 'TDP', 'Microarchitecture']
    for spec in critical_specs:
        value = detail.specs.get(spec, 'MISSING')
        print(f"    {spec}: {value}")
        assert value != 'MISSING', f"Critical spec '{spec}' is missing"
    
    # Verify known values for this specific CPU
    assert detail.specs.get('Socket') == 'AM4', f"Socket should be AM4, got {detail.specs.get('Socket')}"
    assert detail.specs.get('Core Count') == '8', f"Core Count should be 8, got {detail.specs.get('Core Count')}"
    assert 'Zen 3' in detail.specs.get('Microarchitecture', ''), "Microarchitecture should contain 'Zen 3'"
    print("  Known values verified (AM4, 8 cores, Zen 3)")
    
    # Verify pricing
    print(f"  Prices found: {len(detail.prices)}")
    for price in detail.prices:
        print(f"    {price.vendor}: {price.final_price} ({price.availability})")
    
    # Verify flat dict conversion
    flat = detail.to_flat_dict()
    assert 'name' in flat, "Flat dict missing 'name'"
    assert 'spec_Socket' in flat, "Flat dict missing 'spec_Socket'"
    print(f"  Flat dict keys: {len(flat)}")
    
    return detail


@test("4. CSV + Polars Storage")
def test_storage(detail):
    """Test saving to CSV and loading as Polars DataFrame."""
    from scraper.storage import save_to_csv, load_polars_dataframe
    
    # Create test data dir
    test_dir = os.path.join(os.path.dirname(__file__), 'data', 'test')
    os.makedirs(test_dir, exist_ok=True)
    
    # Save to CSV
    csv_path = save_to_csv([detail], "cpu_test", data_dir=test_dir, timestamp=False)
    assert os.path.exists(csv_path), f"CSV file not created: {csv_path}"
    
    # Check file size
    file_size = os.path.getsize(csv_path)
    print(f"  CSV saved: {csv_path} ({file_size} bytes)")
    assert file_size > 100, f"CSV file too small ({file_size} bytes)"
    
    # Load with Polars
    import polars as pl
    df = load_polars_dataframe(csv_path)
    
    assert df.shape[0] == 1, f"Expected 1 row, got {df.shape[0]}"
    assert df.shape[1] >= 15, f"Expected 15+ columns, got {df.shape[1]}"
    print(f"  Polars DataFrame: {df.shape[0]} rows x {df.shape[1]} columns")
    print(f"  Columns: {df.columns[:10]}...")
    
    # Verify data integrity
    name = df['name'][0]
    socket = df['spec_Socket'][0]
    print(f"  Verify -> name: {name}")
    print(f"  Verify -> spec_Socket: {socket}")
    assert 'Ryzen 7 5800XT' in name, f"Name mismatch: {name}"
    assert socket == 'AM4', f"Socket mismatch: {socket}"
    
    # Cleanup test file
    os.remove(csv_path)
    print("  Test CSV cleaned up")
    
    return df


@test("5. Data Accuracy Spot-Check")
def test_accuracy(detail):
    """Cross-reference extracted data against known specs."""
    
    expected = {
        'Manufacturer': 'AMD',
        'Socket': 'AM4',
        'Core Count': '8',
        'Thread Count': '16',
        'TDP': '105 W',
        'Microarchitecture': 'Zen 3',
        'L3 Cache': '32 MB',
        'Lithography': '7 nm',
    }
    
    mismatches = []
    for key, expected_val in expected.items():
        actual_val = detail.specs.get(key, 'MISSING')
        status = 'OK' if actual_val == expected_val else 'MISMATCH'
        print(f"  {key:25s}: expected={expected_val:10s} actual={actual_val:10s} [{status}]")
        if status == 'MISMATCH':
            mismatches.append(key)
    
    assert len(mismatches) == 0, f"Mismatches found in: {mismatches}"
    print(f"\n  All {len(expected)} spec values match expected data!")


def main():
    print("=" * 60)
    print("  PCPARTPICKER SCRAPER - VERIFICATION SUITE")
    print("=" * 60)
    
    driver = None
    detail = None
    
    try:
        # Test 1: Browser
        driver = test_browser()
        if not driver:
            print("\nBrowser creation failed, cannot continue.")
            return
        
        # Test 2: Listing scraper
        from scraper.browser import random_delay
        random_delay(2, 4)
        products = test_listing(driver)
        
        # Test 3: Detail scraper
        random_delay(2, 4)
        detail = test_detail(driver)
        
        # Test 4: Storage
        if detail:
            test_storage(detail)
        
        # Test 5: Accuracy
        if detail:
            test_accuracy(detail)
    
    finally:
        if driver:
            try:
                driver.quit()
            except Exception:
                pass
    
    # ── Summary ──
    print("\n" + "=" * 60)
    print("  VERIFICATION SUMMARY")
    print("=" * 60)
    
    all_passed = True
    for name, result in results.items():
        icon = 'PASS' if result == 'PASS' else 'FAIL'
        print(f"  [{icon}] {name}")
        if result != 'PASS':
            all_passed = False
            print(f"         {result}")
    
    if all_passed:
        print(f"\n  All {len(results)} tests PASSED!")
        print("  The scraper is ready for full-scale use.")
    else:
        failed = sum(1 for r in results.values() if r != 'PASS')
        print(f"\n  {failed}/{len(results)} tests FAILED.")
        print("  Fix the issues above before running full scrapes.")


if __name__ == "__main__":
    main()
