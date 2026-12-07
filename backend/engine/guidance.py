"""
backend/engine/guidance.py

Proactive agronomic guidance - soil preparation, irrigation, fertiliser and
harvesting advice - as distinct from diagnosis.py's reactive symptom
analysis. A farmer with no symptoms at all still benefits from knowing
whether their soil/irrigation/fertiliser combination suits their crop.
"""

from __future__ import annotations

from . import crop_knowledge

_SOIL_FIT = {
    "maize": {"loam": "excellent", "volcanic": "excellent", "sandy_loam": "good",
              "clay": "fair", "sandy": "fair", "black_cotton": "fair"},
    "beans": {"loam": "excellent", "sandy_loam": "good", "volcanic": "good",
              "clay": "fair", "sandy": "fair", "black_cotton": "poor"},
    "tomatoes": {"loam": "excellent", "sandy_loam": "excellent", "volcanic": "good",
                 "clay": "fair", "sandy": "fair", "black_cotton": "poor"},
    "potatoes": {"loam": "excellent", "volcanic": "excellent", "sandy_loam": "good",
                 "clay": "poor", "sandy": "fair", "black_cotton": "poor"},
}


def soil_and_planting(crop: str, inputs: dict) -> list[str]:
    tips = []
    soil_type = inputs["soil_type"]
    soil_condition = inputs["soil_condition"]
    fit = _SOIL_FIT.get(crop, {}).get(soil_type, "unknown")

    if fit == "poor":
        tips.append(
            f"{soil_type.replace('_', ' ').title()} soil is generally a poor fit for {crop} - expect more "
            f"effort needed on drainage and organic matter to get reasonable results."
        )
    elif fit == "fair":
        tips.append(
            f"{soil_type.replace('_', ' ').title()} soil is workable for {crop} but not ideal - adding "
            f"well-rotted manure or compost before planting will meaningfully improve structure and fertility."
        )
    elif fit in ("good", "excellent"):
        tips.append(f"{soil_type.replace('_', ' ').title()} soil is a {fit} fit for {crop}.")

    if soil_condition == "waterlogged":
        tips.append(
            "Waterlogged soil should be drained (furrows, raised beds) before planting or continuing to "
            "manage this plot - most of these crops are highly sensitive to root oxygen stress."
        )
    elif soil_condition == "dry_cracked":
        tips.append(
            "Dry, cracked soil benefits from organic matter (manure/compost) and mulching to improve water "
            "retention, and from early, thorough land preparation that breaks up compacted layers."
        )
    elif soil_condition == "eroded":
        tips.append(
            "On visibly eroded or shallow soil, prioritise erosion control (contour planting, terracing, "
            "grass strips) alongside any other input - fertility inputs are wasted if topsoil keeps washing away."
        )

    if crop == "potatoes":
        tips.append("Plant certified seed potatoes on ridges, and hill up (earth up) soil around the base of "
                     "plants as they grow to protect developing tubers from light exposure (greening) and "
                     "tuber moth access.")
    elif crop == "maize":
        tips.append("Recommended spacing is typically around 75cm between rows and 25-30cm between plants "
                     "for most varieties, though your extension officer's variety-specific guidance should "
                     "take precedence.")
    elif crop == "beans":
        tips.append("Avoid planting beans repeatedly in the same plot each season - rotating with a cereal "
                     "such as maize reduces the build-up of soil-borne root-rot pathogens.")
    elif crop == "tomatoes":
        tips.append("Stake or trellis plants as they grow - keeping fruit and foliage off the soil surface "
                     "substantially reduces blight and fruit-rot pressure.")

    return tips


