"""
AGENT 2 — CLINICAL MONITORING AGENT
Evaluates vital signs and laboratory results, compares current vs previous,
identifies clinically significant changes, flags deterioration, and identifies
missing monitoring information.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from src.agents.base_agent import BaseAgent, AgentOutput


# Clinical significance thresholds for change detection
SIGNIFICANT_CHANGE_THRESHOLDS = {
    "egfr": {"absolute": 10, "percent": 15, "direction": "falling", "unit": "mL/min/1.73m²"},
    "hba1c": {"absolute": 0.5, "percent": 10, "direction": "both", "unit": "%"},
    "serum_creatinine": {"absolute": 0.3, "percent": 25, "direction": "rising", "unit": "mg/dL"},
    "uacr": {"absolute": 30, "percent": 30, "direction": "rising", "unit": "mg/g"},
    "systolic_bp": {"absolute": 20, "percent": 10, "direction": "both", "unit": "mmHg"},
    "diastolic_bp": {"absolute": 10, "percent": 10, "direction": "both", "unit": "mmHg"},
    "glucose": {"absolute": 50, "percent": 25, "direction": "both", "unit": "mg/dL"},
    "potassium": {"absolute": 0.5, "percent": 10, "direction": "both", "unit": "mEq/L"},
    "hemoglobin": {"absolute": 2.0, "percent": 15, "direction": "falling", "unit": "g/dL"},
}

# Critical value thresholds
CRITICAL_VALUES = {
    "egfr": {"low": 15, "critical_low": 10},
    "potassium": {"high": 5.5, "critical_high": 6.0, "low": 3.0, "critical_low": 2.5},
    "glucose": {"high": 400, "low": 54, "critical_low": 40},
    "systolic_bp": {"high": 180, "critical_high": 200, "low": 90},
    "hemoglobin": {"low": 7.0, "critical_low": 5.0},
}


class ClinicalMonitoringAgent(BaseAgent):

    def __init__(self):
        super().__init__(name="ClinicalMonitoringAgent", version="1.0.0")

    def get_system_instructions(self) -> str:
        return (
            "You are the Clinical Monitoring Agent. Your role is to monitor vital signs "
            "and laboratory results for clinically significant changes. Compare current "
            "values against previous readings and identify trends that suggest deterioration "
            "or improvement. Flag critical values and missing monitoring data. "
            "NEVER diagnose or recommend treatment — only observe and flag."
        )

    def get_required_inputs(self) -> list[str]:
        return ["labs"]

    def get_data_access_scope(self) -> dict:
        return {
            "allowed_fields": ["meta", "labs", "clinical_flags"],
            "denied_fields": ["active_medications"],
        }

    def execute_deterministic(self, twin_state: dict) -> AgentOutput:
        output = AgentOutput(self.name, self.version)
        labs = twin_state.get("labs", {})
        alerts_generated = 0

        for lab_name, lab_data in labs.items():
            latest = lab_data.get("latest_value")
            previous = lab_data.get("previous_value")
            trend = lab_data.get("trend", "insufficient_data")
            total_readings = lab_data.get("total_readings", 0)

            # --- Critical value detection ---
            if latest is not None and lab_name in CRITICAL_VALUES:
                crit = CRITICAL_VALUES[lab_name]
                if "critical_high" in crit and latest >= crit["critical_high"]:
                    output.add_alert(
                        alert_type=f"critical_high_{lab_name}",
                        message=f"{lab_name.upper()} = {latest} (CRITICAL HIGH, threshold: {crit['critical_high']})",
                        severity="critical",
                        action_required="IMMEDIATE_REVIEW",
                    )
                    alerts_generated += 1
                elif "high" in crit and latest >= crit["high"]:
                    output.add_alert(
                        alert_type=f"high_{lab_name}",
                        message=f"{lab_name.upper()} = {latest} (elevated, threshold: {crit['high']})",
                        severity="high",
                        action_required="REVIEW_REQUIRED",
                    )
                    alerts_generated += 1

                if "critical_low" in crit and latest <= crit["critical_low"]:
                    output.add_alert(
                        alert_type=f"critical_low_{lab_name}",
                        message=f"{lab_name.upper()} = {latest} (CRITICAL LOW, threshold: {crit['critical_low']})",
                        severity="critical",
                        action_required="IMMEDIATE_REVIEW",
                    )
                    alerts_generated += 1
                elif "low" in crit and latest <= crit["low"]:
                    output.add_alert(
                        alert_type=f"low_{lab_name}",
                        message=f"{lab_name.upper()} = {latest} (low, threshold: {crit['low']})",
                        severity="high",
                        action_required="REVIEW_REQUIRED",
                    )
                    alerts_generated += 1

            # --- Significant change detection ---
            if latest is not None and previous is not None and lab_name in SIGNIFICANT_CHANGE_THRESHOLDS:
                thresh = SIGNIFICANT_CHANGE_THRESHOLDS[lab_name]
                abs_change = latest - previous
                pct_change = (abs_change / abs(previous) * 100) if previous != 0 else 0

                significant = False
                direction = "rising" if abs_change > 0 else "falling"

                if abs(abs_change) >= thresh["absolute"] or abs(pct_change) >= thresh["percent"]:
                    if thresh["direction"] == "both":
                        significant = True
                    elif thresh["direction"] == direction:
                        significant = True

                if significant:
                    output.add_finding(
                        category="significant_change",
                        description=(
                            f"{lab_name.upper()}: {previous} → {latest} "
                            f"({direction}, Δ {abs_change:+.1f} {thresh['unit']}, {pct_change:+.1f}%)"
                        ),
                        severity="high" if abs(pct_change) >= thresh["percent"] * 1.5 else "moderate",
                        evidence={
                            "lab": lab_name,
                            "previous": previous,
                            "current": latest,
                            "change": round(abs_change, 2),
                            "percent_change": round(pct_change, 1),
                            "direction": direction,
                        },
                    )

            # --- Trend analysis ---
            if trend == "falling" and lab_name in ["egfr", "hemoglobin"]:
                output.add_finding(
                    category="declining_trend",
                    description=f"{lab_name.upper()} showing declining trend over {total_readings} readings",
                    severity="high" if lab_name == "egfr" else "moderate",
                )
            elif trend == "rising" and lab_name in ["serum_creatinine", "uacr", "glucose", "potassium"]:
                output.add_finding(
                    category="rising_trend",
                    description=f"{lab_name.upper()} showing rising trend over {total_readings} readings",
                    severity="high" if lab_name in ["serum_creatinine", "potassium"] else "moderate",
                )

            # --- Missing data ---
            if latest is None:
                output.add_data_gap(
                    missing_item=lab_name.upper(),
                    impact=f"Cannot monitor {lab_name} — no readings available",
                    severity="high" if lab_name in ["egfr", "hba1c", "serum_creatinine"] else "warning",
                )
            elif total_readings < 2:
                output.add_data_gap(
                    missing_item=f"{lab_name.upper()} (single reading only)",
                    impact="Cannot determine trend — only one reading available",
                    severity="info",
                )

        # Overall monitoring summary
        output.add_finding(
            category="monitoring_summary",
            description=f"Monitoring complete: {alerts_generated} alerts generated across {len(labs)} parameters",
            severity="info",
        )

        # Confidence: based on how many labs have enough data for trend analysis
        labs_with_trends = sum(1 for v in labs.values() if v.get("total_readings", 0) >= 2)
        output.confidence_score = labs_with_trends / max(len(labs), 1)

        return output
