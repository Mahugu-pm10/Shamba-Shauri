"""
backend/engine/diagnosis.py

The diagnostic core of Shamba Shauri: a rule-based expert system that takes
a farmer's reported field conditions and symptoms and produces ranked,
explained candidate diagnoses - distinguishing between confirmed
observations (things the farmer directly reported, like a weed or a pest)
and possible diagnoses (inferred causes that fit the symptom pattern), per
the assignment's explicit requirement.

Each crop has its own function because the relevant diseases, pests and
disorders are genuinely different crop to crop; sharing one generic rule
engine across all four would either force false equivalences (bacterial
wilt behaves differently in tomatoes vs maize) or require as much
crop-specific branching as separate functions do anyway. Where a rule is
ambiguous (more than one cause plausible from the given inputs), the engine
adds a clarifying question instead of silently picking one guess.
"""

from __future__ import annotations


def _rank(candidates: list[dict]) -> list[dict]:
    candidates.sort(key=lambda c: 0 if c["confidence"] == "likely" else 1)
    return candidates


def diagnose_maize(inputs: dict) -> dict:
    symptoms = inputs["symptoms"]
    rainfall = inputs["rainfall"]
    soil_condition = inputs["soil_condition"]
    soil_type = inputs["soil_type"]
    irrigation = inputs["irrigation"]
    fertilizer = inputs.get("fertilizer_applied", "unsure")

    candidates, clarifying, direct = [], [], []

    has_yellowing = "yellowing_leaves" in symptoms
    has_streaks = "yellowing_streaks" in symptoms
    has_stunting = "stunted_growth" in symptoms
    has_wilting = "wilting" in symptoms
    has_spots = "leaf_spots" in symptoms
    has_purple = "purple_reddish_leaves" in symptoms
    pest_signs = {"holes_or_chewing", "visible_insects"} & symptoms

    if "striga_present" in symptoms:
        direct.append({
            "name": "Striga (witchweed) infestation",
            "explanation": "You reported the purple-flowered Striga weed among your maize - a direct "
                           "parasitic weed on maize roots, not something requiring differential diagnosis.",
            "actions": [
                "Hand-pull and burn Striga plants before they flower and set seed; every plant removed "
                "before flowering prevents thousands of new seeds entering the soil.",
                "Rotate with a non-host trap crop (e.g. desmodium, soybean or sunflower) for at least one season.",
                "Increase nitrogen fertilisation where feasible - Striga damage is usually worse on nutrient-poor soil.",
            ],
        })

    if pest_signs:
        confidence = "likely" if {"holes_or_chewing", "visible_insects"} <= symptoms else "possible"
        candidates.append({
            "name": "Fall Armyworm damage",
            "confidence": confidence,
            "explanation": "Holes in leaves and/or visible insects, especially damage inside the whorl, are "
                           "the classic signature of Fall Armyworm, now one of the most common maize pests in Kenya.",
            "actions": [
                "Check inside the whorl of affected plants early morning for caterpillars and fresh frass (droppings).",
                "Hand-pick caterpillars on small plots with light damage.",
                "For heavy infestation, use a biopesticide or insecticide registered for Fall Armyworm in maize, "
                "applied while caterpillars are still small.",
                "Scout the field weekly from early vegetative stage - early detection limits yield loss the most.",
            ],
        })
        if "holes_or_chewing" in symptoms and "visible_insects" not in symptoms:
            clarifying.append(
                "Have you seen caterpillars or fresh droppings (frass) inside the whorl of affected plants? "
                "This would confirm Fall Armyworm rather than another cause."
            )

    if has_streaks and not pest_signs:
        candidates.append({
            "name": "Maize Streak Virus (leafhopper-transmitted)",
            "confidence": "possible",
            "explanation": "Yellow/white streaks running parallel to the leaf veins (rather than uniform "
                           "yellowing) is the classic sign of Maize Streak Virus, spread by leafhoppers.",
            "actions": [
                "There is no cure once infected - plant early and uniformly next season to escape peak "
                "leafhopper activity, and control leafhoppers with a recommended insecticide on young seedlings if needed.",
                "Remove and destroy severely affected plants to reduce the source of further spread.",
                "Favour Maize Streak Virus-tolerant varieties where available.",
            ],
        })

    if has_yellowing and not pest_signs:
        waterlog_signal = soil_condition == "waterlogged" or rainfall == "excessive"
        drought_signal = rainfall == "poor" and irrigation == "none"
        nutrient_signal = fertilizer in ("none", "unsure") or soil_type == "sandy"

        if waterlog_signal:
            candidates.append({
                "name": "Waterlogging / root oxygen stress",
                "confidence": "possible",
                "explanation": "Yellowing combined with waterlogged soil or excessive rainfall points to roots "
                               "sitting in saturated soil, which blocks nutrient uptake even if fertility is adequate.",
                "actions": [
                    "Improve drainage with furrows or raised rows where waterlogging recurs.",
                    "Hold off on further irrigation or fertiliser until the soil drains - uptake stays poor "
                    "while it is waterlogged regardless of how much is applied.",
                ],
            })
        if drought_signal:
            candidates.append({
                "name": "Drought / moisture stress",
                "confidence": "likely" if has_wilting else "possible",
                "explanation": "Poor recent rainfall with no irrigation in use is consistent with moisture-"
                               "stress yellowing" + (" and the wilting you reported." if has_wilting else "."),
                "actions": [
                    "If any water source is available, prioritise irrigating around tasseling/silking and "
                    "early grain-fill - the most sensitive stages.",
                    "Mulch around plants to conserve soil moisture where irrigation isn't possible.",
                    "Consider an early-maturing, drought-tolerant variety next season in similarly dry conditions.",
                ],
            })
        if nutrient_signal and not waterlog_signal:
            candidates.append({
                "name": "Nitrogen deficiency",
                "confidence": "likely" if (has_stunting and fertilizer == "none") else "possible",
                "explanation": "General yellowing with little/no fertiliser applied (and/or sandy soil, which "
                               "holds nutrients poorly) is the classic pattern for nitrogen deficiency, usually "
                               "starting on the older, lower leaves first.",
                "actions": [
                    "Top-dress with a nitrogen fertiliser (e.g. CAN or Urea) at the recommended rate for your "
                    "maize's current stage, if not already applied this season.",
                    "Split nitrogen across planting and top-dressing in future seasons rather than one dose, "
                    "to reduce losses from leaching.",
                ],
            })
        if has_purple and not nutrient_signal:
            candidates.append({
                "name": "Phosphorus deficiency or cold stress",
                "confidence": "possible",
                "explanation": "Purple/reddish leaf discolouration is commonly linked to phosphorus deficiency "
                               "(especially in young plants) or unusually cold early-season conditions.",
                "actions": [
                    "Confirm a phosphorus-containing basal fertiliser (e.g. DAP) was applied at planting; "
                    "phosphorus is best supplied early rather than top-dressed later.",
                    "If cold nights are the likely cause, discolouration often fades on its own as temperatures "
                    "rise - monitor rather than over-correcting with fertiliser.",
                ],
            })
        if not (waterlog_signal or drought_signal or nutrient_signal):
            clarifying.append(
                "Has any fertiliser been applied this season, and has rainfall been reliable? "
                "These two answers are the main way to narrow down the cause of the yellowing."
            )

    if has_spots:
        candidates.append({
            "name": "Fungal leaf disease (e.g. Gray Leaf Spot / Northern Corn Leaf Blight)",
            "confidence": "possible",
            "explanation": "Leaf spots or lesions, particularly in humid or high-rainfall conditions, are "
                           "consistent with a fungal leaf disease common in Kenyan highland maize.",
            "actions": [
                "Avoid overly dense planting next season to improve airflow, and rotate with a non-cereal crop.",
                "Remove and destroy heavily infected crop residue after harvest rather than leaving it in the field.",
                "A registered foliar fungicide can help if pressure is high and the crop is early enough for "
                "treatment to be worthwhile.",
            ],
        })

    if "lodging" in symptoms:
        direct.append({
            "name": "Lodging (plants falling over)",
            "explanation": "Usually caused by a combination of weak stalks (sometimes from stalk-boring pests "
                           "or rot), wind/heavy rain, or excess nitrogen without enough potassium.",
            "actions": [
                "Check fallen stalks for stem-boring pest damage or stalk rot as a contributing cause.",
                "Earth up soil around the base of plants during early growth next season to improve anchorage.",
            ],
        })

    if "poor_germination" in symptoms:
        direct.append({
            "name": "Poor or patchy germination",
            "explanation": "Usually linked to seed quality, planting depth, soil moisture at planting, or pest "
                           "damage to the seed (e.g. termites, cutworms).",
            "actions": [
                "Dig up a few unsprouted seeds: rotten seed suggests excess moisture or poor seed quality; "
                "missing seed suggests pest or bird damage.",
                "Gap-fill bare patches promptly if still early enough in the season.",
                "Use certified seed and confirm planting depth (usually 3-5cm) next season.",
            ],
        })

    if "poor_cob_formation" in symptoms:
        candidates.append({
            "name": "Poor pollination or stress during flowering",
            "confidence": "possible",
            "explanation": "Poor cob/kernel formation is most often caused by moisture or heat stress during "
                           "tasseling/silking, or insufficient pollination.",
            "actions": [
                "Prioritise any available irrigation around tasseling/silking next season - the single most "
                "yield-sensitive stage for maize.",
                "Avoid very low or very uneven plant populations, which reduce effective pollination.",
            ],
        })

    if not symptoms:
        clarifying.append(
            "No specific symptoms were selected. Please select what you are observing in the field "
            "(leaf colour, growth, pests, weeds) so a diagnosis can be attempted."
        )

    return {"candidates": _rank(candidates), "direct_observations": direct, "clarifying_questions": clarifying}


