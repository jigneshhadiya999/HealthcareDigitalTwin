"""
AGENT 8 — CLINICAL DOCUMENTATION AGENT
Generates clinical summaries, progress notes, and structured reports
from digital twin state and agent outputs.
"""

import sys, os
from datetime import datetime, timezone
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from src.agents.base_agent import BaseAgent, AgentOutput


class ClinicalDocumentationAgent(BaseAgent):

    def __init__(self):
        super().__init__(name="ClinicalDocumentationAgent", version="1.0.0")

    def get_system_instructions(self) -> str:
        return (
            "You are the Clinical Documentation Agent. You generate structured "
            "clinical summaries, progress notes, and reports from digital twin data "
            "and agent outputs. Output uses standard clinical documentation formats. "
            "Include disclaimers that this is AI-generated and requires clinician review. "
            "NEVER fabricate clinical data not present in the twin state."
        )

    def get_required_inputs(self) -> list[str]:
        return ["meta", "labs", "active_conditions", "active_medications", "ckd_staging"]

    def get_data_access_scope(self) -> dict:
        return {
            "allowed_fields": ["meta", "labs", "active_conditions", "active_medications",
                               "ckd_staging", "glycemic_control", "clinical_flags",
                               "safety_envelope"],
        }

    def execute_deterministic(self, twin_state: dict) -> AgentOutput:
        output = AgentOutput(self.name, self.version)
        summary = self.generate_clinical_summary(twin_state)
        output.add_finding(
            category="clinical_summary",
            description="Clinical summary generated from digital twin state",
            severity="info",
            evidence={"summary": summary},
        )
        output.confidence_score = 1.0
        return output

    # ------------------------------------------------------------------ #
    # Document generators
    # ------------------------------------------------------------------ #

    def generate_clinical_summary(self, twin_state: dict) -> dict:
        """Generate a structured clinical summary document."""
        meta = twin_state.get("meta", {})
        labs = twin_state.get("labs", {})
        conditions = twin_state.get("active_conditions", [])
        medications = twin_state.get("active_medications", [])
        ckd = twin_state.get("ckd_staging", {})
        glycemic = twin_state.get("glycemic_control", {})
        flags = twin_state.get("clinical_flags", [])
        envelope = twin_state.get("safety_envelope", {})

        return {
            "document_type": "Clinical Summary — Digital Twin Report",
            "generated_at": datetime.now(tz=timezone.utc).isoformat(),
            "disclaimer": (
                "AI-GENERATED DOCUMENT — FOR CLINICIAN REVIEW ONLY. "
                "This summary is produced by an AI system from synthetic patient data. "
                "It does not constitute medical advice and must be reviewed by a "
                "qualified healthcare professional before any clinical decision."
            ),
            "patient_header": {
                "patient_id": meta.get("patient_id", "Unknown"),
                "name": meta.get("patient_name", "Unknown"),
                "gender": meta.get("gender", "Unknown"),
                "age": meta.get("age", "Unknown"),
                "twin_built_at": meta.get("twin_built_at", "Unknown"),
            },
            "assessment": {
                "primary_diagnoses": [c.get("display", "") for c in conditions[:10]],
                "ckd_staging": {
                    "stage": ckd.get("stage", "Not assessed"),
                    "egfr": labs.get("egfr", {}).get("latest_value", "N/A"),
                    "trend": labs.get("egfr", {}).get("trend", "N/A"),
                },
                "glycemic_control": {
                    "classification": glycemic.get("classification", "Not assessed"),
                    "hba1c": labs.get("hba1c", {}).get("latest_value", "N/A"),
                },
                "albuminuria": {
                    "uacr": labs.get("uacr", {}).get("latest_value", "N/A"),
                    "category": self._albuminuria_category(labs.get("uacr", {}).get("latest_value")),
                },
            },
            "key_labs": self._format_key_labs(labs),
            "medication_list": [
                {"name": m.get("display", ""), "status": m.get("status", "active")}
                for m in medications
            ],
            "clinical_flags": [
                {"message": f.get("message", ""), "severity": f.get("severity", "")}
                for f in flags
            ],
            "data_quality": {
                "confidence": envelope.get("confidence", {}).get("composite_score", "N/A"),
                "grounding": envelope.get("grounding_check", {}).get("grounded_fraction", "N/A"),
                "completeness": envelope.get("completeness_check", {}).get("status", "N/A"),
            },
        }

    def generate_progress_note(self, twin_state: dict, agent_outputs: list[dict]) -> dict:
        """Generate a SOAP-style progress note from twin + agent outputs."""
        meta = twin_state.get("meta", {})
        labs = twin_state.get("labs", {})
        ckd = twin_state.get("ckd_staging", {})
        glycemic = twin_state.get("glycemic_control", {})

        # Collect all alerts and recommendations
        all_alerts = []
        all_recommendations = []
        for ao in agent_outputs:
            all_alerts.extend(ao.get("alerts", []))
            all_recommendations.extend(ao.get("recommendations", []))

        critical_alerts = [a for a in all_alerts if a.get("severity") == "critical"]
        high_alerts = [a for a in all_alerts if a.get("severity") == "high"]

        return {
            "document_type": "AI-Generated Progress Note (SOAP Format)",
            "generated_at": datetime.now(tz=timezone.utc).isoformat(),
            "disclaimer": (
                "AI-GENERATED — REQUIRES CLINICIAN REVIEW AND CO-SIGNATURE. "
                "Based on synthetic data for demonstration purposes."
            ),
            "patient_id": meta.get("patient_id", "Unknown"),
            "subjective": "Data sourced from digital twin (no direct patient interaction).",
            "objective": {
                "vitals": self._extract_vitals(labs),
                "key_labs": {
                    "eGFR": labs.get("egfr", {}).get("latest_value", "N/A"),
                    "HbA1c": labs.get("hba1c", {}).get("latest_value", "N/A"),
                    "UACR": labs.get("uacr", {}).get("latest_value", "N/A"),
                    "Creatinine": labs.get("creatinine", {}).get("latest_value", "N/A"),
                    "Potassium": labs.get("potassium", {}).get("latest_value", "N/A"),
                },
                "ckd_stage": ckd.get("stage", "N/A"),
                "glycemic_control": glycemic.get("classification", "N/A"),
            },
            "assessment": {
                "summary": self._generate_assessment_text(twin_state, critical_alerts, high_alerts),
                "critical_alerts": [a.get("message", "") for a in critical_alerts],
                "high_alerts": [a.get("message", "") for a in high_alerts],
            },
            "plan": {
                "recommendations": [
                    {
                        "action": r.get("recommendation", ""),
                        "priority": r.get("priority", ""),
                        "evidence": r.get("evidence_basis", ""),
                    }
                    for r in all_recommendations[:10]
                ],
            },
        }

    def generate_simulation_report(self, simulation_result: dict) -> dict:
        """Generate a report from a simulation (what-if) result."""
        event = simulation_result.get("event", {})
        baseline = simulation_result.get("baseline_summary", {})
        projected = simulation_result.get("projected_summary", {})
        deltas = simulation_result.get("deltas", [])
        alerts = simulation_result.get("alerts", [])

        return {
            "document_type": "What-If Simulation Report",
            "generated_at": datetime.now(tz=timezone.utc).isoformat(),
            "disclaimer": (
                "HYPOTHETICAL SIMULATION — NOT A CLINICAL PREDICTION. "
                "This report projects outcomes based on simplified models and "
                "should not be used for clinical decision-making without "
                "expert review."
            ),
            "event": {
                "type": event.get("event_type", "Unknown"),
                "parameters": event.get("parameters", {}),
            },
            "comparison": {
                "baseline": baseline,
                "projected": projected,
            },
            "significant_changes": deltas,
            "alerts": alerts,
        }

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    @staticmethod
    def _albuminuria_category(uacr):
        if uacr is None:
            return "Not assessed"
        if uacr < 30:
            return "A1 (Normal)"
        if uacr < 300:
            return "A2 (Moderate)"
        return "A3 (Severe)"

    @staticmethod
    def _format_key_labs(labs: dict) -> list[dict]:
        key_names = ["egfr", "hba1c", "creatinine", "uacr", "potassium",
                     "glucose", "hemoglobin", "systolic_bp", "diastolic_bp", "bmi"]
        result = []
        for name in key_names:
            data = labs.get(name, {})
            if isinstance(data, dict) and data.get("latest_value") is not None:
                result.append({
                    "lab": name,
                    "value": data["latest_value"],
                    "unit": data.get("unit", ""),
                    "trend": data.get("trend", "N/A"),
                    "date": data.get("effective_date", "N/A"),
                })
        return result

    @staticmethod
    def _extract_vitals(labs: dict) -> dict:
        vitals = {}
        for key in ["systolic_bp", "diastolic_bp", "bmi"]:
            data = labs.get(key, {})
            if isinstance(data, dict) and data.get("latest_value") is not None:
                vitals[key] = data["latest_value"]
        return vitals

    @staticmethod
    def _generate_assessment_text(twin_state: dict, critical_alerts: list, high_alerts: list) -> str:
        ckd_stage = twin_state.get("ckd_staging", {}).get("stage", "Unknown")
        glycemic = twin_state.get("glycemic_control", {}).get("classification", "Unknown")
        parts = [f"CKD {ckd_stage}"]
        if "diabetes" in glycemic.lower() or glycemic != "Unknown":
            parts.append(f"glycemic control: {glycemic}")
        if critical_alerts:
            parts.append(f"{len(critical_alerts)} critical alert(s)")
        if high_alerts:
            parts.append(f"{len(high_alerts)} high-priority alert(s)")
        return ". ".join(parts) + "."
