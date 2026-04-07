"""
Full CPU Category Scrape
=========================
Scrapes ALL CPU listing pages, then ALL product detail pages.
Saves results to data/cpu.csv and data/cpu.json
"""

import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

import time
import logging
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(message)s',
    datefmt='%H:%M:%S',
    stream=sys.stdout,
)
logger = logging.getLogger('scrape_cpu')

from scraper import PCPPScraper

def main():
    start = time.time()
    print("=" * 60)
    print("  FULL CPU CATEGORY SCRAPE")
    print(f"  Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    
    with PCPPScraper() as scraper:
        # ── Phase 1: Listing Pages ──
        print("\n--- PHASE 1: Scraping all CPU listing pages ---")
        listings = scraper.scrape_listings("cpu")
        print(f"\nListings complete: {len(listings)} CPUs found")
        
        # ── Phase 2: Detail Pages ──
        print(f"\n--- PHASE 2: Scraping {len(listings)} product detail pages ---")
        print(f"    Estimated time: ~{len(listings) * 5 / 60:.0f} minutes")
        print(f"    (averaging ~5 seconds per product)\n")
        
        details = scraper.scrape_details(listings, delay_range=(3.0, 6.0))
        print(f"\nDetails complete: {len(details)}/{len(listings)} products scraped")
        
        # ── Phase 3: Save ──
        print("\n--- PHASE 3: Saving data ---")
        csv_path = scraper.save_csv(details, "cpu")
        json_path = scraper.save_json(details, "cpu")
        
        # ── Phase 4: Quick Polars sanity check ──
        print("\n--- PHASE 4: Polars DataFrame check ---")
        df = scraper.load_dataframe(csv_path)
        print(f"  Shape: {df.shape[0]} rows x {df.shape[1]} columns")
        print(f"  Columns: {df.columns[:8]}...")
        
        # Show a quick summary
        if 'cheapest_price' in df.columns:
            print(f"\n  Sample data (first 5):")
            sample_cols = ['name', 'spec_Socket', 'spec_Core Count', 'spec_TDP', 'cheapest_price']
            available_cols = [c for c in sample_cols if c in df.columns]
            print(df.select(available_cols).head(5))
    
    elapsed = time.time() - start
    print(f"\n{'='*60}")
    print(f"  SCRAPE COMPLETE")
    print(f"  Duration: {elapsed/60:.1f} minutes")
    print(f"  Products: {len(details)}")
    print(f"  CSV: {csv_path}")
    print(f"  JSON: {json_path}")
    print(f"{'='*60}")

if __name__ == "__main__":
    main()
