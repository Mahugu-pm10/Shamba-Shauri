"""
Standalone tests for the Shamba Shauri reasoning engine.
Run with: python3 tests/test_engine.py -v
"""

import os
import sys
import unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from backend.engine import chatbot, crop_knowledge, diagnosis, guidance, county_knowledge  # noqa: E402


def base_inputs(**overrides):
    inputs = {
        "soil_type": "loam",
        "soil_condition": "well_drained",
        "rainfall": "moderate",
        "temperature_c": 22,
        "irrigation": "none",
        "fertilizer_applied": "both",
        "planting_date": date.today() - timedelta(days=30),
        "symptoms": set(),
        "notes": "",
    }
    inputs.update(overrides)
    return inputs


class TestCropKnowledge(unittest.TestCase):
    def test_growth_stage_progression(self):
        self.assertIn("Germination", crop_knowledge.growth_stage("maize", 2))
        self.assertIn("Tasseling", crop_knowledge.growth_stage("maize", 55))

    def test_harvest_window_dates(self):
        planted = date.today() - timedelta(days=100)
        info = crop_knowledge.harvest_window("maize", planted)
        self.assertEqual(info["days_since_planting"], 100)
        self.assertFalse(info["is_overdue"])  # maize window is 90-150 days

    def test_harvest_overdue(self):
        planted = date.today() - timedelta(days=200)
        info = crop_knowledge.harvest_window("maize", planted)
        self.assertTrue(info["is_overdue"])


class TestCountyKnowledge(unittest.TestCase):
    def test_known_county(self):
        info = county_knowledge.lookup("Nyeri")
        self.assertIsNotNone(info)
        self.assertIn("highlands", info["zone"])

    def test_case_insensitive(self):
        self.assertEqual(county_knowledge.lookup("NAIROBI"), county_knowledge.lookup("nairobi"))

    def test_unknown_county_returns_none(self):
        self.assertIsNone(county_knowledge.lookup("Atlantis"))


class TestMaizeDiagnosis(unittest.TestCase):
    def test_fall_armyworm_detection(self):
        inputs = base_inputs(symptoms={"holes_or_chewing", "visible_insects"})
        result = diagnosis.diagnose("maize", inputs)
        names = [c["name"] for c in result["candidates"]]
        self.assertIn("Fall Armyworm damage", names)
        fa = next(c for c in result["candidates"] if c["name"] == "Fall Armyworm damage")
        self.assertEqual(fa["confidence"], "likely")

    def test_nitrogen_deficiency_vs_drought(self):
        # Yellowing + no fertiliser + decent rainfall -> nitrogen deficiency, not drought
        inputs = base_inputs(symptoms={"yellowing_leaves"}, fertilizer_applied="none", rainfall="good")
        result = diagnosis.diagnose("maize", inputs)
        names = [c["name"] for c in result["candidates"]]
        self.assertIn("Nitrogen deficiency", names)
        self.assertNotIn("Drought / moisture stress", names)

    def test_drought_detection(self):
        inputs = base_inputs(symptoms={"yellowing_leaves", "wilting"}, rainfall="poor", irrigation="none",
                              fertilizer_applied="both")
        result = diagnosis.diagnose("maize", inputs)
        names = [c["name"] for c in result["candidates"]]
        self.assertIn("Drought / moisture stress", names)

    def test_striga_is_direct_observation_not_candidate(self):
        inputs = base_inputs(symptoms={"striga_present"})
        result = diagnosis.diagnose("maize", inputs)
        self.assertEqual(len(result["direct_observations"]), 1)
        self.assertEqual(result["direct_observations"][0]["name"], "Striga (witchweed) infestation")

    def test_no_symptoms_asks_for_info(self):
        inputs = base_inputs(symptoms=set())
        result = diagnosis.diagnose("maize", inputs)
        self.assertTrue(result["clarifying_questions"])
        self.assertEqual(result["candidates"], [])


class TestTomatoDiagnosis(unittest.TestCase):
    def test_bacterial_wilt_when_warm_and_green_wilting(self):
        inputs = base_inputs(symptoms={"wilting_green"}, temperature_c=28)
        result = diagnosis.diagnose("tomatoes", inputs)
        wilt = next(c for c in result["candidates"] if "wilt" in c["name"].lower())
        self.assertEqual(wilt["confidence"], "likely")

    def test_late_blight_on_rapid_collapse(self):
        inputs = base_inputs(symptoms={"rapid_leaf_collapse"}, rainfall="excessive", temperature_c=18)
        result = diagnosis.diagnose("tomatoes", inputs)
        names = [c["name"] for c in result["candidates"]]
        self.assertTrue(any("Late blight" in n for n in names))

    def test_tuta_absoluta_on_tunnels(self):
        inputs = base_inputs(symptoms={"holes_or_tunnels"})
        result = diagnosis.diagnose("tomatoes", inputs)
        names = [c["name"] for c in result["candidates"]]
        self.assertIn("Tomato leafminer (Tuta absoluta)", names)


