"""Feature definitions for the AI Business Visual Studio (fields + prompt builders)."""
from __future__ import annotations

SQ, LAND, PORT = ("Square", "1024x1024"), ("Landscape", "1536x1024"), ("Portrait", "1024x1536")


def _o(label: str, v) -> str:
    return f"{label}: {str(v).strip()}. " if v and str(v).strip() else ""


# field tuple: (key, label, kind, options/placeholder, required)
FEATURES = [
    {
        "id": "visual", "title": "🏪 Business Visualization",
        "blurb": "See your proposed business — interiors, storefront, counters and ambience.",
        "sizes": [LAND, SQ, PORT], "reference": False,
        "disclaimer": "Visual concept only — not an architectural design or cost estimate.",
        "fields": [
            ("name", "Business name", "text", "Spice Route Burgers", True),
            ("category", "Business category", "text", "Fast food", True),
            ("location", "Business location", "text", "Coimbatore", False),
            ("budget", "Total investment budget (₹)", "text", "500000", False),
            ("area", "Shop area (sq ft)", "text", "500", False),
            ("view", "Concept", "select", ["Complete shop interior", "Exterior storefront", "Reception and customer seating",
                                          "Food counter and kitchen area", "Product display", "Overall brand ambience"], False),
            ("style", "Interior / exterior design style", "text", "Modern industrial", False),
            ("colors", "Preferred colors", "text", "Red, black, warm wood", False),
            ("customers", "Target customers", "text", "College students, families", False),
            ("equipment", "Furniture, equipment, layout", "area", "", False),
            ("extra", "Additional design instructions", "area", "", False),
        ],
        "prompt": lambda v: (
            f"Photorealistic architectural visualization of a {v.get('view') or 'complete shop interior'} for \"{v['name']}\", "
            f"a {v['category']} business{(' in ' + v['location'] + ', India') if v.get('location') else ''}. "
            + _o("Shop size", v.get("area") and f"{v['area']} square feet, sized realistically")
            + _o("Budget level", v.get("budget") and f"₹{v['budget']} total investment — finishes must look achievable at this budget")
            + _o("Style", v.get("style")) + _o("Color palette", v.get("colors")) + _o("Designed for", v.get("customers"))
            + _o("Must include", v.get("equipment")) + _o("Notes", v.get("extra"))
            + "Natural lighting, wide-angle eye-level shot, believable small-business scale. Signage may show only the business name, spelled exactly."
        ),
    },
    {
        "id": "logo", "title": "✒️ Logo Generator", "blurb": "Clean brand marks for your business.",
        "sizes": [SQ], "reference": False, "disclaimer": "Concept only — check trademark availability before use.",
        "fields": [
            ("name", "Business name", "text", "", True),
            ("category", "Business category", "text", "", True),
            ("tagline", "Tagline (optional)", "text", "", False),
            ("style", "Logo style", "select", ["Minimal", "Modern", "Vintage / badge", "Playful", "Luxury", "Hand-drawn", "Mascot"], False),
            ("colors", "Preferred colors", "text", "", False),
            ("symbol", "Symbol / icon preference", "text", "Leaf, flame, chef hat…", False),
            ("type", "Typography preference", "text", "Bold sans-serif", False),
            ("extra", "Additional instructions", "area", "", False),
        ],
        "prompt": lambda v: (
            f"Professional vector-style logo for \"{v['name']}\", a {v['category']} business. Text in the logo must read exactly \"{v['name']}\""
            + (f" with tagline exactly \"{v['tagline']}\"" if v.get("tagline") else "") + ". "
            + _o("Style", v.get("style")) + _o("Colors", v.get("colors")) + _o("Symbol", v.get("symbol"))
            + _o("Typography", v.get("type")) + _o("Notes", v.get("extra"))
            + "Flat design, centered on a plain white background, crisp edges, no mockup, no extra text."
        ),
    },
    {
        "id": "poster", "title": "📣 Poster & Promotion", "blurb": "Posters with your exact text stamped on by Python (Pillow).",
        "sizes": [SQ, PORT, LAND], "reference": True,
        "disclaimer": "Text is added exactly as you typed it — no discounts, prices or phone numbers are invented.",
        "fields": [
            ("name", "Business name", "text", "", True),
            ("type", "Business type", "text", "", True),
            ("title", "Promotion title", "text", "Grand Opening", True),
            ("offer", "Offer details (leave blank if none)", "text", "", False),
            ("product", "Product / service details", "text", "", False),
            ("contact", "Contact details (optional)", "text", "", False),
            ("language", "Language", "select", ["English", "Tamil", "Bilingual (English + Tamil)"], False),
            ("format", "Poster format", "select", ["Instagram post", "Instagram story", "WhatsApp poster", "Flyer", "Banner"], False),
            ("theme", "Colors and design theme", "text", "", False),
        ],
        "overlay": lambda v: (v["title"], [x for x in [v.get("name"), v.get("offer"), v.get("product"), v.get("contact")] if x and x.strip()]),
        "prompt": lambda v: (
            f"Eye-catching promotional poster background for a {v['type']} business, {v.get('format') or 'Instagram post'} composition. "
            f"Show appealing imagery of: {v.get('product') or v['type']}. " + _o("Theme and colors", v.get("theme"))
            + "Leave a clean, uncluttered area in the lower third for text. ABSOLUTELY NO text, letters, numbers, prices or logos in the image."
        ),
    },
    {
        "id": "interior", "title": "🛋️ Shop Interior Designer", "blurb": "Interior concepts sized to your space and budget.",
        "sizes": [LAND, SQ], "reference": True, "disclaimer": "Not a certified floor plan or guaranteed construction cost.",
        "fields": [
            ("category", "Business category", "text", "", True),
            ("area", "Shop size (sq ft or dimensions)", "text", "", True),
            ("budget", "Available budget (₹)", "text", "", False),
            ("style", "Interior style", "text", "Scandinavian, rustic, neon…", False),
            ("surfaces", "Wall, floor, ceiling preferences", "text", "", False),
            ("lighting", "Lighting preferences", "text", "", False),
            ("furniture", "Furniture and equipment", "text", "", False),
            ("seats", "Number of tables / seats", "text", "", False),
            ("storage", "Kitchen, counter, storage", "text", "", False),
            ("extra", "Additional instructions", "area", "", False),
        ],
        "prompt": lambda v: (
            f"Photorealistic interior design render of a {v['category']} shop, {v['area']}. "
            + _o("Budget", v.get("budget") and f"₹{v['budget']} — realistic finishes for this budget")
            + _o("Style", v.get("style")) + _o("Walls/floor/ceiling", v.get("surfaces")) + _o("Lighting", v.get("lighting"))
            + _o("Furniture & equipment", v.get("furniture")) + _o("Seating", v.get("seats"))
            + _o("Kitchen/counter/storage", v.get("storage")) + _o("Notes", v.get("extra"))
            + "Wide-angle, eye-level, realistic proportions for the stated size, no people, no text."
        ),
    },
    {
        "id": "menu", "title": "🍔 Menu Image Generator", "blurb": "Dish photos, with optional exact name & price label.",
        "sizes": [SQ, LAND, PORT], "reference": True, "disclaimer": "Illustrative food image — the actual dish may look different.",
        "fields": [
            ("restaurant", "Restaurant name", "text", "", False),
            ("cuisine", "Cuisine type", "text", "", False),
            ("item", "Food item name", "text", "Paneer tikka burger", True),
            ("desc", "Food description", "area", "", False),
            ("price", "Price (optional, shown exactly)", "text", "₹149", False),
            ("category", "Menu category", "select", ["Burgers", "Pizza", "Sandwiches", "Fried rice", "Noodles", "Desserts", "Beverages", "Starters", "Main course", "Custom"], False),
            ("presentation", "Presentation style", "select", ["Studio hero shot", "Top-down flat lay", "Rustic table", "Menu card concept"], False),
            ("plating", "Background and plating", "text", "", False),
            ("label", "Stamp name & price on image?", "select", ["No", "Yes"], False),
        ],
        "overlay": lambda v: (v["item"], [x for x in [v.get("price"), v.get("restaurant")] if x and x.strip()]) if v.get("label") == "Yes" else None,
        "prompt": lambda v: (
            f"Professional food photography of {v['item']}" + (f", {v['cuisine']} cuisine" if v.get("cuisine") else "")
            + (f" ({v['category']})" if v.get("category") else "") + ". "
            + _o("Description", v.get("desc")) + _o("Style", v.get("presentation")) + _o("Background and plating", v.get("plating"))
            + "Appetizing, sharp focus, soft natural light, shallow depth of field. No text or logos in the image."
        ),
    },
    {
        "id": "packaging", "title": "📦 Product & Packaging Designer", "blurb": "Boxes, cups, bags, labels, uniforms and merch concepts.",
        "sizes": [SQ, LAND], "reference": True, "disclaimer": "Visual concept — not a production-ready print file.",
        "fields": [
            ("product", "Product name", "text", "", True),
            ("category", "Product category", "text", "", False),
            ("brand", "Brand name", "text", "", True),
            ("packaging", "Packaging type", "select", ["Takeaway box", "Coffee cup", "Paper bag", "Product label", "Pouch", "Bottle",
                                                       "Staff uniform", "Merchandise (t-shirt, cap)", "Full brand identity set"], False),
            ("colors", "Preferred colors", "text", "", False),
            ("customers", "Target customers", "text", "", False),
            ("style", "Design style", "text", "", False),
            ("dims", "Dimensions (optional)", "text", "", False),
            ("extra", "Additional instructions", "area", "", False),
        ],
        "prompt": lambda v: (
            f"Photorealistic product packaging mockup: {v.get('packaging') or 'takeaway box'} for \"{v['product']}\""
            + (f" ({v['category']})" if v.get("category") else "") + f" by brand \"{v['brand']}\". "
            + f"Any brand text must read exactly \"{v['brand']}\". "
            + _o("Colors", v.get("colors")) + _o("Target customers", v.get("customers")) + _o("Design style", v.get("style"))
            + _o("Dimensions", v.get("dims")) + _o("Notes", v.get("extra"))
            + "Studio lighting, clean neutral background, high detail."
        ),
    },
]


def missing_required(feature: dict, values: dict) -> list[str]:
    return [f[1] for f in feature["fields"] if f[4] and not str(values.get(f[0], "")).strip()]