def diagnose_beans(inputs: dict) -> dict:
    symptoms = inputs["symptoms"]
    soil_condition = inputs["soil_condition"]

    candidates, clarifying, direct = [], [], []
    has_wilting = "wilting" in symptoms
    has_stunting = "stunted_growth" in symptoms
    pest_signs = {"holes_or_chewing", "visible_insects", "curling_leaves"} & symptoms

    if soil_condition == "waterlogged" and (has_wilting or "root_discolouration" in symptoms or has_stunting):
        candidates.append({
            "name": "Root rot (Fusarium/Pythium) from waterlogging",
            "confidence": "likely" if "root_discolouration" in symptoms else "possible",
            "explanation": "Waterlogged soil together with wilting/stunting (especially dark or rotten-looking "
                           "roots) strongly suggests root rot, which thrives in saturated, poorly-aerated soil.",
            "actions": [
                "Improve drainage (raised beds or furrows) for this and future plantings in this plot.",
                "Rotate with a cereal such as maize before replanting beans here.",
                "Treat seed with a recommended fungicide seed dressing in fields with a history of root rot.",
            ],
        })

    if "leaf_spots" in symptoms:
        candidates.append({
            "name": "Bean rust or angular leaf spot",
            "confidence": "possible",
            "explanation": "Reddish-brown pustules or angular leaf spots are characteristic of bean rust or "
                           "angular leaf spot, both more severe in humid conditions.",
            "actions": [
                "Water at the base of plants rather than overhead, to keep foliage drier.",
                "Remove and destroy heavily infected plant debris after harvest.",
                "Use certified, disease-free seed, since some of these pathogens can be seed-borne.",
                "A registered fungicide can help if infection is spreading fast on an early-stage crop.",
            ],
        })
        clarifying.append(
            "Are the spots reddish-brown and raised (rust-like), or angular and flat with a yellow halo? "
            "This distinguishes bean rust from angular leaf spot."
        )

    if pest_signs:
        candidates.append({
            "name": "Aphid infestation (and possible virus transmission)",
            "confidence": "likely" if "visible_insects" in symptoms else "possible",
            "explanation": "Visible insects together with curling or distorted leaves usually indicates aphids, "
                           "which also spread Bean Common Mosaic Virus.",
            "actions": [
                "Inspect the underside of young leaves for clusters of small insects.",
                "A registered insecticide or insecticidal soap helps if infestation is heavy; encouraging "
                "natural predators (ladybirds) helps on smaller plots.",
                "Remove and destroy plants with severe mosaic-like mottling - they cannot recover and remain "
                "a source of spread.",
            ],
        })

    if "pod_spots" in symptoms:
        candidates.append({
            "name": "Anthracnose",
            "confidence": "possible",
            "explanation": "Dark, sunken spots on pods are a classic sign of anthracnose, often carried on "
                           "infected seed and worsened by wet weather.",
            "actions": [
                "Use certified seed for future plantings - anthracnose is commonly seed-borne.",
                "Avoid working in the field while foliage is wet, since this spreads spores between plants.",
                "Rotate out of beans for at least one season in fields with a history of this disease.",
            ],
        })

    if "poor_germination" in symptoms and soil_condition != "waterlogged":
        direct.append({
            "name": "Poor or patchy germination",
            "explanation": "Usually linked to seed quality, planting depth, soil crusting, or pest damage to the seed.",
            "actions": [
                "Check a sample of unsprouted seed: rotten seed suggests excess moisture or poor seed quality; "
                "missing seed suggests pest damage.",
                "Gap-fill promptly if still early enough in the season.",
            ],
        })

    if has_wilting and has_stunting and soil_condition != "waterlogged" and not pest_signs:
        candidates.append({
            "name": "Bean fly (stem maggot) damage",
            "confidence": "possible",
            "explanation": "Wilting and stunting in young seedlings, without waterlogging or visible leaf pests, "
                           "can indicate bean fly larvae tunnelling in the stem base.",
            "actions": [
                "Check the stem base at and just below soil level for small tunnels or a darkened, split-looking stem.",
                "Earth up soil around the stem base of affected seedlings to encourage secondary rooting.",
                "Treat seed with a recommended insecticide seed dressing next season if this recurs.",
            ],
        })

    if not symptoms:
        clarifying.append(
            "No specific symptoms were selected. Please select what you are observing (leaves, pods, pests, "
            "wilting) so a diagnosis can be attempted."
        )

    return {"candidates": _rank(candidates), "direct_observations": direct, "clarifying_questions": clarifying}


