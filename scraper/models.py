"""
PCPartPicker Scraper - Data Models
====================================
Dataclass models for products, prices, and specs.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class Price:
    """A single vendor's price for a product."""
    vendor: str
    base_price: str
    final_price: str
    shipping: str
    availability: str
    buy_url: str


@dataclass  
class ProductListing:
    """
    Summary product data from a listing/search page.
    Contains basic specs visible in the table row.
    """
    name: str
    url: str                          # Relative URL like /product/fN88TW/...
    category: str                     # Category slug
    listing_price: str                # Price shown on listing page
    rating_count: str = ""            # Number of ratings "(406)"
    summary_specs: Dict[str, str] = field(default_factory=dict)
    
    @property
    def full_url(self) -> str:
        if self.url.startswith('http'):
            return self.url
        return f"https://pcpartpicker.com{self.url}"
    
    @property
    def product_id(self) -> str:
        """Extract the short product ID (e.g., 'fN88TW') from the URL."""
        parts = self.url.rstrip('/').split('/')
        # URL format: /product/{id}/{slug}
        for i, part in enumerate(parts):
            if part == 'product' and i + 1 < len(parts):
                return parts[i + 1]
        return self.url


@dataclass
class ProductDetail:
    """
    Full product data from an individual product page.
    Contains complete specs, multi-vendor pricing, and metadata.
    """
    name: str
    url: str
    category: str
    product_id: str
    specs: Dict[str, str] = field(default_factory=dict)
    prices: List[Price] = field(default_factory=list)
    image_urls: List[str] = field(default_factory=list)
    rating: str = ""
    
    @property
    def cheapest_price(self) -> Optional[Price]:
        """Return the cheapest price entry, or None if no prices."""
        if not self.prices:
            return None
        
        def parse_price(p: Price) -> float:
            try:
                return float(p.final_price.replace('$', '').replace(',', ''))
            except (ValueError, AttributeError):
                return float('inf')
        
        return min(self.prices, key=parse_price)
    
    def to_flat_dict(self) -> Dict[str, str]:
        """
        Flatten to a single dictionary for CSV/DataFrame storage.
        Specs become columns, cheapest price info is included.
        """
        row = {
            'name': self.name,
            'url': self.url,
            'product_id': self.product_id,
            'category': self.category,
            'rating': self.rating,
        }
        
        # Add all specs as columns
        for key, value in self.specs.items():
            row[f"spec_{key}"] = value
        
        # Add cheapest price info
        cheapest = self.cheapest_price
        if cheapest:
            row['cheapest_vendor'] = cheapest.vendor
            row['cheapest_price'] = cheapest.final_price
            row['cheapest_shipping'] = cheapest.shipping
            row['cheapest_availability'] = cheapest.availability
            row['cheapest_buy_url'] = cheapest.buy_url
        
        # Add all vendor prices as separate columns
        for i, price in enumerate(self.prices):
            row[f"vendor_{i}_name"] = price.vendor
            row[f"vendor_{i}_price"] = price.final_price
        
        return row
