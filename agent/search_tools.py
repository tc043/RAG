import polars as pl
import os
import logging
from typing import List, Dict, Optional, Any

# Root data directory
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data')

logger = logging.getLogger('agent_search')

def load_latest_csv(category_slug: str) -> Optional[pl.DataFrame]:
    """Load the most recent CSV for a given category."""
    if not os.path.exists(DATA_DIR):
        logger.warning(f"Data directory {DATA_DIR} does not exist.")
        return None
    
    files = [f for f in os.listdir(DATA_DIR) if f.startswith(category_slug) and f.endswith('.csv')]
    if not files:
        logger.warning(f"No CSV files found for category {category_slug}.")
        return None
    
    # Sort by timestamp (alphabetical sort works for YYYYMMDD_HHMMSS format)
    latest_file = sorted(files, reverse=True)[0]
    filepath = os.path.join(DATA_DIR, latest_file)
    
    try:
        df = pl.read_csv(filepath, infer_schema_length=None)
        logger.info(f"Loaded {latest_file}: {df.shape}")
        return df
    except Exception as e:
        logger.error(f"Failed to load {latest_file}: {e}")
        return None

def search_parts(category: str, filters: Dict[str, Any] = None, top_n: int = 5) -> List[Dict]:
    """Search for parts in a category with optional filters."""
    df = load_latest_csv(category)
    if df is None:
        return []
    
    # Apply filters
    filtered_df = df
    if filters:
        for col, val in filters.items():
            if col in filtered_df.columns:
                if isinstance(val, (int, float)):
                    # Exact numeric match
                    filtered_df = filtered_df.filter(pl.col(col) == val)
                elif isinstance(val, str):
                    # Contains string match (case-insensitive)
                    filtered_df = filtered_df.filter(pl.col(col).str.contains(f"(?i){val}"))
    
        # Handle price filtering (cheapest_price is in '$239.00' format in the original scraper)
    if 'cheapest_price' in filtered_df.columns:
        filtered_df = filtered_df.with_columns([
            pl.col('cheapest_price').str.replace(r'\$', '').str.replace(',', '').str.replace(r'\+', '').cast(pl.Float64, strict=False).alias('price_num')
        ])
        # Filter out null prices and sort by price ascending
        filtered_df = filtered_df.filter(pl.col('price_num').is_not_null()).sort('price_num')
    
    # Return top N as list of dicts
    return filtered_df.head(top_n).to_dicts()

def get_part_by_name(category: str, name: str) -> Optional[Dict]:
    """Get a specific part by name."""
    df = load_latest_csv(category)
    if df is None:
        return None
        
    result = df.filter(pl.col('name').str.contains(f"(?i){name}")).head(1).to_dicts()
    return result[0] if result else None