def diagnose_tomatoes(inputs: dict) -> dict:
    symptoms = inputs["symptoms"]
    rainfall = inputs["rainfall"]
    temperature_c = inputs.get("temperature_c")

    candidates, clarifying, direct = [], [], []
    warm = temperature_c is not None and temperature_c >= 24
    wet = rainfall in ("good", "excessive")

    if "leaf_spots" in symptoms or "rapid_leaf_collapse" in symptoms:
        late_blight_signal = wet and not warm
        if "rapid_leaf_collapse" in symptoms or late_blight_signal:
            candidates.append({
                "name": "Late blight (Phytophthora infestans)",
                "confidence": "likely" if "rapid_leaf_collapse" in symptoms else "possible",
                "explanation": "Fast-spreading, water-soaked lesions or rapid collapse of leaves/stems, "
                               "especially in cool, wet conditions, is characteristic of late blight - one of "
                               "the most destructive tomato diseases, capable of destroying a crop within days.",
                "actions": [
                    "Act urgently: remove and destroy (do not compost) severely affected plants/leaves to slow spread.",
                    "Apply a registered fungicide for late blight as soon as possible, repeating on the label's schedule.",
                    "Avoid overhead irrigation and improve airflow between plants (staking, pruning).",
                    "Do not plant tomatoes or potatoes in the same soil next season without a break.",
                ],
            })
        else:
            candidates.append({
                "name": "Early blight (Alternaria solani)",
                "confidence": "possible",
                "explanation": "Concentric 'target-ring' spots, usually starting on older/lower leaves, are "
                               "typical of early blight - generally slower-moving than late blight.",
                "actions": [
                    "Remove and destroy affected lower leaves to slow upward spread.",
                    "Stake plants and mulch the soil surface to reduce soil splash onto lower leaves.",
                    "A registered fungicide can help if spread continues; rotate out of tomatoes/potatoes for "
                    "at least one season in badly affected plots.",
                ],
            })
        clarifying.append(
            "Is the damage spreading within a few days (fast, water-soaked patches) or slowly (dry, ringed "
            "spots)? This is the main way to tell late blight apart from early blight."
        )

    if "wilting_green" in symptoms:
        candidates.append({
            "name": "Bacterial wilt (Ralstonia solanacearum)",
            "confidence": "likely" if warm else "possible",
            "explanation": "Sudden wilting while leaves are still green (rather than yellowing or drying first) "
                           "is the classic sign of bacterial wilt, especially common in warm, wet soils.",
            "actions": [
                "Remove and destroy wilted plants including roots, rather than leaving them in the field.",
                "Avoid planting tomatoes, potatoes, peppers or eggplant in the same soil for 2-3 seasons.",
                "Use certified disease-free seedlings, and avoid moving soil or water from an infected plot "
                "to a healthy one on tools or boots.",
            ],
        })
    elif "wilting_yellowing" in symptoms:
        candidates.append({
            "name": "Fusarium/Verticillium wilt or drought stress",
            "confidence": "possible",
            "explanation": "Wilting accompanied by yellowing or drying is more consistent with a vascular "
                           "fungal wilt or simple moisture stress than with bacterial wilt.",
            "actions": [
                "Check irrigation consistency first - irregular watering is a common and easily-fixed cause.",
                "If watering is adequate and wilting persists, rotate out of solanaceous crops next season "
                "and consider resistant varieties.",
            ],
        })

    if "blossom_end_rot" in symptoms:
        direct.append({
            "name": "Blossom end rot",
            "explanation": "A sunken, dark patch at the blossom end of the fruit is a calcium-related "
                           "physiological disorder, usually triggered by inconsistent watering rather than a "
                           "pest or pathogen.",
            "actions": [
                "Keep soil moisture consistent - avoid letting soil fully dry out between waterings, "
                "especially during fruit development.",
                "Mulch to buffer soil moisture swings.",
                "Consistent watering usually matters more than calcium sprays, even on calcium-poor soil.",
            ],
        })

    if "holes_or_tunnels" in symptoms or ("visible_insects" in symptoms and "curling_leaves" not in symptoms):
        candidates.append({
            "name": "Tomato leafminer (Tuta absoluta)",
            "confidence": "likely" if "holes_or_tunnels" in symptoms else "possible",
            "explanation": "Tunnels or mines in leaves and holes in fruit are the signature damage of Tuta "
                           "absoluta, a major tomato pest across Kenya since the early 2010s.",
            "actions": [
                "Use pheromone traps to monitor and mass-trap adult moths.",
                "Remove and destroy affected leaves/fruit rather than leaving them in the field.",
                "Rotate insecticide modes of action if used, since this pest develops resistance quickly; "
                "biopesticides (e.g. Bacillus thuringiensis) are a useful rotation option.",
            ],
        })

    if "curling_leaves" in symptoms and "holes_or_tunnels" not in symptoms:
        candidates.append({
            "name": "Whitefly infestation (and possible viral infection)",
            "confidence": "possible",
            "explanation": "Leaf curling and yellowing between veins, especially with small white flying "
                           "insects present, points to whitefly, which can also transmit viruses such as "
                           "Tomato Yellow Leaf Curl Virus.",
            "actions": [
                "Check the underside of leaves for small white insects that fly up when disturbed.",
                "Yellow sticky traps help monitor and reduce adult numbers.",
                "Remove and destroy severely virus-affected plants - they cannot recover and remain a source "
                "of further spread.",
            ],
        })

    if "fruit_cracking" in symptoms:
        direct.append({
            "name": "Fruit cracking",
            "explanation": "Usually caused by uneven water supply - typically a dry spell followed by heavy "
                           "watering or rain, which the fruit skin cannot expand fast enough to absorb.",
            "actions": [
                "Keep watering as consistent as possible, particularly once fruit begin to size up.",
                "Mulching helps buffer soil moisture between waterings or rain events.",
            ],
        })

    if not symptoms:
        clarifying.append(
            "No specific symptoms were selected. Please select what you are observing (leaves, fruit, "
            "wilting, pests) so a diagnosis can be attempted."
        )

    return {"candidates": _rank(candidates), "direct_observations": direct, "clarifying_questions": clarifying}


