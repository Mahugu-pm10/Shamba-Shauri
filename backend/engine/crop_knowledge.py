"""
backend/engine/crop_knowledge.py

Static agronomic reference data for the four supported crops: maize, beans,
tomatoes and potatoes. This is the "textbook knowledge" half of the expert
system - typical maturity windows, growth-stage names, and the symptom
checklist each crop's assessment form offers. The diagnostic *rules* that
reason over this data live in diagnosis.py.

Maturity windows are deliberately given as a realistic range (most varieties
grown in Kenya fall within these), not a single number, because variety
choice shifts the real figure - the UI and language always calls this an
estimate.
"""

from __future__ import annotations

from datetime import date, timedelta

CROPS = ("maize", "beans", "tomatoes", "potatoes")

CROP_LABELS = {
    "maize": "Maize",
    "beans": "Beans",
    "tomatoes": "Tomatoes",
    "potatoes": "Potatoes",
}

# (min_days, max_days) from planting (or transplanting, for tomatoes) to harvest maturity.
MATURITY_DAYS = {
    "maize": (90, 150),
    "beans": (60, 90),
    "tomatoes": (70, 90),
    "potatoes": (90, 120),
}

# Growth-stage names by fraction of the maturity window elapsed, per crop,
# using the names farmers and extension officers actually use rather than
# generic "stage 1/2/3" labels.
GROWTH_STAGES = {
    "maize": [
        (0.00, 0.12, "Germination and emergence"),
        (0.12, 0.35, "Vegetative growth (knee-high to pre-tasseling)"),
        (0.35, 0.55, "Tasseling and silking"),
        (0.55, 0.85, "Grain filling / cob development"),
        (0.85, 1.05, "Maturation and dry-down"),
        (1.05, 999, "Past expected maturity - ready or overdue for harvest"),
    ],
    "beans": [
        (0.00, 0.15, "Germination and emergence"),
        (0.15, 0.40, "Vegetative growth"),
        (0.40, 0.60, "Flowering"),
        (0.60, 0.90, "Pod filling"),
        (0.90, 1.05, "Maturation (pods drying)"),
        (1.05, 999, "Past expected maturity - ready or overdue for harvest"),
    ],
    "tomatoes": [
        (0.00, 0.15, "Establishment after transplanting"),
        (0.15, 0.45, "Vegetative growth"),
        (0.45, 0.65, "Flowering"),
        (0.65, 0.95, "Fruit set and development"),
        (0.95, 1.10, "Ripening"),
        (1.10, 999, "Past first-harvest window - continue successive picking"),
    ],
    "potatoes": [
        (0.00, 0.15, "Sprouting and emergence"),
        (0.15, 0.40, "Vegetative growth"),
        (0.40, 0.55, "Tuber initiation"),
        (0.55, 0.90, "Tuber bulking"),
        (0.90, 1.05, "Maturation (haulm die-back)"),
        (1.05, 999, "Past expected maturity - ready or overdue for harvest"),
    ],
}

