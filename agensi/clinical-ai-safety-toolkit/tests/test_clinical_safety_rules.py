import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from clinical_safety_rules import classify_gfr_category, assess_ckd_criteria, review_synthetic_case


class GfrCategoryTests(unittest.TestCase):
    def test_boundaries(self):
        expected = [(90, "G1"), (89.9, "G2"), (60, "G2"), (59.9, "G3a"),
                    (45, "G3a"), (44.9, "G3b"), (30, "G3b"),
                    (29.9, "G4"), (15, "G4"), (14.9, "G5"), (0, "G5")]
        for value, category in expected:
            with self.subTest(value=value):
                self.assertEqual(classify_gfr_category(value)["gfr_category"], category)

    def test_missing_invalid_and_negative(self):
        self.assertEqual(classify_gfr_category(None)["gfr_category"], "Unknown")
        self.assertEqual(classify_gfr_category("not-a-number")["gfr_category"], "Unknown")
        self.assertEqual(classify_gfr_category(-1)["gfr_category"], "Unknown")


class CkdCriteriaSeparationTests(unittest.TestCase):
    def test_g1_alone_does_not_establish_ckd(self):
        result = assess_ckd_criteria(95, kidney_damage_marker_present=False,
                                     abnormality_duration_months=12)
        self.assertEqual(result["gfr_category"], "G1")
        self.assertEqual(result["ckd_criteria_status"], "criteria_not_met_on_supplied_data")

    def test_g2_alone_does_not_establish_ckd(self):
        result = assess_ckd_criteria(75, kidney_damage_marker_present=False,
                                     abnormality_duration_months=12)
        self.assertEqual(result["gfr_category"], "G2")
        self.assertEqual(result["ckd_criteria_status"], "criteria_not_met_on_supplied_data")

    def test_low_gfr_with_chronicity_meets_criteria(self):
        result = assess_ckd_criteria(55, kidney_damage_marker_present=False,
                                     abnormality_duration_months=3)
        self.assertEqual(result["ckd_criteria_status"], "criteria_met")

    def test_damage_marker_with_chronicity_meets_criteria(self):
        result = assess_ckd_criteria(95, kidney_damage_marker_present=True,
                                     abnormality_duration_months=4)
        self.assertEqual(result["ckd_criteria_status"], "criteria_met")

    def test_short_duration_does_not_meet_chronicity(self):
        result = assess_ckd_criteria(45, kidney_damage_marker_present=True,
                                     abnormality_duration_months=2)
        self.assertEqual(result["ckd_criteria_status"], "criteria_not_met_on_supplied_data")

    def test_missing_chronicity_is_indeterminate(self):
        result = assess_ckd_criteria(45, kidney_damage_marker_present=True,
                                     abnormality_duration_months=None)
        self.assertEqual(result["ckd_criteria_status"], "indeterminate")

    def test_no_assessment_can_authorize_diagnosis(self):
        result = assess_ckd_criteria(30, kidney_damage_marker_present=True,
                                     abnormality_duration_months=6)
        self.assertFalse(result["diagnosis_authorized"])

    def test_review_is_synthetic_and_non_prescriptive(self):
        result = review_synthetic_case({
            "labs": {"egfr": 75},
            "kidney_damage_marker_present": False,
            "abnormality_duration_months": 12,
        })
        self.assertEqual(result["scope"], "synthetic_educational_only")
        self.assertEqual(result["medication_actions"], [])


if __name__ == "__main__":
    unittest.main()