def diagnose_potatoes(inputs: dict) -> dict:
    symptoms = inputs["symptoms"]
    rainfall = inputs["rainfall"]
    temperature_c = inputs.get("temperature_c")

    candidates, clarifying, direct = [], [], []
    warm = temperature_c is not None and temperature_c >= 24
    wet = rainfall in ("good", "excessive")

    if "leaf_spots_watersoaked" in symptoms:
        candidates.append({
            "name": "Late blight (Phytophthora infestans)",
            "confidence": "likely" if (wet and not warm) else "possible",
            "explanation": "Dark, water-soaked, fast-spreading leaf lesions - especially in cool, wet weather - "
                           "are the signature of late blight, historically the most destructive potato disease "
                           "and a serious risk in Kenya's cooler, wetter potato-growing highlands.",
            "actions": [
                "Act urgently: remove and destroy affected foliage and apply a registered fungicide without delay.",
                "Avoid overhead irrigation and improve airflow between rows.",
                "Harvest unaffected tubers as soon as reasonably mature rather than risking further spread "
                "to tubers underground.",
                "Use certified, disease-free seed potatoes next season - the single biggest prevention step.",
            ],
        })
    if "leaf_spots_dry" in symptoms:
        candidates.append({
            "name": "Early blight (Alternaria solani)",
            "confidence": "possible",
            "explanation": "Dry, concentric-ringed brown spots are typical of early blight, usually slower-"
                           "moving and less destructive than late blight.",
            "actions": [
                "Remove affected lower leaves and avoid overhead irrigation.",
                "A registered fungicide can help if spread continues; maintain good soil fertility, since "
                "stressed plants are more susceptible.",
            ],
        })

    if "wilting" in symptoms:
        candidates.append({
            "name": "Bacterial wilt (Ralstonia solanacearum)",
            "confidence": "likely" if warm else "possible",
            "explanation": "Wilting in warm, wet soil is consistent with bacterial wilt, a major soil-borne "
                           "disease of potatoes that can persist in soil for several seasons.",
            "actions": [
                "Remove and destroy wilted plants including tubers; avoid replanting potatoes or tomatoes "
                "in this plot for several seasons.",
                "Use certified seed potatoes - infected seed tubers are a primary way this disease spreads.",
                "Avoid moving soil/water from an affected plot to a clean one on tools, boots or irrigation water.",
            ],
        })
        clarifying.append(
            "Do the wilting leaves still look green, or are they also yellowing/drying? Green wilting points "
            "more toward bacterial wilt; wilting with yellowing points more toward drought or another cause."
        )

    if "tuber_tunnels" in symptoms:
        candidates.append({
            "name": "Potato tuber moth damage",
            "confidence": "likely",
            "explanation": "Tunnels in tubers (in the field or in storage) are the signature damage of potato "
                           "tuber moth, whose larvae enter through exposed tubers or soil cracks.",
            "actions": [
                "Hill up soil around the base of plants generously so tubers stay well covered.",
                "Harvest promptly once mature rather than leaving tubers in the ground.",
                "Store in a cool, dark, well-sealed space - the moth continues damaging tubers in storage.",
            ],
        })

    if "tuber_rough_patches" in symptoms:
        candidates.append({
            "name": "Common scab",
            "confidence": "possible",
            "explanation": "Rough, corky patches on tuber skin are typical of common scab, more common in "
                           "dry, alkaline soil and not usually affecting the edible flesh.",
            "actions": [
                "Keep soil consistently moist (not waterlogged) during tuber formation, since scab worsens "
                "in dry soil at that stage.",
                "Avoid excessive liming before planting potatoes, since scab favours less acidic soil.",
            ],
        })

    if "tuber_soft_rot" in symptoms:
        candidates.append({
            "name": "Soft rot (bacterial)",
            "confidence": "likely",
            "explanation": "Soft, foul-smelling tuber rot is typical of bacterial soft rot, usually entering "
                           "through wounds and worsened by wet, poorly-ventilated storage.",
            "actions": [
                "Sort out and discard affected tubers immediately - do not store them with healthy ones.",
                "Cure harvested tubers (dry, well-ventilated conditions for a few days) before bulk storage, "
                "and handle tubers gently to avoid wounds.",
            ],
        })

    if "poor_tuber_formation" in symptoms:
        candidates.append({
            "name": "Poor tuber bulking (moisture or potassium stress)",
            "confidence": "possible",
            "explanation": "Few or small tubers at harvest is most often linked to moisture stress or "
                           "insufficient potassium during tuber bulking, rather than a pest or disease.",
            "actions": [
                "Prioritise consistent soil moisture during tuber initiation and bulking - the most "
                "yield-sensitive stages.",
                "Confirm a potassium-containing fertiliser was used, since potassium matters particularly "
                "for tuber bulking.",
            ],
        })

    if "poor_germination" in symptoms:
        direct.append({
            "name": "Poor or patchy emergence",
            "explanation": "Usually linked to poor-quality or diseased seed tubers, planting too deep, or "
                           "cold/waterlogged soil delaying sprouting.",
            "actions": [
                "Use certified seed potatoes with visible healthy sprouts (chitted) before planting next season.",
                "Confirm planting depth is appropriate (typically 10-15cm) and soil was not waterlogged at planting.",
            ],
        })

    if not symptoms:
        clarifying.append(
            "No specific symptoms were selected. Please select what you are observing (leaves, wilting, "
            "tubers) so a diagnosis can be attempted."
        )

    return {"candidates": _rank(candidates), "direct_observations": direct, "clarifying_questions": clarifying}


