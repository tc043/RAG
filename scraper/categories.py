"""
PCPartPicker Scraper - Category Definitions
=============================================
Defines the 8 core hardware categories and their column mappings.
"""

from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class Category:
    """Represents a PCPartPicker product category."""
    name: str
    slug: str
    url_path: str
    # Maps column index (from listing page td__spec--N) to a human-readable name
    listing_columns: List[str] = field(default_factory=list)
    
    @property
    def listing_url(self) -> str:
        return f"https://pcpartpicker.com/products/{self.url_path}/"
    
    def listing_page_url(self, page: int) -> str:
        if page == 1:
            return self.listing_url
        # Modern PCPartPicker uses #page=N for AJAX pagination links
        return f"{self.listing_url}#page={page}"


# ─── The 8 Core Categories ───────────────────────────────────────

CATEGORIES: Dict[str, Category] = {
    "cpu": Category(
        name="CPU",
        slug="cpu",
        url_path="cpu",
        listing_columns=[
            "Core Count", "Performance Core Clock", 
            "Performance Core Boost Clock", "Microarchitecture", 
            "TDP", "Integrated Graphics"
        ]
    ),
    "cpu-cooler": Category(
        name="CPU Cooler",
        slug="cpu-cooler",
        url_path="cpu-cooler",
        listing_columns=[
            "Fan RPM", "Noise Level", "Color", "Height"
        ]
    ),
    "motherboard": Category(
        name="Motherboard",
        slug="motherboard",
        url_path="motherboard",
        listing_columns=[
            "Socket", "Form Factor", "Max Memory",
            "Memory Slots", "Color"
        ]
    ),
    "memory": Category(
        name="Memory",
        slug="memory",
        url_path="memory",
        listing_columns=[
            "Speed", "Type", "Modules", 
            "Price / GB", "Color", "CAS Latency"
        ]
    ),
    "storage": Category(
        name="Storage",
        slug="storage",
        url_path="internal-hard-drive",
        listing_columns=[
            "Capacity", "Price / GB", "Type", 
            "Cache", "Form Factor", "Interface"
        ]
    ),
    "video-card": Category(
        name="Video Card",
        slug="video-card",
        url_path="video-card",
        listing_columns=[
            "Chipset", "Memory", "Core Clock",
            "Boost Clock", "Color", "Length"
        ]
    ),
    "power-supply": Category(
        name="Power Supply",
        slug="power-supply",
        url_path="power-supply",
        listing_columns=[
            "Type", "Efficiency Rating", "Wattage",
            "Modular", "Color"
        ]
    ),
    "case": Category(
        name="Case",
        slug="case",
        url_path="case",
        listing_columns=[
            "Type", "Color", "Power Supply",
            "Side Panel", "External 5.25\" Bays", "Internal 3.5\" Bays"
        ]
    ),
}


def get_category(slug: str) -> Category:
    """Get a category by its slug. Raises KeyError if not found."""
    if slug not in CATEGORIES:
        available = ", ".join(CATEGORIES.keys())
        raise KeyError(f"Unknown category '{slug}'. Available: {available}")
    return CATEGORIES[slug]


def all_category_slugs() -> List[str]:
    """Return all category slugs."""
    return list(CATEGORIES.keys())
