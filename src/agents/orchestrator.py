"""
AGENT ORCHESTRATOR
Coordinates execution of all 8 agents in the correct order,
manages data flow, and produces an integrated clinical report.
"""

import sys, os, json
from datetime import datetime, timezone
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from src.agents.patient_data_agent import PatientDataAgent
from src.agents.clinical_monitoring_agent import ClinicalMonitoringAgent
from src.agents.medication_safety_agent import MedicationSafetyAgent
from src.agents.clinical_reasoning_agent import ClinicalReasoningAgent
from src.agents.evidence_agent import ClinicalEvidenceAgent
from src.agents.simulation_agent import SimulationAgent
from src.agents.trust_safety_agent import TrustSafetyAgent
from src.agents.documentation_agent import ClinicalDocumentationAgent


class AgentOrchestrator:
    """
    Orchestrates the 8-agent clinical intelligence pipeline.

    Execution order:
    Layer 1 (data): PatientDataAgent, ClinicalMonitoringAgent, MedicationSafetyAgent
    Layer 2 (reasoning): ClinicalReasoningAgent, ClinicalEvidenceAgent
    Layer 3 (simulation): SimulationAgent (if scenario provided)
    Layer 4 (validation): TrustSafetyAgent
    Layer 5 (documentation): ClinicalDocumentationAgent
    """

    def __init__(self):
        self.agents = {
            "patient_data": PatientDataAgent(),
            "clinical_monitoring": ClinicalMonitoringAgent(),
            "medication_safety": MedicationSafetyAgent(),
            "clinical_reasoning": ClinicalReasoningAgent(),
            "clinical_evidence": ClinicalEvidenceAgent(),
            "simulation": SimulationAgent(),
            "trust_safety": TrustSafetyAgent(),
            "documentation": ClinicalDocumentationAgent(),
        }

    def run_full_pipeline(self, twin_state: dict, scenario: dict | None = None) -> dict:
        """
        Execute all agents in order and return integrated results.

        Args:
            twin_state: The digital twin state dict.
            scenario: Optional what-if scenario for simulation agent.

        Returns:
            Integrated pipeline result with all agent outputs.
        """
        pipeline_start = datetime.now(tz=timezone.utc)
        results = {
            "pipeline_version": "1.0.0",
            "started_at": pipeline_start.isoformat(),
            "patient_id": twin_state.get("meta", {}).get("patient_id", "unknown"),
            "agent_outputs": {},
            "errors": [],
        }

        # --- Layer 1: Data agents (can run in parallel) ---
        layer1_agents = ["patient_data", "clinical_monitoring", "medication_safety"]
        for name in layer1_agents:
            results["agent_outputs"][name] = self._run_agent(name, twin_state, results)

        # --- Layer 2: Reasoning agents ---
        layer2_agents = ["clinical_reasoning", "clinical_evidence"]
        for name in layer2_agents:
            results["agent_outputs"][name] = self._run_agent(name, twin_state, results)

        # --- Layer 3: Simulation (optional) ---
        if scenario:
            sim_agent = self.agents["simulation"]
            try:
                sim_result = sim_agent.simulate_event(twin_state, scenario)
                results["agent_outputs"]["simulation"] = {
                    "agent_name": sim_agent.name,
                    "simulation_result": sim_result,
                    "status": "completed",
                }
            except Exception as e:
                results["errors"].append({"agent": "simulation", "error": str(e)})
                results["agent_outputs"]["simulation"] = {"status": "error", "error": str(e)}
        else:
            results["agent_outputs"]["simulation"] = self._run_agent("simulation", twin_state, results)

        # --- Layer 4: Trust & Safety validation of all outputs ---
        agent_output_dicts = [
            v for k, v in results["agent_outputs"].items()
            if k != "trust_safety" and isinstance(v, dict) and "findings" in v
        ]
        try:
            ts_agent = self.agents["trust_safety"]
            ts_output = ts_agent.validate_agent_outputs(twin_state, agent_output_dicts)
            results["agent_outputs"]["trust_safety"] = ts_output.to_dict()
        except Exception as e:
            results["errors"].append({"agent": "trust_safety", "error": str(e)})
            results["agent_outputs"]["trust_safety"] = self._run_agent("trust_safety", twin_state, results)

        # --- Layer 5: Documentation ---
        doc_agent = self.agents["documentation"]
        try:
            summary = doc_agent.generate_clinical_summary(twin_state)
            progress_note = doc_agent.generate_progress_note(twin_state, agent_output_dicts)
            results["agent_outputs"]["documentation"] = {
                "agent_name": doc_agent.name,
                "clinical_summary": summary,
                "progress_note": progress_note,
                "status": "completed",
            }
            if scenario and "simulation" in results["agent_outputs"]:
                sim_data = results["agent_outputs"]["simulation"].get("simulation_result")
                if sim_data:
                    sim_report = doc_agent.generate_simulation_report(sim_data)
                    results["agent_outputs"]["documentation"]["simulation_report"] = sim_report
        except Exception as e:
            results["errors"].append({"agent": "documentation", "error": str(e)})

        # --- Pipeline summary ---
        pipeline_end = datetime.now(tz=timezone.utc)
        results["completed_at"] = pipeline_end.isoformat()
        results["duration_seconds"] = (pipeline_end - pipeline_start).total_seconds()
        results["summary"] = self._build_summary(results)

        return results

    def _run_agent(self, name: str, twin_state: dict, results: dict) -> dict:
        """Run a single agent and return its output dict."""
        agent = self.agents[name]
        try:
            output = agent.execute(twin_state)
            return output.to_dict()
        except Exception as e:
            results["errors"].append({"agent": name, "error": str(e)})
            return {"agent_name": agent.name, "status": "error", "error": str(e)}

    def _build_summary(self, results: dict) -> dict:
        """Build a pipeline execution summary."""
        total_findings = 0
        total_alerts = 0
        total_recommendations = 0
        critical_items = []
        agent_statuses = {}

        for name, output in results["agent_outputs"].items():
            if isinstance(output, dict):
                findings = output.get("findings", [])
                alerts = output.get("alerts", [])
                recs = output.get("recommendations", [])
                total_findings += len(findings)
                total_alerts += len(alerts)
                total_recommendations += len(recs)

                for a in alerts:
                    if a.get("severity") == "critical":
                        critical_items.append({"source": name, "message": a.get("message", "")})

                status = output.get("status", "completed" if "findings" in output else "unknown")
                agent_statuses[name] = status

        trust_output = results["agent_outputs"].get("trust_safety", {})
        trust_level = trust_output.get("metadata", {}).get("trust_level", "UNKNOWN")

        return {
            "agents_executed": len(results["agent_outputs"]),
            "agents_succeeded": sum(1 for s in agent_statuses.values() if s == "completed" or s not in ("error",)),
            "total_findings": total_findings,
            "total_alerts": total_alerts,
            "total_recommendations": total_recommendations,
            "critical_items": critical_items,
            "trust_level": trust_level,
            "errors": results["errors"],
        }


