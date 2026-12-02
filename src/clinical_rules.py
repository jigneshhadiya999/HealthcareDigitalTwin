"""
Clinical Rule Engine for T2DM + CKD Digital Twin.
Deterministic rules for CKD staging, medication-renal safety checks,
and clinical flag generation. No LLM involvement — pure rule-based logic.
"""

from datetime import datetime, timedelta
from typing import Any, Optional
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config.settings import CKD_STAGES, HBA1C_THRESHOLDS, RENAL_DOSE_REVIEW_RULES, LOINC_CODES


def classify_ckd_stage(egfr_value: Optional[float]) -> dict:
    """Classify CKD stage based on eGFR value (KDIGO 2012 guidelines)."""
    if egfr_value is None:
        return {"stage": "Unknown", "label": "eGFR not available", "egfr": None}
    for stage, thresholds in CKD_STAGES.items():
        if thresholds["min_egfr"] <= egfr_value <= thresholds["max_egfr"]:
            return {"stage": stage, "label": thresholds["label"], "egfr": egfr_value}
    return {"stage": "Unknown", "label": "eGFR out of range", "egfr": egfr_value}


def classify_hba1c(hba1c_value: Optional[float]) -> dict:
    """Classify glycemic control based on HbA1c."""
    if hba1c_value is None:
        return {"classification": "Unknown", "hba1c": None}
    if hba1c_value >= HBA1C_THRESHOLDS["poorly_controlled"]["min"]:
        return {"classification": "Poorly controlled diabetes", "hba1c": hba1c_value, "alert": True}
    if hba1c_value >= HBA1C_THRESHOLDS["diabetes"]["min"]:
        return {"classification": "Diabetes", "hba1c": hba1c_value, "alert": False}
    if hba1c_value >= HBA1C_THRESHOLDS["prediabetes"]["min"]:
        return {"classification": "Prediabetes", "hba1c": hba1c_value, "alert": False}
    return {"classification": "Normal", "hba1c": hba1c_value, "alert": False}


def compute_trend(values: list[dict]) -> str:
    """
    Compute trend direction from a list of {value, date} dicts ordered by date.
    Returns: 'rising', 'falling', 'stable', or 'insufficient_data'.
    """
    numeric = [v for v in values if v.get("value") is not None]
    if len(numeric) < 2:
        return "insufficient_data"
    recent = numeric[-1]["value"]
    previous = numeric[-2]["value"]
    if previous == 0:
        return "stable"
    pct_change = ((recent - previous) / abs(previous)) * 100
    if pct_change > 5:
        return "rising"
    elif pct_change < -5:
        return "falling"
    return "stable"


def check_egfr_alerts(egfr_value: Optional[float], egfr_trend: str) -> list[dict]:
    """Generate eGFR-related clinical alerts."""
    alerts = []
    if egfr_value is None:
        alerts.append({
            "type": "missing_data",
            "severity": "warning",
            "message": "eGFR value not available — renal function cannot be assessed"
        })
        return alerts
    if egfr_value < 15:
        alerts.append({
            "type": "critical_egfr",
            "severity": "critical",
            "message": f"eGFR {egfr_value:.1f} — Stage G5 kidney failure. Nephrology referral urgent."
        })
    elif egfr_value < 30:
        alerts.append({
            "type": "low_egfr",
            "severity": "high",
            "message": f"eGFR {egfr_value:.1f} — Stage G4. Multiple medication adjustments likely needed."
        })
    elif egfr_value < 45:
        alerts.append({
            "type": "moderate_egfr",
            "severity": "moderate",
            "message": f"eGFR {egfr_value:.1f} — Stage G3b. Review metformin dosing and nephrotoxic agents."
        })
    if egfr_trend == "falling":
        alerts.append({
            "type": "declining_egfr",
            "severity": "high",
            "message": "eGFR trending downward — assess for rapid progression (>5 mL/min/1.73m²/year)."
        })
    return alerts


def check_albuminuria_alerts(uacr_value: Optional[float]) -> list[dict]:
    """Generate albuminuria alerts based on UACR."""
    alerts = []
    if uacr_value is None:
        return alerts
    if uacr_value >= 300:
        alerts.append({
            "type": "severe_albuminuria",
            "severity": "high",
            "message": f"UACR {uacr_value:.0f} mg/g — severely increased albuminuria (A3). Optimize RAAS blockade."
        })
    elif uacr_value >= 30:
        alerts.append({
            "type": "moderate_albuminuria",
            "severity": "moderate",
            "message": f"UACR {uacr_value:.0f} mg/g — moderately increased albuminuria (A2). Consider ACEi/ARB if not on one."
        })
    return alerts


