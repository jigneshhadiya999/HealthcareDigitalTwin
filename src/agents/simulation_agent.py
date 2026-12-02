"""
AGENT 6 — DIGITAL TWIN SIMULATION AGENT
Receives hypothetical clinical events, applies state transitions to the
digital twin, and compares pre- vs post-event states.
"""

import sys, os, copy, json
from datetime import datetime, timezone
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from src.agents.base_agent import BaseAgent, AgentOutput
from src.clinical_rules import (
    classify_ckd_stage,
    classify_hba1c,
    compute_trend,
    check_medication_renal_safety,
)


class SimulationAgent(BaseAgent):

    def __init__(self):
        super().__init__(name="DigitalTwinSimulationAgent", version="1.0.0")

    def get_system_instructions(self) -> str:
        return (
            "You are the Digital Twin Simulation Agent. You receive hypothetical "
            "clinical events (medication changes, lab value changes, new diagnoses) "
            "and apply deterministic state transitions to generate a projected twin "
            "state. Compare the baseline and projected states to highlight clinical "
            "differences. NEVER invent lab values — only apply the event's specified "
            "changes. Flag uncertainty when projections are speculative."
        )

    def get_required_inputs(self) -> list[str]:
        return ["labs", "active_conditions", "active_medications", "ckd_staging"]

    def get_data_access_scope(self) -> dict:
        return {
            "allowed_fields": ["meta", "labs", "active_conditions", "active_medications",
                               "ckd_staging", "glycemic_control", "clinical_flags"],
        }

    def execute_deterministic(self, twin_state: dict) -> AgentOutput:
        """Without a scenario, produces a baseline capability report."""
        output = AgentOutput(self.name, self.version)
        output.add_finding(
            category="simulation_status",
            description="Simulation agent ready. Use simulate_event() to run what-if scenarios.",
            severity="info",
            evidence={"supported_events": [
                "lab_change", "medication_add", "medication_remove",
                "diagnosis_add", "egfr_decline_projection",
            ]},
        )
        output.confidence_score = 1.0
        return output

    # ------------------------------------------------------------------ #
    # Public simulation entry point
    # ------------------------------------------------------------------ #
    def simulate_event(self, twin_state: dict, event: dict) -> dict:
        """
        Apply a hypothetical event to twin_state and return a comparison.

        event schema:
        {
            "event_type": "lab_change" | "medication_add" | "medication_remove"
                          | "diagnosis_add" | "egfr_decline_projection",
            "parameters": { ... event-specific ... }
        }

        Returns dict with baseline_summary, projected_summary, deltas, alerts.
        """
        baseline = self._summarize(twin_state)
        projected_state = copy.deepcopy(twin_state)

        event_type = event.get("event_type", "")
        params = event.get("parameters", {})

        if event_type == "lab_change":
            projected_state = self._apply_lab_change(projected_state, params)
        elif event_type == "medication_add":
            projected_state = self._apply_medication_add(projected_state, params)
        elif event_type == "medication_remove":
            projected_state = self._apply_medication_remove(projected_state, params)
        elif event_type == "diagnosis_add":
            projected_state = self._apply_diagnosis_add(projected_state, params)
        elif event_type == "egfr_decline_projection":
            projected_state = self._apply_egfr_decline(projected_state, params)
        else:
            return {"error": f"Unknown event_type: {event_type}"}

        # Recompute derived fields
        projected_state = self._recompute_derived(projected_state)
        projected = self._summarize(projected_state)

        deltas = self._compute_deltas(baseline, projected)
        alerts = self._check_transition_alerts(baseline, projected, event)

        return {
            "event": event,
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
            "baseline_summary": baseline,
            "projected_summary": projected,
            "deltas": deltas,
            "alerts": alerts,
            "projected_twin_state": projected_state,
        }

    # ------------------------------------------------------------------ #
    # Event appliers
    # ------------------------------------------------------------------ #
    def _apply_lab_change(self, state: dict, params: dict) -> dict:
        lab_name = params.get("lab_name", "")
        new_value = params.get("new_value")
        if lab_name and new_value is not None and lab_name in state.get("labs", {}):
            lab = state["labs"][lab_name]
            old = lab.get("latest_value")
            lab["previous_value"] = old
            lab["latest_value"] = new_value
            # Compute trend from previous and current values
            if old is not None:
                trend_entries = [
                    {"value": old},
                    {"value": new_value},
                ]
                lab["trend"] = compute_trend(trend_entries)
        elif lab_name and new_value is not None and lab_name not in state.get("labs", {}):
            # Add new lab entry
            state.setdefault("labs", {})[lab_name] = {
                "latest_value": new_value,
                "latest_date": None,
                "latest_unit": "",
                "previous_value": None,
                "previous_date": None,
                "trend": "new",
                "total_readings": 1,
                "source_resource_id": "simulated",
            }
        return state

    def _apply_medication_add(self, state: dict, params: dict) -> dict:
        med = {
            "display": params.get("medication_name", "Unknown"),
            "code": params.get("code", ""),
            "system": params.get("system", "http://www.nlm.nih.gov/research/umls/rxnorm"),
            "status": "active",
            "simulated": True,
        }
        state.setdefault("active_medications", []).append(med)
        return state

    def _apply_medication_remove(self, state: dict, params: dict) -> dict:
        name = params.get("medication_name", "").lower()
        state["active_medications"] = [
            m for m in state.get("active_medications", [])
            if name not in m.get("display", "").lower()
        ]
        return state

    def _apply_diagnosis_add(self, state: dict, params: dict) -> dict:
        cond = {
            "display": params.get("condition_name", "Unknown"),
            "code": params.get("code", ""),
            "system": params.get("system", "http://snomed.info/sct"),
            "simulated": True,
        }
        state.setdefault("active_conditions", []).append(cond)
        return state

    def _apply_egfr_decline(self, state: dict, params: dict) -> dict:
        rate = params.get("annual_decline_ml_per_min", 5)
        months = params.get("months_ahead", 12)
        egfr = state.get("labs", {}).get("egfr", {}).get("latest_value")
        if egfr is not None:
            projected = max(0, egfr - rate * (months / 12.0))
            state["labs"]["egfr"]["latest_value"] = round(projected, 1)
            vals = state["labs"]["egfr"].get("values", [])
            vals.append(projected)
            state["labs"]["egfr"]["values"] = vals
            state["labs"]["egfr"]["trend"] = "falling"
        return state

    # ------------------------------------------------------------------ #
    # Derived field recomputation
    # ------------------------------------------------------------------ #
    def _recompute_derived(self, state: dict) -> dict:
        egfr = state.get("labs", {}).get("egfr", {}).get("latest_value")
        if egfr is not None:
            stage = classify_ckd_stage(egfr)
            state["ckd_staging"] = {"stage": stage, "egfr": egfr}

        hba1c = state.get("labs", {}).get("hba1c", {}).get("latest_value")
        if hba1c is not None:
            classification = classify_hba1c(hba1c)
            state["glycemic_control"] = {"classification": classification, "hba1c": hba1c}

        meds = state.get("active_medications", [])
        if egfr is not None and meds:
            safety = check_medication_renal_safety(meds, egfr)
            state["medication_safety_flags"] = safety

        return state

    # ------------------------------------------------------------------ #
    # State summarization and delta computation
    # ------------------------------------------------------------------ #
    def _summarize(self, state: dict) -> dict:
        labs = state.get("labs", {})
        return {
            "ckd_stage": state.get("ckd_staging", {}).get("stage", "Unknown"),
            "egfr": labs.get("egfr", {}).get("latest_value"),
            "hba1c": labs.get("hba1c", {}).get("latest_value"),
            "uacr": labs.get("uacr", {}).get("latest_value"),
            "creatinine": labs.get("creatinine", {}).get("latest_value"),
            "glycemic_control": state.get("glycemic_control", {}).get("classification", "Unknown"),
            "medication_count": len(state.get("active_medications", [])),
            "condition_count": len(state.get("active_conditions", [])),
        }

    def _compute_deltas(self, baseline: dict, projected: dict) -> list[dict]:
        deltas = []
        for key in baseline:
            bv = baseline[key]
            pv = projected[key]
            if bv != pv:
                deltas.append({
                    "field": key,
                    "baseline": bv,
                    "projected": pv,
                    "direction": self._direction(bv, pv),
                })
        return deltas

    @staticmethod
    def _direction(old, new):
        if isinstance(old, (int, float)) and isinstance(new, (int, float)):
            return "increased" if new > old else "decreased"
        return "changed"

    def _check_transition_alerts(self, baseline: dict, projected: dict, event: dict) -> list[dict]:
        alerts = []
        b_stage = baseline.get("ckd_stage", "")
        p_stage = projected.get("ckd_stage", "")
        if b_stage != p_stage:
            alerts.append({
                "type": "ckd_stage_transition",
                "message": f"CKD stage change: {b_stage} → {p_stage}",
                "severity": "critical" if p_stage in ("G4", "G5") else "high",
            })

        b_glyc = baseline.get("glycemic_control", "")
        p_glyc = projected.get("glycemic_control", "")
        if b_glyc != p_glyc:
            alerts.append({
                "type": "glycemic_control_change",
                "message": f"Glycemic control changed: {b_glyc} → {p_glyc}",
                "severity": "high" if "Poorly" in p_glyc else "moderate",
            })

        p_egfr = projected.get("egfr")
        if p_egfr is not None and p_egfr < 15:
            alerts.append({
                "type": "kidney_failure_risk",
                "message": f"Projected eGFR {p_egfr} indicates kidney failure (G5). Dialysis planning may be needed.",
                "severity": "critical",
            })

        return alerts
