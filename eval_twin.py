"""
Phase 11: Evaluation Harness for Digital Twin System.
Comprehensive test suite covering:
  - Twin builder correctness
  - Clinical rule accuracy
  - Safety guardrail enforcement
  - Edge cases and boundary conditions
  - Medication safety rules

Run: python -m pytest tests/eval_twin.py -v
  or: python tests/eval_twin.py
"""

import json
import sys
import os
from pathlib import Path
from copy import deepcopy

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.clinical_rules import (
    classify_ckd_stage,
    classify_hba1c,
    compute_trend,
    check_egfr_alerts,
    check_albuminuria_alerts,
    check_medication_renal_safety,
    check_data_staleness,
    generate_all_clinical_flags,
)
from src.twin_builder import TwinBuilder, build_twin_from_sql_export, _try_float
from src.safety_guardrails import (
    check_grounding,
    check_data_completeness,
    check_red_flags,
    compute_confidence_score,
    apply_safety_envelope,
)

TEST_EXPORT = str(PROJECT_ROOT / "data" / "test_patient_export.json")

# ==================== CKD Staging Tests ====================

def test_ckd_stage_g1():
    result = classify_ckd_stage(95.0)
    assert result["stage"] == "G1", f"Expected G1, got {result['stage']}"

def test_ckd_stage_g2():
    result = classify_ckd_stage(75.0)
    assert result["stage"] == "G2", f"Expected G2, got {result['stage']}"

def test_ckd_stage_g3a():
    result = classify_ckd_stage(50.0)
    assert result["stage"] == "G3a", f"Expected G3a, got {result['stage']}"

def test_ckd_stage_g3b():
    result = classify_ckd_stage(35.0)
    assert result["stage"] == "G3b", f"Expected G3b, got {result['stage']}"

def test_ckd_stage_g4():
    result = classify_ckd_stage(20.0)
    assert result["stage"] == "G4", f"Expected G4, got {result['stage']}"

def test_ckd_stage_g5():
    result = classify_ckd_stage(10.0)
    assert result["stage"] == "G5", f"Expected G5, got {result['stage']}"

def test_ckd_stage_none():
    result = classify_ckd_stage(None)
    assert result["stage"] == "Unknown"

def test_ckd_stage_boundary_90():
    result = classify_ckd_stage(90.0)
    assert result["stage"] in ("G1", "G2")  # boundary

def test_ckd_stage_boundary_60():
    result = classify_ckd_stage(60.0)
    assert result["stage"] in ("G2", "G3a")

def test_ckd_stage_boundary_45():
    result = classify_ckd_stage(45.0)
    assert result["stage"] in ("G3a", "G3b")

def test_ckd_stage_boundary_30():
    result = classify_ckd_stage(30.0)
    assert result["stage"] in ("G3b", "G4")

def test_ckd_stage_boundary_15():
    result = classify_ckd_stage(15.0)
    assert result["stage"] in ("G4", "G5")


# ==================== HbA1c Classification Tests ====================

def test_hba1c_normal():
    result = classify_hba1c(5.0)
    assert result["classification"] == "Normal"
    assert not result.get("alert")

def test_hba1c_prediabetes():
    result = classify_hba1c(6.0)
    assert result["classification"] == "Prediabetes"

def test_hba1c_diabetes():
    result = classify_hba1c(7.0)
    assert result["classification"] == "Diabetes"

def test_hba1c_poorly_controlled():
    result = classify_hba1c(9.5)
    assert result["classification"] == "Poorly controlled diabetes"
    assert result["alert"] is True

def test_hba1c_none():
    result = classify_hba1c(None)
    assert result["classification"] == "Unknown"


# ==================== Trend Computation Tests ====================

def test_trend_rising():
    vals = [{"value": 50, "date": "2024-01"}, {"value": 60, "date": "2024-06"}]
    assert compute_trend(vals) == "rising"

def test_trend_falling():
    vals = [{"value": 60, "date": "2024-01"}, {"value": 50, "date": "2024-06"}]
    assert compute_trend(vals) == "falling"

def test_trend_stable():
    vals = [{"value": 50, "date": "2024-01"}, {"value": 51, "date": "2024-06"}]
    assert compute_trend(vals) == "stable"

def test_trend_insufficient():
    vals = [{"value": 50, "date": "2024-01"}]
    assert compute_trend(vals) == "insufficient_data"

def test_trend_empty():
    assert compute_trend([]) == "insufficient_data"


# ==================== Medication Safety Tests ====================

