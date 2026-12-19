"""Self-contained teaching rules for synthetic CKD classification exercises.

This module is educational software, not a clinical calculator or decision aid.
It deliberately separates GFR category from the criteria for CKD.
No network, database, or third-party dependency is required.
"""

from __future__ import annotations

from typing import Any, Optional


def classify_gfr_category(egfr: Optional[float]) -> dict[str, Any]:
    """Return a GFR category only; do not infer a CKD diagnosis from it."""
    if egfr is None:
        return {"gfr_category": "Unknown", "label": "eGFR not available", "egfr": None}
    try:
        value = float(egfr)
    except (TypeError, ValueError):
        return {"gfr_category": "Unknown", "label": "Invalid eGFR value", "egfr": egfr}
    if value < 0:
        return {"gfr_category": "Unknown", "label": "eGFR cannot be negative", "egfr": value}
    if value >= 90:
        category, label = "G1", "Normal or high"
    elif value >= 60:
        category, label = "G2", "Mildly decreased"
    elif value >= 45:
        category, label = "G3a", "Mildly to moderately decreased"
    elif value >= 30:
        category, label = "G3b", "Moderately to severely decreased"
    elif value >= 15:
        category, label = "G4", "Severely decreased"
    else:
        category, label = "G5", "Kidney failure"
    return {"gfr_category": category, "label": label, "egfr": value}


def assess_ckd_criteria(
    egfr: Optional[float],
    *,
    kidney_damage_marker_present: Optional[bool],
    abnormality_duration_months: Optional[float],
) -> dict[str, Any]:
    """Assess whether supplied synthetic facts meet the chronicity/evidence logic.

    A qualifying marker or eGFR <60 must persist for at least 3 months.
    Unknown inputs remain indeterminate; absence of data is not treated as
    evidence that a marker is absent.
    """
    try:
        value = None if egfr is None else float(egfr)
    except (TypeError, ValueError):
        value = None

    if abnormality_duration_months is None:
        chronic = None
    else:
        try:
            chronic = float(abnormality_duration_months) >= 3
        except (TypeError, ValueError):
            chronic = None

    low_gfr = None if value is None else value < 60
    if low_gfr is True and chronic is True:
        criteria_met = True
        rationale = "eGFR <60 is reported as persistent for at least 3 months."
    elif kidney_damage_marker_present is True and chronic is True:
        criteria_met = True
        rationale = "A kidney-damage marker is reported as persistent for at least 3 months."
    elif chronic is False:
        criteria_met = False
        rationale = "The supplied abnormality duration is less than 3 months."
    elif low_gfr is False and kidney_damage_marker_present is False:
        criteria_met = False
        rationale = "No qualifying marker or eGFR <60 is reported in the supplied synthetic inputs."
    else:
        criteria_met = None
        rationale = "Insufficient information to determine chronicity and/or qualifying kidney damage."

    return {
        "ckd_criteria_status": (
            "criteria_met" if criteria_met is True
            else "criteria_not_met_on_supplied_data" if criteria_met is False
            else "indeterminate"
        ),
        "gfr_category": classify_gfr_category(value)["gfr_category"],
        "low_gfr_threshold_met": low_gfr,
        "chronicity_at_least_3_months": chronic,
        "kidney_damage_marker_present": kidney_damage_marker_present,
        "rationale": rationale,
        "diagnosis_authorized": False,
    }


def review_synthetic_case(case: dict[str, Any]) -> dict[str, Any]:
    """Return a bounded educational review; never generates treatment advice."""
    labs = case.get("labs", {}) if isinstance(case, dict) else {}
    egfr = labs.get("egfr")
    status = assess_ckd_criteria(
        egfr,
        kidney_damage_marker_present=case.get("kidney_damage_marker_present"),
        abnormality_duration_months=case.get("abnormality_duration_months"),
    )
    return {
        "scope": "synthetic_educational_only",
        "gfr": classify_gfr_category(egfr),
        "ckd_criteria": status,
        "medication_actions": [],
        "disclaimer": (
            "Educational research output only; not for real-patient care. "
            "Independent clinical and regulatory validation has not been established."
        ),
    }