# ------------------------------------------------------------------ #
# CLI runner
# ------------------------------------------------------------------ #
if __name__ == "__main__":
    from src.twin_builder import TwinBuilder

    print("=" * 60)
    print("Healthcare Digital Twin \u2014 Agent Orchestrator")
    print("=" * 60)

    # Build twin from local test data
    builder = TwinBuilder()
    test_path = os.path.join(os.path.dirname(__file__), "..", "..", "data", "test_patient_export.json")
    if os.path.exists(test_path):
        from src.twin_builder import build_twin_from_sql_export
        twin = build_twin_from_sql_export(test_path)
    else:
        twin = builder.build_from_local_data()

    if not twin:
        print("ERROR: Could not build twin state")
        sys.exit(1)

    # Apply safety envelope
    from src.safety_guardrails import apply_safety_envelope
    twin = apply_safety_envelope(twin)

    # Run full pipeline
    orchestrator = AgentOrchestrator()
    result = orchestrator.run_full_pipeline(twin)

    print(f"\nPipeline completed in {result['duration_seconds']:.2f}s")
    print(f"Patient: {result['patient_id']}")
    summary = result["summary"]
    print(f"Agents: {summary['agents_executed']} executed")
    print(f"Findings: {summary['total_findings']}")
    print(f"Alerts: {summary['total_alerts']}")
    print(f"Recommendations: {summary['total_recommendations']}")
    print(f"Critical items: {len(summary['critical_items'])}")
    print(f"Trust level: {summary['trust_level']}")
    if summary["errors"]:
        print(f"Errors: {len(summary['errors'])}")
        for e in summary["errors"]:
            print(f"  - {e['agent']}: {e['error']}")

    # Save result
    out_path = os.path.join(os.path.dirname(__file__), "..", "..", "data", "pipeline_result.json")
    with open(out_path, "w") as f:
        json.dump(result, f, indent=2, default=str)
    print(f"\nFull result saved to {out_path}")
