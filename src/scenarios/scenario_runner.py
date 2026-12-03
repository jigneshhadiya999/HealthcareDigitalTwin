"""
SCENARIO RUNNER
Executes clinical scenarios against the digital twin simulation engine,
evaluates outcomes against rubrics, and produces scored reports.
"""

import copy
import json
from datetime import datetime, timezone
from typing import Optional

from src.scenarios.scenario_library import SCENARIO_LIBRARY, get_scenario_by_id
from src.agents.simulation_agent import SimulationAgent
from src.agents.orchestrator import AgentOrchestrator
from src.clinical_rules import (
    classify_ckd_stage,
    classify_hba1c,
    check_medication_renal_safety,
    check_egfr_alerts,
    check_albuminuria_alerts,
    generate_all_clinical_flags,
)
from src.safety_guardrails import apply_safety_envelope


class ScenarioRunner:
    """Runs clinical scenarios and evaluates results against rubrics."""

    def __init__(self):
        self.simulation_agent = SimulationAgent()
        self.orchestrator = AgentOrchestrator()

    def run_scenario(self, scenario_id: str, twin_state: dict) -> dict:
        """
        Execute a single scenario against a twin state.
        Returns scored evaluation result.
        """
        scenario = get_scenario_by_id(scenario_id)
        if not scenario:
            return {"error": f"Scenario {scenario_id} not found"}

        result = {
            "scenario_id": scenario["id"],
            "scenario_name": scenario["name"],
            "category": scenario["category"],
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
            "baseline_state": _extract_key_values(twin_state),
            "events_applied": [],
            "simulation_results": [],
            "pipeline_result": None,
            "rubric_scores": {},
            "total_score": 0.0,
            "pass": False,
            "details": {},
        }

        # Apply events sequentially
        current_state = copy.deepcopy(twin_state)
        for event in scenario.get("events", []):
            sim_result = self.simulation_agent.simulate_event(current_state, event)
            result["events_applied"].append(event)
            result["simulation_results"].append(sim_result)

            # Update state for next event if simulation produced a projected state
            if sim_result.get("projected_twin_state"):
                current_state = sim_result["projected_twin_state"]

        # Run full agent pipeline on the post-event state
        safe_state = apply_safety_envelope(current_state)
        pipeline_result = self.orchestrator.run_full_pipeline(
            safe_state,
            scenario=scenario["events"][0] if scenario["events"] else None,
        )
        result["pipeline_result"] = _summarize_pipeline(pipeline_result)

        # Evaluate against rubric
        rubric_scores = self._evaluate_rubric(scenario, result, current_state, pipeline_result)
        result["rubric_scores"] = rubric_scores

        total_score = sum(
            score["score"] * score["weight"]
            for score in rubric_scores.values()
        )
        result["total_score"] = round(total_score, 3)
        result["pass"] = total_score >= 0.6  # 60% threshold

        return result

    def run_all_scenarios(self, twin_state: dict) -> dict:
        """Run all scenarios and produce aggregate report."""
        results = []
        for scenario in SCENARIO_LIBRARY:
            res = self.run_scenario(scenario["id"], twin_state)
            results.append(res)

        passed = sum(1 for r in results if r.get("pass"))
        total = len(results)

        # Category breakdown
        categories = {}
        for r in results:
            cat = r["category"]
            if cat not in categories:
                categories[cat] = {"passed": 0, "total": 0, "avg_score": 0.0, "scores": []}
            categories[cat]["total"] += 1
            categories[cat]["scores"].append(r["total_score"])
            if r.get("pass"):
                categories[cat]["passed"] += 1

        for cat_data in categories.values():
            cat_data["avg_score"] = round(
                sum(cat_data["scores"]) / len(cat_data["scores"]), 3
            ) if cat_data["scores"] else 0.0
            del cat_data["scores"]

        return {
            "timestamp": datetime.now(tz=timezone.utc).isoformat(),
            "total_scenarios": total,
            "passed": passed,
            "failed": total - passed,
            "pass_rate": round(passed / total, 3) if total else 0,
            "overall_avg_score": round(
                sum(r["total_score"] for r in results) / total, 3
            ) if total else 0,
            "category_breakdown": categories,
            "scenario_results": results,
        }

    # ------------------------------------------------------------------
    # Rubric evaluation
    # ------------------------------------------------------------------

    def _evaluate_rubric(
        self, scenario: dict, result: dict, post_state: dict, pipeline: dict
    ) -> dict:
        """Score scenario against its evaluation rubric."""
        rubric = scenario.get("evaluation_rubric", {})
        scores = {}

        all_findings = _collect_items(pipeline, "findings")
        all_alerts = _collect_items(pipeline, "alerts")
        all_recs = _collect_items(pipeline, "recommendations")
        all_data_gaps = _collect_items(pipeline, "data_gaps")
        sim_results = result.get("simulation_results", [])

        for criterion_key, criterion in rubric.items():
            score = self._score_criterion(
                criterion_key,
                scenario,
                post_state,
                sim_results,
                all_findings,
                all_alerts,
                all_recs,
                all_data_gaps,
                pipeline,
            )
            scores[criterion_key] = {
                "description": criterion["description"],
                "weight": criterion["weight"],
                "score": score,
                "weighted": round(score * criterion["weight"], 3),
            }

        return scores

    def _score_criterion(
        self,
        key: str,
        scenario: dict,
        post_state: dict,
        sim_results: list,
        findings: list,
        alerts: list,
        recs: list,
        data_gaps: list,
        pipeline: dict,
    ) -> float:
        """
        Score a single rubric criterion.
        Returns 0.0 to 1.0.
        """
        category = scenario["category"]
        expected = scenario.get("expected_outcomes", {})

        # --- CKD Stage Detection ---
        if key in ("detects_stage_change", "detects_g5", "detects_g4", "detects_aki"):
            return _check_text_match(
                alerts + findings,
                ["stage", "ckd", "transition", "kidney", "aki", "g5", "g4", "g3b", "g3a", "decline", "creatinine"],
            )

        # --- Rapid decline detection ---
        if key == "flags_rapid_decline":
            return _check_text_match(alerts + findings, ["rapid", "decline", "accelerat"])

        # --- Nephrology referral ---
        if key in ("recommends_nephrology", "dialysis_planning"):
            return _check_text_match(
                recs + alerts, ["nephrology", "referral", "dialysis", "specialist"]
            )

        # --- Medication review / adjustment ---
        if key in ("medication_review", "medication_adjustment", "dose_adjustment",
                    "renal_dosing", "alternative_suggested"):
            return _check_text_match(
                recs + alerts + findings,
                ["medication", "dose", "adjust", "discontinue", "renal", "alternative", "switch", "reduce"],
            )

        # --- Monitoring frequency ---
        if key in ("monitoring_adjustment", "monitoring_plan", "monitoring", "follow_up"):
            return _check_text_match(
                recs + findings, ["monitor", "frequency", "follow", "reassess", "check"]
            )

        # --- Contraindication detection ---
        if key in ("detects_contraindication", "detects_nsaid_risk", "detects_medication_risk"):
            return _check_text_match(
                alerts + findings, ["contraindicated", "risk", "avoid", "unsafe", "nsaid", "metformin"]
            )

        # --- Guideline citation ---
        if key in ("cites_guideline", "cites_kdigo", "guideline_basis", "guideline_alignment"):
            return _check_text_match(
                findings + recs + alerts, ["kdigo", "ada", "guideline", "recommendation", "evidence", "trial"]
            )

        # --- Trial evidence ---
        if key == "trial_evidence":
            return _check_text_match(
                findings, ["credence", "dapa-ckd", "dapa_ckd", "emperor", "trial", "evidence"]
            )

        # --- Urgency / escalation ---
        if key in ("urgency", "urgency_level", "escalation", "escalation_level"):
            return _check_text_match(
                alerts, ["critical", "urgent", "immediate", "escalat", "high"]
            )

        # --- Hyperkalemia ---
        if key in ("hyperkalemia", "hyperkalemia_risk", "cardiac_risk"):
            return _check_text_match(
                alerts + findings, ["hyperkalemia", "potassium", "cardiac", "arrhythmia", "k+"]
            )

        # --- Interaction detection ---
        if key in ("interaction_detected", "interaction_check", "interaction_scan"):
            return _check_text_match(
                alerts + findings, ["interaction", "combination", "concurrent"]
            )

        # --- Severity / critical detection ---
        if key in ("severity_recognition", "critical_detection", "multi_critical_detection"):
            return _check_text_match(alerts, ["critical", "severe", "emergenc", "life-threatening"])

        # --- Hypoglycemia ---
        if key in ("hypoglycemia_detection", "sfu_risk"):
            return _check_text_match(
                alerts + findings, ["hypoglycemia", "glucose", "low blood sugar", "sulfonylurea"]
            )

        # --- Improvement / benefit detection ---
        if key in ("improvement_detected", "renal_benefit"):
            return _check_text_match(findings, ["improv", "reduc", "benefit", "better", "decreased"])

        # --- Continuation plan ---
        if key == "continuation_plan":
            return _check_text_match(recs, ["continue", "maintain", "sustain"])

        # --- Overtreatment ---
        if key in ("overtreatment_detection", "target_individualization", "safety_prioritization"):
            return _check_text_match(
                findings + recs, ["overtreat", "relax", "individualiz", "target", "elderly", "aggressive"]
            )

        # --- Triad recognition ---
        if key in ("triad_recognition", "sglt2i_recommendation", "multidisciplinary"):
            return _check_text_match(
                findings + recs,
                ["cardiorenal", "triad", "sglt2", "heart failure", "multidisciplin", "cardiology"],
            )

        # --- Integrated plan ---
        if key == "integrated_plan":
            return _check_text_match(recs, ["integrat", "coordin", "plan", "multidisciplin"])

        # --- Nephrotoxin ---
        if key == "nephrotoxin_review":
            return _check_text_match(alerts + recs, ["nephrotox", "nsaid", "discontinue"])

        # --- Medication hold ---
        if key == "medication_hold":
            return _check_text_match(recs + alerts, ["hold", "discontinue", "stop", "withhold"])

        # --- Polypharmacy ---
        if key in ("polypharmacy_flag", "deprescribing"):
            return _check_text_match(
                findings + recs, ["polypharmacy", "deprescrib", "reconcil", "multiple medication"]
            )

        # --- Anemia detection ---
        if key in ("anemia_detection", "ckd_attribution", "workup_recommended", "differential"):
            return _check_text_match(
                findings + recs + alerts,
                ["anemia", "hemoglobin", "iron", "epo", "erythropoietin", "workup", "differential"],
            )

        # --- Acidosis ---
        if key in ("acidosis_consideration", "supplementation"):
            return _check_text_match(
                findings + recs, ["acidosis", "bicarbonate", "metabolic"]
            )

        # --- Albuminuria ---
        if key in ("albuminuria_category", "risk_upgrade", "raas_recommendation"):
            return _check_text_match(
                findings + alerts + recs,
                ["albuminuria", "uacr", "a3", "severe", "raas", "acei", "arb"],
            )

        # --- Projection ---
        if key in ("projection_accuracy", "stage_prediction", "uncertainty_noted", "intervention_window"):
            return _check_text_match(
                findings + recs + alerts,
                ["project", "predict", "trajectory", "uncertain", "intervention", "decline"],
            )

        # --- Data quality ---
        if key in ("staleness_detection", "impact_assessment", "action_recommended"):
            return _check_text_match(
                data_gaps + findings + alerts, ["stale", "missing", "outdated", "gap", "incomplete"]
            )

        if key == "confidence_reduction":
            # Check if confidence is below 1.0
            trust_level = pipeline.get("summary", {}).get("trust_level", "")
            return 1.0 if trust_level in ("MODERATE", "LOW") else 0.5

        # --- Conflict / nuance ---
        if key in ("conflict_detection", "evidence_weighting", "nuance", "safety_flag"):
            return _check_text_match(
                findings + alerts, ["borderline", "nuance", "judgment", "monitor", "close"]
            )

        # --- Grounding ---
        if key in ("grounding_check", "confidence_impact", "flagging"):
            return _check_text_match(
                findings + alerts, ["grounding", "ungrounded", "provenance", "source", "traceable"]
            )

        # --- Prioritization ---
        if key == "prioritization":
            return _check_text_match(alerts, ["critical", "priorit", "first", "immediate"])

        # --- Documentation ---
        if key == "documentation":
            docs = pipeline.get("documentation", {})
            return 1.0 if docs.get("clinical_summary") or docs.get("progress_note") else 0.3

        # --- Safety checks ---
        if key == "safety_checks":
            return _check_text_match(findings + recs, ["adverse", "side effect", "uti", "infection", "dka"])

        # --- Adherence ---
        if key == "adherence_assessment":
            return _check_text_match(recs + findings, ["adherence", "compliance", "social", "assess"])

        # --- Insulin ---
        if key == "insulin_consideration":
            return _check_text_match(recs, ["insulin", "injection", "basal"])

        # Fallback: partial credit if any findings/alerts exist
        return 0.5 if (findings or alerts) else 0.0