class TestPotatoDiagnosis(unittest.TestCase):
    def test_late_blight_cool_wet(self):
        inputs = base_inputs(symptoms={"leaf_spots_watersoaked"}, rainfall="excessive", temperature_c=16)
        result = diagnosis.diagnose("potatoes", inputs)
        blight = next(c for c in result["candidates"] if "Late blight" in c["name"])
        self.assertEqual(blight["confidence"], "likely")

    def test_tuber_moth_on_tunnels(self):
        inputs = base_inputs(symptoms={"tuber_tunnels"})
        result = diagnosis.diagnose("potatoes", inputs)
        names = [c["name"] for c in result["candidates"]]
        self.assertIn("Potato tuber moth damage", names)


class TestBeanDiagnosis(unittest.TestCase):
    def test_root_rot_from_waterlogging(self):
        inputs = base_inputs(symptoms={"wilting", "root_discolouration"}, soil_condition="waterlogged")
        result = diagnosis.diagnose("beans", inputs)
        names = [c["name"] for c in result["candidates"]]
        self.assertTrue(any("Root rot" in n for n in names))


class TestYieldOutlook(unittest.TestCase):
    def test_good_conditions_no_issues(self):
        inputs = base_inputs(rainfall="good", soil_condition="well_drained", soil_type="loam",
                              fertilizer_applied="both")
        diag = diagnosis.diagnose("maize", inputs)
        outlook = diagnosis.yield_outlook(inputs, diag)
        self.assertIn(outlook["outlook"], {"Good", "Moderate"})

    def test_bad_conditions_with_likely_issue(self):
        inputs = base_inputs(rainfall="poor", soil_condition="dry_cracked", soil_type="sandy",
                              irrigation="none", fertilizer_applied="none",
                              symptoms={"holes_or_chewing", "visible_insects"})
        diag = diagnosis.diagnose("maize", inputs)
        outlook = diagnosis.yield_outlook(inputs, diag)
        self.assertEqual(outlook["outlook"], "Poor")


class TestGuidance(unittest.TestCase):
    def test_compile_guidance_structure(self):
        inputs = base_inputs()
        g = guidance.compile_guidance("potatoes", inputs)
        self.assertIn("soil_and_planting", g)
        self.assertIn("stage_info", g)
        self.assertTrue(len(g["fertilizer"]) >= 0)

    def test_no_fertilizer_flagged(self):
        inputs = base_inputs(fertilizer_applied="none")
        g = guidance.compile_guidance("maize", inputs)
        self.assertTrue(any("No fertiliser" in tip for tip in g["fertilizer"]))


class TestChatbot(unittest.TestCase):
    def build_context(self):
        inputs = base_inputs(symptoms={"holes_or_chewing", "visible_insects"}, rainfall="poor")
        diag = diagnosis.diagnose("maize", inputs)
        guide = guidance.compile_guidance("maize", inputs)
        outlook = diagnosis.yield_outlook(inputs, diag)
        return {
            "has_assessment": True,
            "crop": "maize",
            "crop_label": "Maize",
            "county": "nyeri",
            "county_info": county_knowledge.lookup("nyeri"),
            "diagnosis": diag,
            "guidance": guide,
            "yield_outlook": outlook,
        }

    def test_no_assessment(self):
        reply = chatbot.answer("what's wrong with my crop?", {"has_assessment": False})["reply"]
        self.assertIn("don't have a field assessment", reply)

    def test_pest_question_grounded(self):
        ctx = self.build_context()
        reply = chatbot.answer("What's wrong with my crop?", ctx)["reply"]
        self.assertIn("Fall Armyworm", reply)

    def test_harvest_question(self):
        ctx = self.build_context()
        reply = chatbot.answer("When should I harvest?", ctx)["reply"]
        self.assertTrue(len(reply) > 10)

    def test_local_area_question(self):
        ctx = self.build_context()
        reply = chatbot.answer("What about my area?", ctx)["reply"]
        self.assertIn("Nyeri", reply)


if __name__ == "__main__":
    unittest.main()
