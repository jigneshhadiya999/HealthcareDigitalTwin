"""
AGENT 1 — PATIENT DATA AGENT
Retrieves and organizes synthetic patient information, longitudinal history,
FHIR resources, identifies missing/conflicting data, and provides structured
patient context to other agents.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from src.agents.base_agent import BaseAgent, AgentOutput


class PatientDataAgent(BaseAgent):

    def __init__(self):
        super().__init__(name="PatientDataAgent", version="1.0.0")

    def get_system_instructions(self) -> str:
        return (
            "You are the Patient Data Agent for a healthcare digital twin system. "
            "Your role is to retrieve, organize and validate synthetic patient data. "
            "You identify missing information, conflicting records, and data quality issues. "
            "You provide structured patient context to downstream agents. "
            "NEVER generate or infer clinical data that is not in the source records. "
            "ALWAYS flag gaps rather than filling them with assumptions."
        )

    def get_required_inputs(self) -> list[str]:
        return ["meta", "labs", "active_conditions", "active_medications"]

    def get_data_access_scope(self) -> dict:
        return {
            "allowed_fields": ["meta", "labs", "active_conditions", "active_medications",
                               "ckd_staging", "glycemic_control", "provenance"],
            "denied_fields": [],
        }

    def execute_deterministic(self, twin_state: dict) -> AgentOutput:
        output = AgentOutput(self.name, self.version)
        meta = twin_state.get("meta", {})
        labs = twin_state.get("labs", {})
        conditions = twin_state.get("active_conditions", [])
        medications = twin_state.get("active_medications", [])

        # --- Patient summary ---
        output.add_finding(
            category="patient_summary",
            description=(
                f"Patient: {meta.get('patient_name', 'Unknown')}, "
                f"DOB: {meta.get('birth_date', 'Unknown')}, "
                f"Gender: {meta.get('gender', 'Unknown')}, "
                f"FHIR ID: {meta.get('patient_fhir_id', 'Unknown')}"
            ),
            severity="info",
        )

        # --- Lab data inventory ---
        labs_with_data = [k for k, v in labs.items() if v.get("latest_value") is not None]
        labs_missing = [k for k, v in labs.items() if v.get("latest_value") is None]
        output.add_finding(
            category="data_inventory",
            description=f"Labs available: {len(labs_with_data)}/{len(labs)} — {', '.join(labs_with_data)}",
            severity="info",
            evidence={"available": labs_with_data, "missing": labs_missing},
        )

        # --- Missing data flags ---
        critical_missing = [l for l in ["egfr", "hba1c", "serum_creatinine"] if l in labs_missing]
        for lab in critical_missing:
            output.add_data_gap(
                missing_item=f"Critical lab: {lab.upper()}",
                impact=f"Cannot assess {'renal function' if lab in ['egfr', 'serum_creatinine'] else 'glycemic control'}",
                severity="high",
            )

        for lab in labs_missing:
            if lab not in critical_missing:
                output.add_data_gap(
                    missing_item=f"Lab: {lab.upper()}",
                    impact="Incomplete clinical picture",
                    severity="warning",
                )

        # --- Conflicting data check ---
        # Check if conditions list mentions resolved conditions still marked active
        for cond in conditions:
            status = (cond.get("clinical_status") or "").lower()
            if status in ("resolved", "inactive", "remission"):
                output.add_finding(
                    category="data_conflict",
                    description=f"Condition '{cond.get('display')}' status '{status}' found in active list",
                    severity="warning",
                    evidence={"condition": cond},
                )

        # --- Medication duplicates ---
        med_names = [m.get("display", "").lower() for m in medications]
        seen = set()
        for name in med_names:
            if name in seen and name:
                output.add_finding(
                    category="data_conflict",
                    description=f"Duplicate medication entry: '{name}'",
                    severity="warning",
                )
            seen.add(name)

        # --- Provenance check ---
        provenance = twin_state.get("provenance", [])
        output.add_finding(
            category="provenance",
            description=f"{len(provenance)} FHIR resource references tracked for data provenance",
            severity="info",
        )

        # --- Conditions and medications count ---
        output.add_finding(
            category="clinical_summary",
            description=f"Active conditions: {len(conditions)}, Active medications: {len(medications)}",
            severity="info",
        )

        # Confidence based on data completeness
        total_labs = len(labs)
        available_labs = len(labs_with_data)
        output.confidence_score = available_labs / total_labs if total_labs > 0 else 0.0

        output.metadata = {
            "patient_fhir_id": meta.get("patient_fhir_id"),
            "total_conditions": len(conditions),
            "total_medications": len(medications),
            "labs_available": available_labs,
            "labs_total": total_labs,
        }

        return output
