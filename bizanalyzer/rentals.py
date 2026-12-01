"""Commercial rental search helpers: site directory, search queries, verified search links."""
from __future__ import annotations

from urllib.parse import quote, quote_plus

RENTAL_SITES = [
    {"name": "99acres", "domain": "99acres.com", "url": "https://www.99acres.com/",
     "desc": "Search commercial properties, shops, and rental listings."},
    {"name": "Magicbricks", "domain": "magicbricks.com", "url": "https://www.magicbricks.com/",
     "desc": "Explore commercial property rentals and shop listings."},
    {"name": "NoBroker", "domain": "nobroker.in", "url": "https://www.nobroker.in/",
     "desc": "Explore property rental listings, subject to available commercial inventory."},
    {"name": "Justdial", "domain": "justdial.com", "url": "https://www.justdial.com/",
     "desc": "Find local commercial property dealers, brokers, and rental contacts."},
    {"name": "Housing.com", "domain": "housing.com", "url": "https://housing.com/",
     "desc": "Search available properties, subject to the commercial rental listings supported by the website."},
]

BUSINESS_TYPES = ["Fast food", "Restaurant", "Bakery", "Cafe", "Retail shop", "Supermarket", "Salon", "Office", "Custom business"]
PROPERTY_TYPES = ["Commercial shop", "Restaurant space", "Food outlet", "Kiosk", "Office", "Commercial space"]


def validate(city: str, business: str, min_rent: int, max_rent: int) -> str | None:
    if len(city.strip()) < 2:
        return "Enter a city."
    if not business.strip():
        return "Enter a business type."
    if max_rent <= 0:
        return "Enter a maximum monthly rent."
    if min_rent < 0:
        return "Minimum rent can't be negative."
    if min_rent > max_rent:
        return "Minimum rent must be less than maximum rent."
    return None


def inr(n: int) -> str:
    """Indian digit grouping, e.g. 2500000 -> ₹25,00,000."""
    s = str(int(n))
    if len(s) <= 3:
        return "₹" + s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return "₹" + ",".join(parts) + "," + tail


def search_queries(city: str, locality: str, business: str, prop: str, max_rent: int, size: str) -> list[str]:
    place = ", ".join(x for x in [locality.strip(), city.strip()] if x)
    q = [
        f"{prop} for rent in {place}",
        f"Commercial shop for rent in {place} under {inr(max_rent)} per month",
        f"{business} space for rent in {place}",
    ]
    if size.strip():
        q.append(f"Commercial property {size.strip()} sq ft for rent in {place}")
    if any(k in business.lower() for k in ("food", "restaurant", "cafe", "bakery")):
        q.append(f"Food outlet with kitchen facility for rent in {place}")
    return q


def site_search_url(domain: str, query: str) -> str:
    """Google search restricted to one rental site — a stable, verified URL format."""
    return "https://www.google.com/search?q=" + quote_plus(f"site:{domain} {query}")


def maps_url(city: str, locality: str) -> str:
    place = ", ".join(x for x in [locality.strip(), city.strip()] if x)
    return "https://www.google.com/maps/search/" + quote(f"commercial shop for rent {place}")