# Symptom checklist offered on the assessment form for each crop. Keys are
# stable identifiers used by diagnosis.py; labels are the farmer-facing text.
SYMPTOM_OPTIONS = {
    "maize": [
        ("yellowing_leaves", "Yellowing leaves"),
        ("yellowing_streaks", "Yellow/white streaks running along the leaf veins"),
        ("purple_reddish_leaves", "Purple or reddish leaf discolouration"),
        ("stunted_growth", "Stunted / slow growth"),
        ("wilting", "Wilting"),
        ("leaf_spots", "Spots or lesions on leaves"),
        ("holes_or_chewing", "Holes in leaves, chewed edges, or damage inside the whorl"),
        ("visible_insects", "Visible insects or caterpillars"),
        ("poor_germination", "Poor or patchy germination"),
        ("lodging", "Plants falling over (lodging)"),
        ("striga_present", "Purple-flowered weed (striga/witchweed) growing among the maize"),
        ("poor_cob_formation", "Poor cob formation or few kernels"),
    ],
    "beans": [
        ("yellowing_leaves", "Yellowing leaves"),
        ("leaf_spots", "Reddish-brown or angular spots on leaves"),
        ("wilting", "Wilting"),
        ("stunted_growth", "Stunted / slow growth"),
        ("holes_or_chewing", "Holes in leaves or chewed edges"),
        ("visible_insects", "Visible insects (aphids, flies)"),
        ("curling_leaves", "Leaves curling or distorted"),
        ("pod_spots", "Dark sunken spots on pods"),
        ("poor_germination", "Poor or patchy germination"),
        ("root_discolouration", "Roots look dark, soft or rotten when checked"),
    ],
    "tomatoes": [
        ("leaf_spots", "Spots or lesions on leaves"),
        ("rapid_leaf_collapse", "Leaves/stems collapsing or blackening rapidly"),
        ("wilting_green", "Wilting while leaves are still green"),
        ("wilting_yellowing", "Wilting together with yellowing or drying leaves"),
        ("holes_or_tunnels", "Holes, tunnels or mines in leaves or fruit"),
        ("visible_insects", "Visible insects (whiteflies, moths, aphids)"),
        ("blossom_end_rot", "Sunken dark/black patch at the bottom (blossom end) of fruit"),
        ("fruit_cracking", "Fruit cracking"),
        ("curling_leaves", "Leaves curling or yellowing between veins"),
        ("stunted_growth", "Stunted / slow growth"),
    ],
    "potatoes": [
        ("leaf_spots_watersoaked", "Dark, water-soaked spots on leaves that are spreading fast"),
        ("leaf_spots_dry", "Dry, concentric-ringed brown spots on leaves"),
        ("wilting", "Wilting"),
        ("stunted_growth", "Stunted / slow growth"),
        ("tuber_tunnels", "Tunnels or holes in tubers"),
        ("tuber_rough_patches", "Rough, corky patches on tuber skin"),
        ("tuber_soft_rot", "Soft, foul-smelling rot in tubers"),
        ("poor_tuber_formation", "Few or small tubers at harvest check"),
        ("visible_insects", "Visible insects or moths"),
        ("poor_germination", "Poor or patchy emergence"),
    ],
}

SOIL_TYPES = [
    ("loam", "Loam (balanced, crumbly soil)"),
    ("clay", "Clay (heavy, sticky when wet)"),
    ("sandy", "Sandy (loose, drains very fast)"),
    ("sandy_loam", "Sandy loam"),
    ("volcanic", "Volcanic / red volcanic soil"),
    ("black_cotton", "Black cotton soil"),
    ("unsure", "Not sure"),
]

SOIL_CONDITIONS = [
    ("well_drained", "Well-drained / normal"),
    ("waterlogged", "Waterlogged / poorly drained"),
    ("dry_cracked", "Dry and cracked"),
    ("eroded", "Visibly eroded or shallow"),
]

RAINFALL_LEVELS = [
    ("poor", "Poor - little or no rain recently"),
    ("moderate", "Moderate - some rain, not excessive"),
    ("good", "Good - regular, adequate rain"),
    ("excessive", "Excessive - heavy, prolonged rain or flooding"),
]

IRRIGATION_OPTIONS = [
    ("none", "None - rain-fed only"),
    ("drip", "Drip irrigation"),
    ("sprinkler", "Sprinkler irrigation"),
    ("furrow", "Furrow / flood irrigation"),
    ("watering_can", "Manual watering can / bucket"),
]

FERTILIZER_OPTIONS = [
    ("none", "None applied"),
    ("basal_only", "Basal (planting) fertiliser only"),
    ("topdress_only", "Top-dressing only"),
    ("both", "Both basal and top-dressing applied"),
    ("manure_only", "Organic manure/compost only"),
    ("unsure", "Not sure"),
]


def growth_stage(crop: str, days_since_planting: int) -> str:
    lo, hi = MATURITY_DAYS[crop]
    mid = (lo + hi) / 2
    fraction = days_since_planting / mid if mid else 0
    for start, end, label in GROWTH_STAGES[crop]:
        if start <= fraction < end:
            return label
    return GROWTH_STAGES[crop][-1][2]


def harvest_window(crop: str, planting_date: date) -> dict:
    lo, hi = MATURITY_DAYS[crop]
    today = date.today()
    days_since = (today - planting_date).days
    earliest = planting_date + timedelta(days=lo)
    latest = planting_date + timedelta(days=hi)
    return {
        "days_since_planting": days_since,
        "earliest_harvest": earliest.isoformat(),
        "latest_harvest": latest.isoformat(),
        "growth_stage": growth_stage(crop, days_since),
        "is_overdue": today > latest,
        "is_within_window": earliest <= today <= latest,
    }
