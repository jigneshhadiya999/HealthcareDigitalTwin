"""
AGENT 3 — MEDICATION SAFETY AGENT
Reviews medication list, identifies allergies, evaluates interactions,
renal-function-related concerns, and unsafe medication recommendations.
Clearly distinguishes known from missing information.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from src.agents.base_agent import BaseAgent, AgentOutput
from src.clinical_rules import check_medication_renal_safety


# Known drug interactions relevant to T2DM + CKD
DRUG_INTERACTIONS = {
    ("metformin", "contrast_dye"): {
        "severity": "high",
        "description": "Metformin should be held before and after IV contrast administration (risk of lactic acidosis)",
    },
    ("ace_inhibitor", "potassium_supplement"): {
        "severity": "high",
        "description": "ACE inhibitor + potassium supplementation increases hyperkalemia risk",
    },
    ("ace_inhibitor", "nsaid"): {
        "severity": "high",
        "description": "ACE inhibitor + NSAID combination increases risk of acute kidney injury and reduces antihypertensive effect",
    },
    ("sglt2i", "loop_diuretic"): {
        "severity": "moderate",
        "description": "SGLT2 inhibitor + loop diuretic may increase dehydration risk; monitor volume status",
    },
    ("metformin", "alcohol"): {
        "severity": "moderate",
        "description": "Metformin + alcohol use increases lactic acidosis risk",
    },
    ("insulin", "sulfonylurea"): {
        "severity": "moderate",
        "description": "Insulin + sulfonylurea combination increases hypoglycemia risk",
    },
}

# Drug class keywords for matching
DRUG_CLASS_KEYWORDS = {
    "metformin": ["metformin"],
    "sglt2i": ["sglt2", "empagliflozin", "dapagliflozin", "canagliflozin", "ertugliflozin"],
    "ace_inhibitor": ["lisinopril", "enalapril", "ramipril", "benazepril", "captopril", "quinapril", "perindopril", "ace inhibitor"],
    "arb": ["losartan", "valsartan", "irbesartan", "candesartan", "olmesartan", "telmisartan"],
    "nsaid": ["nsaid", "ibuprofen", "naproxen", "diclofenac", "indomethacin", "celecoxib", "aspirin"],
    "insulin": ["insulin"],
    "sulfonylurea": ["glipizide", "glyburide", "glimepiride", "sulfonylurea"],
    "loop_diuretic": ["furosemide", "bumetanide", "torsemide", "loop diuretic"],
    "potassium_supplement": ["potassium chloride", "potassium supplement", "k-dur", "klor-con"],
    "statin": ["atorvastatin", "rosuvastatin", "simvastatin", "pravastatin", "lovastatin"],
}


def _classify_medication(med_display: str) -> list[str]:
    """Identify drug classes for a medication based on display name."""
    display_lower = med_display.lower()
    classes = []
    for drug_class, keywords in DRUG_CLASS_KEYWORDS.items():
        if any(kw in display_lower for kw in keywords):
            classes.append(drug_class)
    return classes


class MedicationSafetyAgent(BaseAgent):

    def __init__(self):
        super().__init__(name="MedicationSafetyAgent", version="1.0.0")

    def get_system_instructions(self) -> str:
        return (
            "You are the Medication Safety Agent for a healthcare digital twin. "
            "Review the patient's medication list and identify safety concerns: "
            "renal dosing adjustments, drug interactions, contraindications, and "
            "allergy-related issues. NEVER recommend starting, stopping, or changing "
            "a medication — only flag concerns for clinician review. Clearly state "
            "what is known vs what information is missing."
        )

    def get_required_inputs(self) -> list[str]:
        return ["active_medications", "labs.egfr"]

    def get_data_access_scope(self) -> dict:
        return {
            "allowed_fields": ["active_medications", "labs", "active_conditions"],
            "denied_fields": ["meta.patient_name"],  # doesn't need PII
        }

    def execute_deterministic(self, twin_state: dict) -> AgentOutput:
        output = AgentOutput(self.name, self.version)
        medications = twin_state.get("active_medications", [])
        labs = twin_state.get("labs", {})
        egfr_val = labs.get("egfr", {}).get("latest_value")

        if not medications:
            output.add_finding(
                category="medication_list",
                description="No active medications found in patient record",
                severity="info",
            )
            output.add_data_gap(
                missing_item="Medication list",
                impact="Cannot perform medication safety review",
                severity="high",
            )
            return output

        # --- Medication inventory ---
        output.add_finding(
            category="medication_inventory",
            description=f"{len(medications)} active medications identified",
            severity="info",
            evidence={"medications": [m.get("display", "") for m in medications]},
        )

        # --- Renal safety checks (using existing clinical_rules) ---
        renal_flags = check_medication_renal_safety(medications, egfr_val)
        for flag in renal_flags:
            output.add_alert(
                alert_type=f"renal_safety_{flag['drug'].lower()}",
                message=flag["message"],
                severity=flag["severity"],
                action_required=f"MEDICATION_REVIEW: {flag['flag']}",
            )

        # --- Drug interaction checks ---
        med_classes = {}
        for med in medications:
            display = med.get("display", "")
            classes = _classify_medication(display)
            for cls in classes:
                med_classes[cls] = display

        interactions_found = []
        checked_pairs = set()
        for (drug_a, drug_b), interaction in DRUG_INTERACTIONS.items():
            pair_key = tuple(sorted([drug_a, drug_b]))
            if pair_key in checked_pairs:
                continue
            checked_pairs.add(pair_key)

            if drug_a in med_classes and drug_b in med_classes:
                interactions_found.append({
                    "drug_a": med_classes[drug_a],
                    "drug_b": med_classes[drug_b],
                    "class_a": drug_a,
                    "class_b": drug_b,
                    **interaction,
                })
                output.add_alert(
                    alert_type=f"drug_interaction_{drug_a}_{drug_b}",
                    message=f"Interaction: {med_classes[drug_a]} + {med_classes[drug_b]} — {interaction['description']}",
                    severity=interaction["severity"],
                    action_required="PHARMACIST_REVIEW",
                )

        # --- Missing renal function for medication review ---
        if egfr_val is None:
            output.add_data_gap(
                missing_item="eGFR value",
                impact="Cannot perform renal dosing review for any medication",
                severity="critical",
            )
            output.add_alert(
                alert_type="missing_egfr_for_meds",
                message="eGFR unavailable — renal dose adjustments cannot be assessed",
                severity="high",
                action_required="OBTAIN_RENAL_FUNCTION_TESTS",
            )

        # --- Check for missing allergy information ---
        # (In this prototype, allergies are not yet tracked in twin state)
        output.add_data_gap(
            missing_item="Allergy list",
            impact="Drug-allergy cross-checking not available; allergy data not in current twin state",
            severity="moderate",
        )

        # --- Polypharmacy assessment ---
        if len(medications) >= 5:
            output.add_finding(
                category="polypharmacy",
                description=f"Polypharmacy noted: {len(medications)} concurrent medications. Consider comprehensive medication review.",
                severity="moderate" if len(medications) < 10 else "high",
            )

        # --- Summary ---
        output.add_finding(
            category="safety_summary",
            description=(
                f"Medication safety review: {len(renal_flags)} renal concerns, "
                f"{len(interactions_found)} interactions detected"
            ),
            severity="info",
        )

        # Confidence score
        confidence = 1.0
        if egfr_val is None:
            confidence -= 0.3
        if not medications:
            confidence -= 0.3
        output.confidence_score = max(0, confidence)

        return output
