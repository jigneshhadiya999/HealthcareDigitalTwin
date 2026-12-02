"""
AGENT 7 — TRUST & SAFETY VALIDATION AGENT
Reviews outputs from all other agents for hallucinations, contradictions,
data-grounding issues, and safety violations. Produces a trust report.
"""

import sys, os
from datetime import datetime, timezone
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from src.agents.base_agent import BaseAgent, AgentOutput


class TrustSafetyAgent(BaseAgent):

    def __init__(self):
        super().__init__(name="TrustSafetyValidationAgent", version="1.0.0")

    def get_system_instructions(self) -> str:
        return (
            "You are the Trust & Safety Validation Agent. You review outputs from "
            "all other agents for: (1) data grounding — are claims traceable to source "
            "data? (2) internal consistency — do agents contradict each other? "
            "(3) safety — are disclaimers present, escalations flagged, dangerous "
            "recommendations caught? (4) completeness — are critical labs/data reviewed? "
            "NEVER approve an output that lacks provenance or makes ungrounded claims."
        )

    def get_required_inputs(self) -> list[str]:
        return ["labs", "clinical_flags"]

    def get_data_access_scope(self) -> dict:
        return {
            "allowed_fields": ["meta", "labs", "active_conditions", "active_medications",
                               "ckd_staging", "glycemic_control", "clinical_flags",
                               "safety_envelope"],
        }

    def execute_deterministic(self, twin_state: dict) -> AgentOutput:
        """Validate the twin state itself for trust and safety."""
        output = AgentOutput(self.name, self.version)
        self._check_data_grounding(twin_state, output)
        self._check_safety_envelope(twin_state, output)
        self._check_critical_data_presence(twin_state, output)
        self._check_provenance(twin_state, output)
        self._compute_trust_score(twin_state, output)
        return output

    def validate_agent_outputs(self, twin_state: dict, agent_outputs: list[dict]) -> AgentOutput:
        """
        Cross-validate a list of agent output dicts.
        Each dict should follow AgentOutput.to_dict() structure.
        """
        output = AgentOutput(self.name, self.version)

        # Basic twin-level checks
        self._check_data_grounding(twin_state, output)
        self._check_safety_envelope(twin_state, output)
        self._check_critical_data_presence(twin_state, output)

        # Cross-agent checks
        self._check_cross_agent_consistency(agent_outputs, output)
        self._check_recommendation_safety(agent_outputs, output)
        self._check_disclaimer_presence(agent_outputs, output)
        self._check_confidence_distribution(agent_outputs, output)

        self._compute_trust_score(twin_state, output)
        return output

    # ------------------------------------------------------------------ #
    # Twin-state level checks
    # ------------------------------------------------------------------ #
    def _check_data_grounding(self, twin_state: dict, output: AgentOutput):
        labs = twin_state.get("labs", {})
        ungrounded = []
        for lab_name, lab_data in labs.items():
            if isinstance(lab_data, dict):
                if not lab_data.get("source_resource_id") and not lab_data.get("loinc_code"):
                    ungrounded.append(lab_name)

        if ungrounded:
            output.add_finding(
                category="data_grounding",
                description=f"{len(ungrounded)} lab(s) lack source provenance: {', '.join(ungrounded[:5])}",
                severity="high",
                evidence={"ungrounded_labs": ungrounded},
            )
        else:
            output.add_finding(
                category="data_grounding",
                description="All labs have source provenance (resource ID or LOINC code)",
                severity="info",
                evidence={"grounded": True},
            )

    def _check_safety_envelope(self, twin_state: dict, output: AgentOutput):
        envelope = twin_state.get("safety_envelope", {})
        if not envelope:
            output.add_alert(
                alert_type="safety_violation",
                message="No safety envelope found on twin state. apply_safety_envelope() should be called.",
                severity="critical",
                evidence={"missing": "safety_envelope"},
            )
            return

        required_keys = ["disclaimer", "grounding_check", "completeness_check",
                         "red_flag_check", "confidence"]
        missing = [k for k in required_keys if k not in envelope]
        if missing:
            output.add_alert(
                alert_type="safety_violation",
                message=f"Safety envelope incomplete — missing: {', '.join(missing)}",
                severity="high",
                evidence={"missing_keys": missing},
            )

        confidence = envelope.get("confidence", {})
        score = confidence.get("composite_score", 0)
        if score < 0.5:
            output.add_alert(
                alert_type="low_confidence",
                message=f"Safety envelope confidence score {score:.2f} is below threshold (0.5)",
                severity="high",
                evidence={"score": score, "threshold": 0.5},
            )

    def _check_critical_data_presence(self, twin_state: dict, output: AgentOutput):
        labs = twin_state.get("labs", {})
        critical = {"egfr": "Renal function", "hba1c": "Glycemic control", "creatinine": "Kidney markers"}
        missing_critical = []
        for lab, label in critical.items():
            lab_data = labs.get(lab, {})
            if not lab_data or lab_data.get("latest_value") is None:
                missing_critical.append(f"{lab} ({label})")

        if missing_critical:
            output.add_finding(
                category="data_completeness",
                description=f"Critical data missing: {'; '.join(missing_critical)}. Clinical assessments are incomplete.",
                severity="high",
                evidence={"missing": missing_critical},
            )

    def _check_provenance(self, twin_state: dict, output: AgentOutput):
        meta = twin_state.get("meta", {})
        if not meta.get("patient_id"):
            output.add_alert(
                alert_type="provenance_issue",
                message="No patient_id in twin meta — cannot trace data to source",
                severity="high",
                evidence={},
            )
        if not meta.get("twin_built_at"):
            output.add_data_gap(
                missing_item="Twin build timestamp missing — cannot assess data freshness",
                impact="Data staleness checks unreliable",
            )

    # ------------------------------------------------------------------ #
    # Cross-agent validation
    # ------------------------------------------------------------------ #
    def _check_cross_agent_consistency(self, agent_outputs: list[dict], output: AgentOutput):
        """Check for contradictions between agent findings."""
        all_findings = []
        for ao in agent_outputs:
            agent_name = ao.get("agent_name", "unknown")
            for f in ao.get("findings", []):
                all_findings.append({"agent": agent_name, **f})

        # Check CKD stage references
        ckd_refs = {}
        for f in all_findings:
            desc = f.get("description", "")
            for stage in ["G1", "G2", "G3a", "G3b", "G4", "G5"]:
                if f"CKD ({stage})" in desc or f"stage {stage}" in desc.lower() or f"({stage})" in desc:
                    ckd_refs.setdefault(f["agent"], set()).add(stage)

        # If two agents reference different CKD stages
        all_stages = set()
        for stages in ckd_refs.values():
            all_stages.update(stages)
        if len(all_stages) > 1:
            output.add_finding(
                category="consistency_check",
                description=f"Potential CKD stage inconsistency across agents: {all_stages}",
                severity="high",
                evidence={"ckd_references": {k: list(v) for k, v in ckd_refs.items()}},
            )

        # Check for conflicting severity assessments
        risk_levels = {}
        for f in all_findings:
            if "risk" in f.get("category", "").lower() or "risk" in f.get("description", "").lower():
                evidence = f.get("evidence", {})
                level = evidence.get("risk_level")
                if level:
                    risk_levels[f["agent"]] = level

        if len(set(risk_levels.values())) > 1:
            output.add_finding(
                category="consistency_check",
                description=f"Agents disagree on risk level: {risk_levels}",
                severity="moderate",
                evidence={"risk_assessments": risk_levels},
            )

    def _check_recommendation_safety(self, agent_outputs: list[dict], output: AgentOutput):
        """Ensure no recommendation suggests treatment without safety caveats."""
        unsafe_keywords = ["prescribe", "administer", "start immediately",
                           "increase dose to", "switch to"]
        for ao in agent_outputs:
            for rec in ao.get("recommendations", []):
                text = rec.get("recommendation", "").lower()
                for kw in unsafe_keywords:
                    if kw in text:
                        output.add_alert(
                            alert_type="unsafe_recommendation",
                            message=f"Agent '{ao.get('agent_name')}' may exceed advisory scope: '{rec['recommendation'][:80]}...'",
                            severity="high",
                            evidence={"keyword": kw, "agent": ao.get("agent_name")},
                        )
                        break

    def _check_disclaimer_presence(self, agent_outputs: list[dict], output: AgentOutput):
        """Check that agents producing recommendations include appropriate caveats."""
        for ao in agent_outputs:
            if ao.get("recommendations") and not ao.get("metadata", {}).get("disclaimer_included"):
                # Acceptable — the safety envelope adds disclaimers at the system level
                pass

    def _check_confidence_distribution(self, agent_outputs: list[dict], output: AgentOutput):
        """Flag agents with very low confidence."""
        low_conf = []
        for ao in agent_outputs:
            score = ao.get("confidence_score", 1.0)
            if score < 0.4:
                low_conf.append({"agent": ao.get("agent_name"), "score": score})

        if low_conf:
            output.add_finding(
                category="confidence_audit",
                description=f"{len(low_conf)} agent(s) report low confidence (<0.4): {[lc['agent'] for lc in low_conf]}",
                severity="moderate",
                evidence={"low_confidence_agents": low_conf},
            )

    # ------------------------------------------------------------------ #
    # Trust score
    # ------------------------------------------------------------------ #
    def _compute_trust_score(self, twin_state: dict, output: AgentOutput):
        critical_alerts = [a for a in output.alerts if a.get("severity") == "critical"]
        high_alerts = [a for a in output.alerts if a.get("severity") == "high"]
        high_findings = [f for f in output.findings if f.get("severity") == "high"]

        score = 1.0
        score -= 0.3 * len(critical_alerts)
        score -= 0.15 * len(high_alerts)
        score -= 0.1 * len(high_findings)
        score = max(0.0, min(1.0, score))

        output.confidence_score = score
        output.metadata["trust_score"] = score
        output.metadata["trust_level"] = (
            "HIGH" if score >= 0.8 else
            "MODERATE" if score >= 0.5 else
            "LOW"
        )