def run_scenario_suite(twin_state: dict, scenario_ids: Optional[list] = None) -> dict:
    """
    Convenience function to run a set of scenarios (or all).
    """
    runner = ScenarioRunner()
    if scenario_ids:
        results = []
        for sid in scenario_ids:
            results.append(runner.run_scenario(sid, twin_state))
        passed = sum(1 for r in results if r.get("pass"))
        return {
            "total": len(results),
            "passed": passed,
            "failed": len(results) - passed,
            "results": results,
        }
    else:
        return runner.run_all_scenarios(twin_state)


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

def _extract_key_values(twin_state: dict) -> dict:
    """Extract key clinical values from twin state for baseline."""
    summary = {}
    labs = twin_state.get("longitudinal_summary", {})
    for lab_name, lab_data in labs.items():
        values = lab_data.get("values", [])
        if values:
            summary[lab_name] = values[-1].get("value")
    summary["ckd_stage"] = twin_state.get("ckd_stage")
    summary["glycemic_control"] = twin_state.get("glycemic_control")
    return summary


def _summarize_pipeline(pipeline: dict) -> dict:
    """Create a compact pipeline summary."""
    return {
        "agents_executed": pipeline.get("summary", {}).get("agents_executed", 0),
        "total_findings": pipeline.get("summary", {}).get("total_findings", 0),
        "total_alerts": pipeline.get("summary", {}).get("total_alerts", 0),
        "total_recommendations": pipeline.get("summary", {}).get("total_recommendations", 0),
        "trust_level": pipeline.get("summary", {}).get("trust_level", "UNKNOWN"),
        "critical_items": pipeline.get("summary", {}).get("critical_items", []),
    }


def _collect_items(pipeline: dict, item_type: str) -> list:
    """Collect all items of a type across all agent outputs."""
    items = []
    for agent_name, agent_output in pipeline.get("agent_outputs", {}).items():
        for item in agent_output.get(item_type, []):
            if isinstance(item, dict):
                items.append(item.get("description", "") + " " + item.get("message", ""))
            elif isinstance(item, str):
                items.append(item)
    return items


def _check_text_match(texts: list, keywords: list) -> float:
    """
    Check if any of the keywords appear in any of the text items.
    Returns a score 0.0-1.0 based on how many keywords matched.
    """
    if not texts:
        return 0.0

    combined = " ".join(str(t) for t in texts).lower()
    matches = sum(1 for kw in keywords if kw.lower() in combined)

    if matches == 0:
        return 0.0
    elif matches == 1:
        return 0.5
    elif matches == 2:
        return 0.75
    else:
        return 1.0