def irrigation(crop: str, inputs: dict) -> list[str]:
    tips = []
    rainfall = inputs["rainfall"]
    irrigation_type = inputs["irrigation"]

    if rainfall == "poor" and irrigation_type == "none":
        tips.append(
            "With poor rainfall and no irrigation, yield risk is high. If any water source is available at "
            "all - even a watering can for a small plot - prioritise it during flowering/fruiting stages, "
            "which are by far the most drought-sensitive."
        )
    elif rainfall == "excessive":
        tips.append(
            "With excessive rainfall, the priority shifts from adding water to removing it - ensure drainage "
            "channels are clear and avoid any further irrigation until soil moisture drops back to normal."
        )
    elif irrigation_type == "none" and rainfall in ("moderate", "good"):
        tips.append("Current rainfall appears adequate without irrigation; keep monitoring in case of a dry spell.")

    if irrigation_type in ("drip",):
        tips.append("Drip irrigation is well-suited to all four of these crops and uses water efficiently - "
                     "maintain even emitter spacing and check regularly for clogging.")
    elif irrigation_type == "furrow":
        tips.append("With furrow irrigation, take care not to over-water, especially on clay or waterlogging-"
                     "prone soil, since furrow systems can easily deliver more water than the crop needs.")

    return tips


def fertilizer(crop: str, inputs: dict) -> list[str]:
    tips = []
    applied = inputs.get("fertilizer_applied", "unsure")

    if applied in ("none", "unsure"):
        tips.append(
            f"No fertiliser use was confirmed. At minimum, a basal application at planting (e.g. a "
            f"phosphorus-rich fertiliser such as DAP) plus nitrogen top-dressing during active vegetative "
            f"growth is standard practice for {crop} and will usually pay for itself in yield."
        )
    elif applied == "basal_only":
        tips.append("Basal fertiliser alone usually isn't enough - a nitrogen top-dressing during active "
                     "vegetative growth typically gives a meaningful yield response for this crop.")
    elif applied == "manure_only":
        tips.append("Organic manure/compost is excellent for soil structure and slow-release fertility, but "
                     "may not supply enough readily-available nitrogen alone for high-yielding varieties - "
                     "consider supplementing with a modest mineral top-dressing if growth looks pale or slow.")

    if crop == "potatoes":
        tips.append("Potatoes are particularly responsive to potassium during tuber bulking - confirm your "
                     "fertiliser programme includes it, not just nitrogen and phosphorus.")

    return tips


def harvesting(crop: str, stage_info: dict) -> list[str]:
    tips = []
    if stage_info["is_overdue"]:
        tips.append(
            f"Based on the planting date given, this crop is past its typical maturity window "
            f"(estimated {stage_info['earliest_harvest']} to {stage_info['latest_harvest']}). "
            f"Check the crop directly for maturity signs rather than relying on the date alone, and harvest "
            f"promptly to avoid field losses."
        )
    elif stage_info["is_within_window"]:
        tips.append(
            f"This crop is within its typical harvest window (estimated {stage_info['earliest_harvest']} to "
            f"{stage_info['latest_harvest']}). Confirm readiness with physical signs rather than date alone."
        )
    else:
        tips.append(
            f"Based on the planting date given, harvest is estimated between {stage_info['earliest_harvest']} "
            f"and {stage_info['latest_harvest']} - this is an estimate only, since actual timing depends on "
            f"variety and conditions."
        )

    maturity_signs = {
        "maize": "husks turning brown/papery and kernels firm (dented, not milky) when pressed",
        "beans": "pods turning yellow/brown and rattling with dry seed inside",
        "tomatoes": "fruit reaching full colour (still firm) for market, or vine-ripened if for immediate use",
        "potatoes": "haulms (foliage) yellowing and dying back, and skin on sample tubers not rubbing off easily",
    }
    tips.append(f"Physical readiness sign to check for {crop}: {maturity_signs.get(crop, 'typical crop-specific maturity signs')}.")
    return tips


def compile_guidance(crop: str, inputs: dict) -> dict:
    planting_date = inputs["planting_date"]
    stage_info = crop_knowledge.harvest_window(crop, planting_date)
    return {
        "soil_and_planting": soil_and_planting(crop, inputs),
        "irrigation": irrigation(crop, inputs),
        "fertilizer": fertilizer(crop, inputs),
        "harvesting": harvesting(crop, stage_info),
        "stage_info": stage_info,
    }