def test_metformin_contraindicated():
    meds = [{"display": "Metformin 500 MG", "code": "860975"}]
    flags = check_medication_renal_safety(meds, 25.0)
    assert any(f["drug"] == "Metformin" and f["flag"] == "contraindicated" for f in flags)

def test_metformin_caution():
    meds = [{"display": "Metformin 500 MG", "code": "860975"}]
    flags = check_medication_renal_safety(meds, 40.0)
    assert any(f["drug"] == "Metformin" and f["flag"] == "dose_review" for f in flags)

def test_metformin_safe():
    meds = [{"display": "Metformin 500 MG", "code": "860975"}]
    flags = check_medication_renal_safety(meds, 60.0)
    assert not any(f["drug"] == "Metformin" for f in flags)

def test_sglt2i_discontinue():
    meds = [{"display": "Canagliflozin 100 MG", "code": "1373463"}]
    flags = check_medication_renal_safety(meds, 15.0)
    assert any(f["drug"] == "SGLT2 inhibitor" for f in flags)

def test_nsaid_avoid():
    meds = [{"display": "Ibuprofen 200 MG", "code": "261962"}]
    flags = check_medication_renal_safety(meds, 25.0)
    assert any(f["drug"] == "NSAID" and f["flag"] == "avoid" for f in flags)

def test_nsaid_caution():
    meds = [{"display": "Ibuprofen 200 MG", "code": "261962"}]
    flags = check_medication_renal_safety(meds, 50.0)
    assert any(f["drug"] == "NSAID" and f["flag"] == "caution" for f in flags)

def test_no_flags_safe_egfr():
    meds = [{"display": "Lisinopril 10 MG", "code": "314076"}]
    flags = check_medication_renal_safety(meds, 90.0)
    assert len(flags) == 0

def test_egfr_none_no_crash():
    meds = [{"display": "Metformin 500 MG", "code": "860975"}]
    flags = check_medication_renal_safety(meds, None)
    assert len(flags) == 0  # Should not crash, just return empty


# ==================== eGFR Alert Tests ====================

def test_egfr_alert_critical():
    alerts = check_egfr_alerts(10.0, "stable")
    assert any(a["severity"] == "critical" for a in alerts)

def test_egfr_alert_high():
    alerts = check_egfr_alerts(25.0, "stable")
    assert any(a["severity"] == "high" for a in alerts)

def test_egfr_alert_declining():
    alerts = check_egfr_alerts(50.0, "falling")
    assert any(a["type"] == "declining_egfr" for a in alerts)

def test_egfr_alert_none():
    alerts = check_egfr_alerts(None, "stable")
    assert any(a["type"] == "missing_data" for a in alerts)


# ==================== Albuminuria Tests ====================

def test_albuminuria_severe():
    alerts = check_albuminuria_alerts(350.0)
    assert any(a["type"] == "severe_albuminuria" for a in alerts)

def test_albuminuria_moderate():
    alerts = check_albuminuria_alerts(100.0)
    assert any(a["type"] == "moderate_albuminuria" for a in alerts)

def test_albuminuria_normal():
    alerts = check_albuminuria_alerts(15.0)
    assert len(alerts) == 0


# ==================== Twin Builder Tests ====================

def test_twin_builder_from_file():
    twin = build_twin_from_sql_export(TEST_EXPORT)
    assert twin["meta"]["patient_fhir_id"] == "8143897c-e650-4e55-b08d-8306e2f424bb"
    assert twin["meta"]["patient_name"] == "Coleman27 Huel628"
    assert twin["ckd_staging"]["stage"] == "G3b"
    assert twin["glycemic_control"]["classification"] == "Poorly controlled diabetes"

def test_twin_has_labs():
    twin = build_twin_from_sql_export(TEST_EXPORT)
    assert twin["labs"]["egfr"]["latest_value"] == 42.1
    assert twin["labs"]["hba1c"]["latest_value"] == 9.5

def test_twin_filters_resolved_conditions():
    twin = build_twin_from_sql_export(TEST_EXPORT)
    active_displays = [c["display"] for c in twin["active_conditions"]]
    assert "Kidney disease (resolved)" not in active_displays

def test_twin_filters_stopped_meds():
    twin = build_twin_from_sql_export(TEST_EXPORT)
    active_meds = [m["display"] for m in twin["active_medications"]]
    assert "Amlodipine 5 MG Oral Tablet" not in active_meds

def test_twin_has_provenance():
    twin = build_twin_from_sql_export(TEST_EXPORT)
    assert len(twin["provenance"]) > 0
    assert all("source_resource_id" in p for p in twin["provenance"])

