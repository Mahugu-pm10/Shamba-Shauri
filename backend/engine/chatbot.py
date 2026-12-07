"""
backend/engine/chatbot.py

Rule-based conversational layer for Shamba Shauri. As with Scholaris, this
intentionally does not call out to a generic language model - it detects
intent with pattern matching and answers by reading the farmer's own most
recent field assessment (diagnosis.py + guidance.py output), so every answer
is traceable to what the farmer actually reported, and the system asks a
follow-up question rather than guessing when the assessment itself flagged
one.
"""

from __future__ import annotations

import re

_GREETING = re.compile(r"\b(hi|hello|hey|good (morning|afternoon|evening))\b", re.I)
_THANKS = re.compile(r"\b(thanks|thank you|asante|appreciate it)\b", re.I)
_BYE = re.compile(r"\b(bye|goodbye|see you|that'?s all|kwaheri)\b", re.I)
_HELP = re.compile(r"\b(help|what can you (do|answer)|options|what should i ask)\b", re.I)

_WHY_SYMPTOM = re.compile(r"\b(why|what('?s| is) (wrong|happening|causing)|cause of)\b", re.I)
_PEST_DISEASE = re.compile(r"\b(pest|disease|sick|infect|bug|insect)\b", re.I)
_HARVEST = re.compile(r"\b(harvest|ready to pick|when.*(pick|harvest))\b", re.I)
_FERTILIZER = re.compile(r"\b(fertili[sz]er|manure|top.?dress|nutrient|feed the (crop|plant))\b", re.I)
_IRRIGATION = re.compile(r"\b(irrigat|water(ing)?|drought|dry)\b", re.I)
_YIELD = re.compile(r"\b(yield|production|harvest.*(good|much)|how much (will i get|produce))\b", re.I)
_WHAT_TO_DO = re.compile(r"\b(what should i do|what do i do|recommend|advice|next steps?)\b", re.I)
_LOCAL_AREA = re.compile(r"\b(my area|my county|around here|locally|this region)\b", re.I)
_STAGE = re.compile(r"\b(growth stage|what stage|how (far along|old)|days since planting)\b", re.I)


def _symptom_keyword_match(message: str) -> bool:
    keywords = [
        "yellow", "wilt", "spot", "hole", "insect", "worm", "stunt", "rot", "patch",
        "curl", "streak", "purple", "crack", "tunnel", "scab", "lodg", "germinat",
    ]
    msg = message.lower()
    return any(k in msg for k in keywords)


def starter_suggestions(context: dict) -> list[str]:
    if not context.get("has_assessment"):
        return ["How do I complete my first field assessment?"]
    suggestions = ["What's wrong with my crop?", "When should I harvest?"]
    if context["diagnosis"]["candidates"]:
        suggestions.append("What should I do about it?")
    suggestions.append("Is my yield outlook good?")
    return suggestions[:4]


