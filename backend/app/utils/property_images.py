"""
Curated property photography catalog for Apna Ghar Mitra.
Provides appropriate high-resolution architectural photography based on configuration,
property type, and locality, with multiple views (Exterior, Living Room, Master Bedroom, Kitchen)
and clean offline SVG fallbacks.
"""
from typing import List, Dict

CURATED_TYPE_IMAGES: Dict[str, List[str]] = {
    "1BHK": [
        "https://images.unsplash.com/photo-1522708323590-d24dbb6b0267?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1598928506311-c55ded91a20c?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1556912173-3bb406ef7e77?auto=format&fit=crop&w=1000&q=80",
    ],
    "2BHK": [
        "https://images.unsplash.com/photo-1502672260266-1c1ef2d93688?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1616594039964-ae9021a400a0?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1560185127-6ed189bf02f4?auto=format&fit=crop&w=1000&q=80",
    ],
    "3BHK": [
        "https://images.unsplash.com/photo-1600585154340-be6161a56a0c?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1616046229478-9901c5536a45?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1600566753376-12c8ab7fb75b?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1556911220-e15b29be8c8f?auto=format&fit=crop&w=1000&q=80",
    ],
    "4BHK": [
        "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1600607687920-4e2a09cf159d?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1618221195710-dd6b41faaea6?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1512917774080-9991f1c4c750?auto=format&fit=crop&w=1000&q=80",
    ],
    "Villa": [
        "https://images.unsplash.com/photo-1580587771525-78b9dba3b914?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1613977257363-707ba9348227?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1600585154526-990dced4db0d?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1518780664697-55e3ad937233?auto=format&fit=crop&w=1000&q=80",
    ],
    "Plot": [
        "https://images.unsplash.com/photo-1500382017468-9049fed747ef?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1500076656116-558758c991c1?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1592595896551-12b371d546d5?auto=format&fit=crop&w=1000&q=80",
    ],
    "Commercial": [
        "https://images.unsplash.com/photo-1497366216548-37526070297c?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1497366811353-6870744d04b2?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=1000&q=80",
    ],
    "Penthouse": [
        "https://images.unsplash.com/photo-1600596542815-ffad4c1539a9?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1600607687939-ce8a6c25118c?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1618221195710-dd6b41faaea6?auto=format&fit=crop&w=1000&q=80",
    ],
    "Under construction": [
        "https://images.unsplash.com/photo-1541888946425-d0fbb186c5f7?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1503387762-592deb58ef4e?auto=format&fit=crop&w=1000&q=80",
        "https://images.unsplash.com/photo-1590381105924-c72589b9ef3f?auto=format&fit=crop&w=1000&q=80",
    ],
}

# Distinct gallery variations so different properties don't show the exact same photos
VARIATION_OFFSETS: List[int] = [0, 1, 2, 3]


def get_curated_images_for_property(
    configuration: str,
    property_type: str,
    title: str,
    property_id: int = 1,
) -> List[str]:
    """Return multiple distinct curated photos based on property type, configuration, and title."""
    lower_title = title.lower()
    
    if "under construction" in lower_title or "construction" in lower_title or "sold demo" in lower_title:
        base_pool = CURATED_TYPE_IMAGES["Under construction"]
    elif "penthouse" in lower_title:
        base_pool = CURATED_TYPE_IMAGES["Penthouse"]
    elif property_type == "Villa" or "villa" in lower_title:
        base_pool = CURATED_TYPE_IMAGES["Villa"]
    elif property_type == "Plot" or configuration == "Plot" or "plot" in lower_title:
        base_pool = CURATED_TYPE_IMAGES["Plot"]
    elif property_type == "Commercial" or configuration == "Commercial" or "commercial" in lower_title:
        base_pool = CURATED_TYPE_IMAGES["Commercial"]
    elif configuration in CURATED_TYPE_IMAGES:
        base_pool = CURATED_TYPE_IMAGES[configuration]
    elif "4bhk" in lower_title:
        base_pool = CURATED_TYPE_IMAGES["4BHK"]
    elif "3bhk" in lower_title:
        base_pool = CURATED_TYPE_IMAGES["3BHK"]
    elif "1bhk" in lower_title:
        base_pool = CURATED_TYPE_IMAGES["1BHK"]
    else:
        base_pool = CURATED_TYPE_IMAGES["2BHK"]

    # Rotate the order by property_id so neighboring cards display distinct cover photos
    offset = property_id % len(base_pool)
    rotated = base_pool[offset:] + base_pool[:offset]
    return rotated