def check_medication_renal_safety(
    medications: list[dict],
    egfr_value: Optional[float]
) -> list[dict]:
    """
    Check active medications against renal safety rules.
    Returns list of safety flags (review prompts, NOT autonomous prescriptions).
    """
    flags = []
    if egfr_value is None:
        return flags

    med_name_lower_set = set()
    for med in medications:
        display = (med.get("display") or "").lower()
        code = (med.get("code") or "").lower()
        med_name_lower_set.add(display)
        med_name_lower_set.add(code)

    # Check metformin
    metformin_rule = RENAL_DOSE_REVIEW_RULES["metformin"]
    has_metformin = any("metformin" in m for m in med_name_lower_set)
    if has_metformin:
        if egfr_value < metformin_rule["egfr_contraindicated_below"]:
            flags.append({
                "drug": "Metformin",
                "severity": "critical",
                "flag": "contraindicated",
                "message": f"Metformin contraindicated at eGFR {egfr_value:.0f} (< {metformin_rule['egfr_contraindicated_below']}). Review for discontinuation.",
                "rule": metformin_rule["note"],
            })
        elif egfr_value < metformin_rule["egfr_caution_below"]:
            flags.append({
                "drug": "Metformin",
                "severity": "moderate",
                "flag": "dose_review",
                "message": f"Metformin dose review recommended at eGFR {egfr_value:.0f} (< {metformin_rule['egfr_caution_below']}). Consider dose reduction.",
                "rule": metformin_rule["note"],
            })

    # Check SGLT2 inhibitors
    sglt2_rule = RENAL_DOSE_REVIEW_RULES["sglt2i"]
    sglt2_keywords = ["sglt2", "empagliflozin", "dapagliflozin", "canagliflozin", "ertugliflozin"]
    has_sglt2 = any(any(kw in m for kw in sglt2_keywords) for m in med_name_lower_set)
    if has_sglt2 and egfr_value < sglt2_rule["egfr_discontinue_below"]:
        flags.append({
            "drug": "SGLT2 inhibitor",
            "severity": "high",
            "flag": "discontinuation_review",
            "message": f"SGLT2i review needed at eGFR {egfr_value:.0f} (< {sglt2_rule['egfr_discontinue_below']}). Assess benefit vs risk.",
            "rule": sglt2_rule["note"],
        })

    # Check NSAIDs
    nsaid_rule = RENAL_DOSE_REVIEW_RULES["nsaid"]
    nsaid_keywords = ["nsaid", "ibuprofen", "naproxen", "diclofenac", "indomethacin", "celecoxib"]
    has_nsaid = any(any(kw in m for kw in nsaid_keywords) for m in med_name_lower_set)
    if has_nsaid:
        if egfr_value < nsaid_rule["egfr_avoid_below"]:
            flags.append({
                "drug": "NSAID",
                "severity": "critical",
                "flag": "avoid",
                "message": f"NSAID should be avoided at eGFR {egfr_value:.0f} (< {nsaid_rule['egfr_avoid_below']}). High risk of acute kidney injury.",
                "rule": nsaid_rule["note"],
            })
        elif egfr_value < 60:
            flags.append({
                "drug": "NSAID",
                "severity": "moderate",
                "flag": "caution",
                "message": f"NSAID use with caution at eGFR {egfr_value:.0f} (< 60). Monitor renal function.",
                "rule": nsaid_rule["note"],
            })

    return flags


def check_data_staleness(
    effective_date: Optional[str],
    max_age_days: int = 90,
    lab_name: str = "Lab"
) -> Optional[dict]:
    """Flag stale or missing lab data."""
    if effective_date is None:
        return {
            "type": "missing_timestamp",
            "severity": "warning",
            "message": f"{lab_name}: no effective date available"
        }
    try:
        if isinstance(effective_date, str):
            dt = datetime.fromisoformat(effective_date.replace("Z", "+00:00"))
        else:
            dt = effective_date
        age = datetime.now(dt.tzinfo) - dt if dt.tzinfo else datetime.now() - dt
        if age.days > max_age_days:
            return {
                "type": "stale_data",
                "severity": "warning",
                "message": f"{lab_name}: last result is {age.days} days old (threshold: {max_age_days} days)"
            }
    except (ValueError, TypeError):
        return {
            "type": "invalid_timestamp",
            "severity": "warning",
            "message": f"{lab_name}: could not parse effective date"
        }
    return None


def generate_all_clinical_flags(twin_state: dict) -> list[dict]:
    """
    Generate all clinical flags for a digital twin state.
    Aggregates CKD alerts, medication safety flags, and data quality flags.
    """
    all_flags = []

    # eGFR alerts
    egfr_data = twin_state.get("labs", {}).get("egfr", {})
    egfr_val = egfr_data.get("latest_value")
    egfr_trend = egfr_data.get("trend", "insufficient_data")
    all_flags.extend(check_egfr_alerts(egfr_val, egfr_trend))

    # Albuminuria alerts
    uacr_data = twin_state.get("labs", {}).get("uacr", {})
    uacr_val = uacr_data.get("latest_value")
    all_flags.extend(check_albuminuria_alerts(uacr_val))

    # Medication safety
    medications = twin_state.get("active_medications", [])
    all_flags.extend(check_medication_renal_safety(medications, egfr_val))

    # Data staleness checks
    for lab_key in ["egfr", "hba1c", "uacr", "serum_creatinine"]:
        lab_data = twin_state.get("labs", {}).get(lab_key, {})
        staleness = check_data_staleness(
            lab_data.get("latest_date"),
            max_age_days=90,
            lab_name=lab_key.upper()
        )
        if staleness:
            all_flags.append(staleness)

    return all_flags