def answer(message: str, context: dict) -> dict:
    if not context.get("has_assessment"):
        return {
            "reply": (
                "I don't have a field assessment on file for you yet, so I can't give data-backed advice. "
                "Please complete an assessment on the 'New Assessment' page (crop, soil, weather, symptoms) "
                "and I'll be able to diagnose issues, forecast your outlook, and answer questions like these."
            )
        }

    msg = message.strip()
    if not msg:
        return {"reply": "Go ahead and ask me something about your crop - for example, "
                          "\"What's wrong with my crop?\" or \"When should I harvest?\""}

    crop_label = context["crop_label"]
    diagnosis = context["diagnosis"]
    guidance = context["guidance"]

    if _GREETING.search(msg) and len(msg) < 40:
        return {"reply": f"Hello. I have your latest {crop_label} assessment on file. Ask me what might be "
                          f"wrong, when to harvest, irrigation or fertiliser guidance, or your yield outlook."}
    if _THANKS.search(msg) and len(msg) < 40:
        return {"reply": "You're welcome. Good luck with the crop - update your assessment any time "
                          "conditions change."}
    if _BYE.search(msg) and len(msg) < 40:
        return {"reply": "Safe farming. Come back if symptoms change or you'd like another assessment."}
    if _HELP.search(msg):
        return {
            "reply": (
                "You can ask me things like:\n"
                "- \"What's wrong with my crop?\"\n"
                "- \"Is this a pest or a disease?\"\n"
                "- \"When should I harvest?\"\n"
                "- \"How much fertiliser do I need?\"\n"
                "- \"Should I irrigate?\"\n"
                "- \"Is my yield outlook good?\"\n"
                "- \"What should I do about it?\""
            )
        }

    if _HARVEST.search(msg):
        stage = guidance["stage_info"]
        lines = [f"Growth stage: {stage['growth_stage']} ({stage['days_since_planting']} days since planting)."]
        lines.extend(guidance["harvesting"])
        return {"reply": " ".join(lines)}

    if _STAGE.search(msg):
        stage = guidance["stage_info"]
        return {"reply": f"Your {crop_label} is approximately {stage['days_since_planting']} days since "
                          f"planting, which puts it at the '{stage['growth_stage']}' stage."}

    if _FERTILIZER.search(msg):
        if guidance["fertilizer"]:
            return {"reply": " ".join(guidance["fertilizer"])}
        return {"reply": "Your fertiliser programme looks reasonable for this crop based on what you reported; "
                          "no specific gap was flagged."}

    if _IRRIGATION.search(msg):
        if guidance["irrigation"]:
            return {"reply": " ".join(guidance["irrigation"])}
        return {"reply": "Your water situation looks adequate based on what you reported; keep monitoring "
                          "in case conditions change."}

    if _YIELD.search(msg):
        outlook = context["yield_outlook"]
        reasons = "; ".join(outlook["reasons"])
        return {"reply": f"Your current yield outlook is '{outlook['outlook']}', because {reasons}. This is a "
                          f"qualitative estimate based on reported conditions, not a guaranteed figure."}

    if _LOCAL_AREA.search(msg):
        county_info = context.get("county_info")
        if county_info:
            return {"reply": f"For {context['county'].title()} ({county_info['zone']}): "
                              f"{county_info['rainfall_pattern']}. {county_info['notes']}"}
        return {"reply": "I don't have specific notes for that county yet, so I can't tailor this further - "
                          "my general crop guidance above still applies, and your local agricultural extension "
                          "office will know hyper-local conditions better than I can."}

    if _WHAT_TO_DO.search(msg) or (_PEST_DISEASE.search(msg) and "what" in msg.lower()):
        if diagnosis["candidates"]:
            top = diagnosis["candidates"][0]
            lines = [f"For the most likely issue, {top['name']} ({top['confidence']}): "]
            lines.extend(f"- {a}" for a in top["actions"][:3])
            if len(diagnosis["candidates"]) > 1:
                others = ", ".join(c["name"] for c in diagnosis["candidates"][1:])
                lines.append(f"Other possibilities worth keeping in mind: {others}.")
            return {"reply": "\n".join(lines)}
        if diagnosis["direct_observations"]:
            obs = diagnosis["direct_observations"][0]
            lines = [f"For {obs['name']}: "] + [f"- {a}" for a in obs["actions"][:3]]
            return {"reply": "\n".join(lines)}
        return {"reply": "No specific issue was flagged from your last assessment. Keep monitoring, and make "
                         "sure your soil, irrigation and fertiliser basics are in order - ask me about any of "
                         "those directly if you'd like."}

    if (_WHY_SYMPTOM.search(msg) or _PEST_DISEASE.search(msg) or _symptom_keyword_match(msg)):
        if diagnosis["candidates"]:
            lines = []
            for c in diagnosis["candidates"][:2]:
                lines.append(f"{c['name']} ({c['confidence']}): {c['explanation']}")
            if diagnosis["clarifying_questions"]:
                lines.append("To narrow this down further: " + diagnosis["clarifying_questions"][0])
            return {"reply": "\n\n".join(lines)}
        if diagnosis["direct_observations"]:
            obs = diagnosis["direct_observations"][0]
            return {"reply": f"{obs['name']}: {obs['explanation']}"}
        if diagnosis["clarifying_questions"]:
            return {"reply": diagnosis["clarifying_questions"][0]}
        return {"reply": "Your last assessment didn't flag a specific issue from the symptoms you selected. "
                         "If something looks wrong now, complete a new assessment with the current symptoms "
                         "so I can analyse it properly."}

    # Fallback: still grounded, nudges toward a recognised question.
    return {
        "reply": (
            "I didn't quite catch that. I can discuss what might be wrong with your crop, pest or disease "
            "identification, irrigation or fertiliser guidance, harvest timing, or your yield outlook - for "
            "example: \"What's wrong with my crop?\" or \"When should I harvest?\""
        )
    }
