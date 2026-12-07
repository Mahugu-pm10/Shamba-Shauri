"""
backend/engine/county_knowledge.py

A compact agro-ecological reference for a sample of Kenyan counties, used so
recommendations account for local conditions rather than assuming farming
practice is identical everywhere (e.g. irrigation is far more central to
advice in semi-arid Kitui than in high-rainfall Nyandarua). This is
intentionally a *sample*, not exhaustive - counties not listed get a clear,
honest fallback rather than a fabricated profile.
"""

from __future__ import annotations

COUNTY_NOTES = {
    "nairobi": {
        "zone": "Upper midland, peri-urban",
        "rainfall_pattern": "Bimodal, moderate (approx. 800-1050mm/year)",
        "notes": "Small-plot and peri-urban farming is common; market access is good, "
                 "but land and water for irrigation are often limited.",
    },
    "kiambu": {
        "zone": "Central highlands",
        "rainfall_pattern": "Bimodal, generally reliable (1000-1600mm/year)",
        "notes": "Favourable for maize, beans and vegetables; high humidity at altitude "
                 "raises fungal disease pressure in wet seasons.",
    },
    "nyeri": {
        "zone": "Central highlands",
        "rainfall_pattern": "Bimodal, generally reliable (900-1500mm/year)",
        "notes": "Good conditions for potatoes, beans and maize; cool, wet seasons raise "
                 "late blight risk in potatoes and tomatoes.",
    },
    "nyandarua": {
        "zone": "Central highlands, high altitude",
        "rainfall_pattern": "High and reliable, cool temperatures",
        "notes": "One of Kenya's leading potato-growing counties; the cool, wet climate "
                 "makes late blight a recurring risk - preventive fungicide timing matters.",
    },
    "murang'a": {
        "zone": "Central highlands",
        "rainfall_pattern": "Bimodal, generally reliable",
        "notes": "Mixed food-crop and horticulture farming; similar disease pressure "
                 "profile to Kiambu and Nyeri.",
    },
    "nakuru": {
        "zone": "Rift Valley highlands",
        "rainfall_pattern": "Bimodal, moderate to good, varies by sub-county altitude",
        "notes": "Large-scale and smallholder maize and potatoes are both common; "
                 "lower-altitude areas are drier and benefit more from irrigation.",
    },
    "uasin gishu": {
        "zone": "North Rift highlands",
        "rainfall_pattern": "Reliable, good for rain-fed agriculture",
        "notes": "A major large-scale maize-growing county with generally favourable, "
                 "reliable rainfall.",
    },
    "trans nzoia": {
        "zone": "North Rift highlands",
        "rainfall_pattern": "High and reliable",
        "notes": "One of Kenya's primary maize-growing counties; good rainfall reliability, "
                 "but this also means fungal leaf diseases need monitoring in wet years.",
    },
    "kakamega": {
        "zone": "Western highlands",
        "rainfall_pattern": "High, well-distributed",
        "notes": "High rainfall supports maize and beans well, but also favours Striga "
                 "weed and fungal disease pressure; Striga is a particularly significant "
                 "challenge for maize in parts of Western Kenya.",
    },
    "bungoma": {
        "zone": "Western highlands",
        "rainfall_pattern": "High, well-distributed",
        "notes": "Strong maize-growing region; similar Striga and fungal disease "
                 "considerations to neighbouring Kakamega.",
    },
    "kisumu": {
        "zone": "Lake basin, lower altitude",
        "rainfall_pattern": "Bimodal, warmer and more humid",
        "notes": "Warmer, humid conditions raise bacterial wilt risk in tomatoes and "
                 "potatoes; heat-tolerant practices matter more here than in the highlands.",
    },
    "kitui": {
        "zone": "Eastern semi-arid (ASAL)",
        "rainfall_pattern": "Low and unreliable (often below 700mm/year)",
        "notes": "Rain-fed maize is risky; drought-tolerant varieties, water harvesting "
                 "and supplemental irrigation matter more here than almost anywhere else "
                 "on this list. Beans often perform more reliably than maize.",
    },
    "machakos": {
        "zone": "Eastern semi-arid (ASAL)",
        "rainfall_pattern": "Low and unreliable",
        "notes": "Similar drought exposure to Kitui; water conservation (terracing, "
                 "mulching, water pans) is often more decisive than input choice.",
    },
    "makueni": {
        "zone": "Eastern semi-arid (ASAL)",
        "rainfall_pattern": "Low and unreliable",
        "notes": "Drought-tolerant crop choice and water harvesting are priorities; "
                 "maize should generally be an early-maturing variety if grown at all.",
    },
    "meru": {
        "zone": "Eastern slopes of Mt Kenya, highland to midland",
        "rainfall_pattern": "Bimodal, generally good at higher altitudes",
        "notes": "Good for potatoes, beans and maize at higher elevations; lower, drier "
                 "zones of the county behave more like semi-arid conditions.",
    },
    "embu": {
        "zone": "Eastern slopes of Mt Kenya",
        "rainfall_pattern": "Bimodal, moderate to good at higher altitude",
        "notes": "Similar profile to Meru; altitude within the county matters a lot for "
                 "which crops and disease pressures are most relevant.",
    },
    "kajiado": {
        "zone": "Southern rangelands, semi-arid",
        "rainfall_pattern": "Low and unreliable",
        "notes": "Crop farming is marginal without irrigation; where attempted, "
                 "drought-tolerant varieties and water-efficient practices are essential.",
    },
    "narok": {
        "zone": "Southern Rift Valley, mixed altitude",
        "rainfall_pattern": "Moderate, varies significantly with altitude",
        "notes": "Large-scale wheat and maize farming in higher-rainfall areas; drier "
                 "zones behave more like semi-arid rangeland.",
    },
    "bomet": {
        "zone": "South Rift highlands",
        "rainfall_pattern": "High and reliable",
        "notes": "Favourable for maize and beans; high humidity raises fungal disease "
                 "pressure similarly to other high-rainfall highland counties.",
    },
    "kericho": {
        "zone": "South Rift highlands",
        "rainfall_pattern": "High and reliable",
        "notes": "Best known for tea, but food-crop plots benefit from reliable rainfall; "
                 "watch for fungal pressure in the wettest months.",
    },
    "taita taveta": {
        "zone": "Coastal hinterland, mixed altitude",
        "rainfall_pattern": "Low to moderate, unreliable in lower areas",
        "notes": "Irrigation from local water sources is important in the drier lowland "
                 "parts of the county; higher areas (e.g. around the Taita Hills) are "
                 "more favourable for rain-fed cropping.",
    },
}


def lookup(county: str) -> dict | None:
    if not county:
        return None
    return COUNTY_NOTES.get(county.strip().lower())