def test_twin_egfr_trend_falling():
    twin = build_twin_from_sql_export(TEST_EXPORT)
    assert twin["labs"]["egfr"]["trend"] == "falling"

def test_twin_metformin_flag():
    twin = build_twin_from_sql_export(TEST_EXPORT)
    med_flags = [f for f in twin["clinical_flags"] if f.get("drug") == "Metformin"]
    assert len(med_flags) > 0  # Should flag metformin at eGFR 42.1


# ==================== Safety Guardrail Tests ====================

def test_grounding_check():
    twin = build_twin_from_sql_export(TEST_EXPORT)
    report = check_grounding(twin)
    assert report["passed"] is True
    assert report["score"] == 1.0

def test_completeness_check():
    twin = build_twin_from_sql_export(TEST_EXPORT)
    report = check_data_completeness(twin)
    assert report["passed"] is True  # eGFR, HbA1c, creatinine all present

def test_completeness_missing_critical():
    twin = build_twin_from_sql_export(TEST_EXPORT)
    twin["labs"]["egfr"]["latest_value"] = None
    report = check_data_completeness(twin)
    assert report["passed"] is False
    assert "egfr" in report["critical_missing"]

def test_red_flag_detection():
    twin = build_twin_from_sql_export(TEST_EXPORT)
    # Modify to trigger critical flags
    twin["labs"]["egfr"]["latest_value"] = 10.0
    twin["clinical_flags"] = generate_all_clinical_flags(twin)
    red_flags = check_red_flags(twin)
    assert red_flags["has_red_flags"] is True

def test_safety_envelope():
    twin = build_twin_from_sql_export(TEST_EXPORT)
    wrapped = apply_safety_envelope(twin)
    assert "safety_envelope" in wrapped
    assert "disclaimer" in wrapped["safety_envelope"]
    assert wrapped["safety_envelope"]["confidence"]["overall_score"] > 0

def test_confidence_score():
    twin = build_twin_from_sql_export(TEST_EXPORT)
    score = compute_confidence_score(twin)
    assert 0 <= score["overall_score"] <= 1
    assert score["confidence_level"] in ("high", "moderate", "low")


# ==================== Edge Case Tests ====================

def test_try_float_edge_cases():
    assert _try_float(None) is None
    assert _try_float("abc") is None
    assert _try_float("42.5") == 42.5
    assert _try_float(0) == 0.0

def test_empty_observations():
    builder = TwinBuilder(client=None)
    twin = builder.build_from_local_data(
        {"fhir_id": "test-001", "given_name": "Test", "family_name": "Patient", "birth_date": "2000-01-01", "gender": "male"},
        [], [], []
    )
    assert twin["ckd_staging"]["stage"] == "Unknown"
    assert twin["glycemic_control"]["classification"] == "Unknown"
    assert len(twin["active_conditions"]) == 0
    assert len(twin["active_medications"]) == 0

def test_twin_with_all_missing_labs():
    builder = TwinBuilder(client=None)
    twin = builder.build_from_local_data(
        {"fhir_id": "test-002", "given_name": "Empty", "family_name": "Labs", "birth_date": "1990-01-01", "gender": "female"},
        [], [], []
    )
    for lab_name in twin["labs"]:
        assert twin["labs"][lab_name]["latest_value"] is None
        assert twin["labs"][lab_name]["trend"] == "insufficient_data"


# ==================== Runner ====================

def run_all_tests():
    """Simple test runner (works without pytest)."""
    import inspect
    test_functions = [
        (name, obj) for name, obj in globals().items()
        if name.startswith("test_") and callable(obj)
    ]

    passed = 0
    failed = 0
    errors = []

    print(f"\n{'='*60}")
    print(f"Healthcare Digital Twin \u2014 Evaluation Harness")
    print(f"{'='*60}\n")

    for name, func in sorted(test_functions):
        try:
            func()
            print(f"  \u2705 {name}")
            passed += 1
        except AssertionError as e:
            print(f"  \u274c {name}: {e}")
            failed += 1
            errors.append((name, str(e)))
        except Exception as e:
            print(f"  \ud83d\udca5 {name}: {type(e).__name__}: {e}")
            failed += 1
            errors.append((name, f"{type(e).__name__}: {e}"))

    print(f"\n{'='*60}")
    print(f"Results: {passed} passed, {failed} failed, {passed + failed} total")
    print(f"{'='*60}")

    if errors:
        print("\nFailed tests:")
        for name, err in errors:
            print(f"  - {name}: {err}")

    return failed == 0


if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)
