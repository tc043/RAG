"""
PCPartPicker Scraper - Storage Module
=======================================
Saves and loads scraped data as CSV files and Polars DataFrames.
"""

import csv
import os
import json
import logging
from typing import List, Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

# Default data directory
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')


def ensure_data_dir(data_dir: str = None) -> str:
    """Create the data directory if it doesn't exist."""
    path = data_dir or DATA_DIR
    os.makedirs(path, exist_ok=True)
    return path


def save_to_csv(
    products: list, 
    category_slug: str, 
    data_dir: str = None,
    timestamp: bool = True,
) -> str:
    """
    Save a list of ProductDetail objects to a CSV file.
    
    Args:
        products: List of ProductDetail objects.
        category_slug: Category slug for the filename.
        data_dir: Directory to save to.
        timestamp: Whether to include a timestamp in the filename.
    
    Returns:
        Path to the saved CSV file.
    """
    data_path = ensure_data_dir(data_dir)
    
    # Convert to flat dicts
    rows = [p.to_flat_dict() for p in products]
    
    if not rows:
        logger.warning(f"No products to save for {category_slug}")
        return ""
    
    # Collect all unique columns across all rows
    all_columns = []
    seen = set()
    for row in rows:
        for key in row.keys():
            if key not in seen:
                all_columns.append(key)
                seen.add(key)
    
    # Build filename
    if timestamp:
        ts = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{category_slug}_{ts}.csv"
    else:
        filename = f"{category_slug}.csv"
    
    filepath = os.path.join(data_path, filename)
    
    with open(filepath, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=all_columns, extrasaction='ignore')
        writer.writeheader()
        for row in rows:
            writer.writerow(row)
    
    logger.info(f"Saved {len(rows)} products to {filepath}")
    return filepath


def save_to_json(
    products: list,
    category_slug: str,
    data_dir: str = None,
) -> str:
    """
    Save product details as JSON (preserves nested price data).
    
    Args:
        products: List of ProductDetail objects.
        category_slug: Category slug for the filename.
        data_dir: Directory to save to.
    
    Returns:
        Path to the saved JSON file.
    """
    data_path = ensure_data_dir(data_dir)
    filepath = os.path.join(data_path, f"{category_slug}.json")
    
    data = []
    for p in products:
        entry = {
            'name': p.name,
            'url': p.url,
            'product_id': p.product_id,
            'category': p.category,
            'rating': p.rating,
            'specs': p.specs,
            'prices': [
                {
                    'vendor': pr.vendor,
                    'base_price': pr.base_price,
                    'final_price': pr.final_price,
                    'shipping': pr.shipping,
                    'availability': pr.availability,
                    'buy_url': pr.buy_url,
                }
                for pr in p.prices
            ],
            'image_urls': p.image_urls,
        }
        data.append(entry)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    logger.info(f"Saved {len(data)} products to {filepath}")
    return filepath


def load_polars_dataframe(csv_path: str):
    """
    Load a CSV file into a Polars DataFrame.
    
    Args:
        csv_path: Path to the CSV file.
    
    Returns:
        A Polars DataFrame.
    """
    try:
        import polars as pl
        df = pl.read_csv(csv_path, infer_schema_length=10000)
        logger.info(f"Loaded Polars DataFrame: {df.shape[0]} rows, {df.shape[1]} columns")
        return df
    except ImportError:
        logger.error("Polars is not installed. Run: pip install polars")
        raise


def load_all_category_dataframes(data_dir: str = None) -> dict:
    """
    Load all CSV files in the data directory into a dict of Polars DataFrames.
    
    Returns:
        Dict mapping category slug to Polars DataFrame.
    """
    import polars as pl
    
    data_path = data_dir or DATA_DIR
    dataframes = {}
    
    if not os.path.exists(data_path):
        logger.warning(f"Data directory does not exist: {data_path}")
        return dataframes
    
    for filename in os.listdir(data_path):
        if filename.endswith('.csv'):
            # Extract category slug (before timestamp)
            slug = filename.split('_')[0]
            filepath = os.path.join(data_path, filename)
            try:
                df = pl.read_csv(filepath, infer_schema_length=10000)
                dataframes[slug] = df
                logger.info(f"Loaded {slug}: {df.shape}")
            except Exception as e:
                logger.warning(f"Failed to load {filename}: {e}")
    
    return dataframes
