"""
backend/seed_data.py - demonstration farmers and field assessments for
Shamba Shauri, covering all four supported crops and a spread of scenarios
(nutrient/drought ambiguity, an urgent fast-spreading disease, a
waterlogging root-rot case, and a farmer with more than one assessment on
file to demonstrate assessment history).

Password for every demo account: "demo123".
"""

from __future__ import annotations

from datetime import date, timedelta

from werkzeug.security import generate_password_hash

from .database import dump_symptoms, now_iso

DEMO_PASSWORD = "demo123"


def _d(days_ago: int) -> str:
    return (date.today() - timedelta(days=days_ago)).isoformat()


_FARMERS = [
    {
        "full_name": "Samuel Kiprono",
        "phone_number": "0712345601",
        "county": "Trans Nzoia",
        "assessments": [
            {
                "crop": "maize", "county": "Trans Nzoia", "soil_type": "loam",
                "soil_condition": "well_drained", "rainfall": "poor", "temperature_c": 24,
                "irrigation": "none", "fertilizer_applied": "none", "planting_date": _d(45),
                "symptoms": {"yellowing_leaves", "stunted_growth"},
                "notes": "Leaves started yellowing from the lower part of the plant about two weeks ago.",
            },
        ],
    },
    {
        "full_name": "Grace Wambui",
        "phone_number": "0712345602",
        "county": "Nyeri",
        "assessments": [
            {
                "crop": "tomatoes", "county": "Nyeri", "soil_type": "loam",
                "soil_condition": "well_drained", "rainfall": "excessive", "temperature_c": 17,
                "irrigation": "none", "fertilizer_applied": "basal_only", "planting_date": _d(50),
                "symptoms": {"rapid_leaf_collapse", "leaf_spots"},
                "notes": "Started as a few dark patches, now spreading to whole plants within days.",
            },
        ],
    },
    {
        "full_name": "Daniel Mutua",
        "phone_number": "0712345603",
        "county": "Nyandarua",
        "assessments": [
            {
                # Older assessment first, so it is seeded with an earlier timestamp.
                "crop": "beans", "county": "Nyandarua", "soil_type": "clay",
                "soil_condition": "waterlogged", "rainfall": "excessive", "temperature_c": 18,
                "irrigation": "none", "fertilizer_applied": "manure_only", "planting_date": _d(95),
                "symptoms": {"wilting", "root_discolouration", "stunted_growth"},
                "notes": "Heavy rains flooded part of the plot for about a week.",
            },
            {
                "crop": "potatoes", "county": "Nyandarua", "soil_type": "volcanic",
                "soil_condition": "well_drained", "rainfall": "good", "temperature_c": 16,
                "irrigation": "none", "fertilizer_applied": "both", "planting_date": _d(60),
                "symptoms": {"leaf_spots_watersoaked"},
                "notes": "Dark patches appeared after a week of cool, wet weather and seem to be spreading fast.",
            },
        ],
    },
]


def seed_if_empty(db) -> None:
    existing = db.execute("SELECT COUNT(*) AS n FROM farmers").fetchone()["n"]
    if existing:
        return

    password_hash = generate_password_hash(DEMO_PASSWORD)
    for farmer in _FARMERS:
        cur = db.execute(
            "INSERT INTO farmers (full_name, phone_number, county, password_hash, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (farmer["full_name"], farmer["phone_number"], farmer["county"], password_hash, now_iso()),
        )
        farmer_id = cur.lastrowid
        for a in farmer["assessments"]:
            db.execute(
                "INSERT INTO assessments (farmer_id, crop, county, soil_type, soil_condition, rainfall, "
                "temperature_c, irrigation, fertilizer_applied, planting_date, symptoms_json, notes, "
                "created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    farmer_id, a["crop"], a["county"], a["soil_type"], a["soil_condition"], a["rainfall"],
                    a["temperature_c"], a["irrigation"], a["fertilizer_applied"], a["planting_date"],
                    dump_symptoms(a["symptoms"]), a["notes"], now_iso(),
                ),
            )
    db.commit()