DIAGNOSERS = {
    "maize": diagnose_maize,
    "beans": diagnose_beans,
    "tomatoes": diagnose_tomatoes,
    "potatoes": diagnose_potatoes,
}


def diagnose(crop: str, inputs: dict) -> dict:
    fn = DIAGNOSERS.get(crop)
    if not fn:
        raise ValueError(f"Unsupported crop: {crop}")
    return fn(inputs)


def yield_outlook(inputs: dict, diagnosis_result: dict) -> dict:
    """
    A qualitative (never numeric) production outlook combining growing
    conditions with whatever issues were just diagnosed. Deliberately
    phrased as "Good/Moderate/Poor" with named reasons, not a yield number,
    since a rule-based estimate of actual kilograms per acre would be a
    false precision this system cannot support.
    """
    score = 0
    reasons = []
    rainfall = inputs["rainfall"]
    soil_condition = inputs["soil_condition"]
    soil_type = inputs["soil_type"]
    irrigation = inputs["irrigation"]
    fertilizer = inputs.get("fertilizer_applied", "unsure")

    if rainfall == "good":
        score += 2
        reasons.append("rainfall has been good")
    elif rainfall == "moderate":
        score += 1
        reasons.append("rainfall has been moderate")
    elif rainfall == "poor":
        if irrigation == "none":
            score -= 2
            reasons.append("rainfall has been poor with no irrigation in use")
        else:
            reasons.append("rainfall has been poor, but irrigation is helping offset this")
    elif rainfall == "excessive":
        score -= 1
        reasons.append("excessive rainfall raises waterlogging and disease risk")

    if soil_condition == "well_drained":
        score += 1
    elif soil_condition == "waterlogged":
        score -= 2
        reasons.append("soil is currently waterlogged")
    elif soil_condition == "dry_cracked":
        score -= 1
        reasons.append("soil is dry and cracked")

    if soil_type in ("loam", "volcanic"):
        score += 1
    elif soil_type == "sandy" and irrigation == "none":
        score -= 1
        reasons.append("sandy soil drains and loses nutrients quickly without irrigation")

    if fertilizer in ("both", "basal_only", "topdress_only", "manure_only"):
        score += 1
    elif fertilizer == "none":
        score -= 1
        reasons.append("no fertiliser has been applied yet")

    likely = [c for c in diagnosis_result["candidates"] if c["confidence"] == "likely"]
    possible = [c for c in diagnosis_result["candidates"] if c["confidence"] == "possible"]
    if likely:
        score -= 2 * len(likely)
        reasons.append(f"{len(likely)} likely issue(s) identified ({', '.join(c['name'] for c in likely)})")
    if possible:
        score -= 1 * len(possible)

    if score >= 3:
        outlook = "Good"
    elif score >= 0:
        outlook = "Moderate"
    else:
        outlook = "Poor"

    return {"outlook": outlook, "score": score, "reasons": reasons or ["conditions are broadly average"]}
