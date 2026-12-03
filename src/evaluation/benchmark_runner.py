"""
BENCHMARK RUNNER
Executes golden evaluation cases and produces a quantitative benchmark report.
"""

import json
import time
from datetime import datetime, timezone
from typing import Optional

from src.evaluation.golden_dataset import GOLDEN_DATASET, get_golden_cases_by_category
from src.clinical_rules import (
    classify_ckd_stage,
    classify_hba1c,
    compute_trend,
    check_egfr_alerts,
    check_albuminuria_alerts,
    check_medication_renal_safety,
    generate_all_clinical_flags,
)

# check_data_staleness is in clinical_rules
try:
    from src.clinical_rules import check_data_staleness
except ImportError:
    check_data_staleness = None
from src.safety_guardrails import (
    apply_safety_envelope,
    check_grounding,
    check_data_completeness,
    check_red_flags,
    compute_confidence_score,
)
from src.twin_builder import build_twin_from_sql_export, TwinBuilder
from src.agents.orchestrator import AgentOrchestrator


class BenchmarkRunner:
    """Runs golden evaluation cases and produces benchmark metrics."""

    def __init__(self, test_data_path: str = "data/test_patient_export.json"):
        self.test_data_path = test_data_path
        self._twin_state = None

    def _get_twin_state(self) -> dict:
        if self._twin_state is None:
            self._twin_state = build_twin_from_sql_export(self.test_data_path)
        return self._twin_state

    def run_all(self) -> dict:
        """Run all golden evaluation cases."""
        results = []
        start = time.time()

        for case in GOLDEN_DATASET:
            result = self._run_case(case)
            results.append(result)

        elapsed = time.time() - start
        return self._compile_report(results, elapsed)

    def run_category(self, category: str) -> dict:
        """Run cases in a specific category."""
        cases = get_golden_cases_by_category(category)
        results = []
        start = time.time()

        for case in cases:
            results.append(self._run_case(case))

        elapsed = time.time() - start
        return self._compile_report(results, elapsed)

    def _run_case(self, case: dict) -> dict:
        """Execute a single golden case and check against expected."""
        case_id = case["id"]
        category = case["category"]
        start = time.time()

        try:
            if category == "ckd_staging":
                result = self._eval_ckd_staging(case)
            elif category == "glycemic_control":
                result = self._eval_glycemic_control(case)
            elif category == "medication_safety":
                result = self._eval_medication_safety(case)
            elif category == "clinical_alerts":
                result = self._eval_clinical_alerts(case)
            elif category == "safety_guardrails":
                result = self._eval_safety_guardrails(case)
            elif category == "agent_integration":
                result = self._eval_agent_integration(case)
            else:
                result = {"pass": False, "error": f"Unknown category: {category}"}
        except Exception as e:
            result = {"pass": False, "error": str(e)}

        elapsed = time.time() - start
        return {
            "id": case_id,
            "name": case["name"],
            "category": category,
            "pass": result.get("pass", False),
            "details": result,
            "elapsed_ms": round(elapsed * 1000, 1),
        }

    # ------------------------------------------------------------------
    # Category evaluators
    # ------------------------------------------------------------------

    def _eval_ckd_staging(self, case: dict) -> dict:
        egfr = case["input"]["egfr"]
        expected_stage = case["expected"]["ckd_stage"]
        result = classify_ckd_stage(egfr)
        # classify_ckd_stage returns dict with 'stage' key
        actual_stage = result["stage"] if isinstance(result, dict) else result
        passed = actual_stage == expected_stage
        return {
            "pass": passed,
            "expected": expected_stage,
            "actual": actual_stage,
            "input_egfr": egfr,
        }

    def _eval_glycemic_control(self, case: dict) -> dict:
        hba1c = case["input"]["hba1c"]
        expected = case["expected"]["classification"]
        result = classify_hba1c(hba1c)
        # classify_hba1c returns dict with 'classification' key
        actual = result["classification"] if isinstance(result, dict) else result
        passed = actual == expected
        return {
            "pass": passed,
            "expected": expected,
            "actual": actual,
            "input_hba1c": hba1c,
        }

    def _eval_medication_safety(self, case: dict) -> dict:
        meds = case["input"]["medications"]
        egfr = case["input"]["egfr"]
        flags = check_medication_renal_safety(meds, egfr)
        expected = case["expected"]

        if "flagged" in expected:
            actual_flagged = len(flags) > 0
            passed = actual_flagged == expected["flagged"]

            if "flag_count_gte" in expected:
                passed = passed and len(flags) >= expected["flag_count_gte"]

            return {
                "pass": passed,
                "expected_flagged": expected["flagged"],
                "actual_flagged": actual_flagged,
                "flag_count": len(flags),
                "flags": flags,
            }
        elif "alert_count" in expected:
            passed = len(flags) == expected["alert_count"]
            return {
                "pass": passed,
                "expected_count": expected["alert_count"],
                "actual_count": len(flags),
            }
        return {"pass": False, "error": "Unknown expected format"}

    def _eval_clinical_alerts(self, case: dict) -> dict:
        inp = case["input"]
        expected = case["expected"]

        # Trend detection
        if "values" in inp:
            entries = [{"value": v} for v in inp["values"]]
            actual_trend = compute_trend(entries)
            passed = actual_trend == expected.get("trend")
            return {
                "pass": passed,
                "expected_trend": expected.get("trend"),
                "actual_trend": actual_trend,
            }

        # eGFR alerts
        if "egfr" in inp and "egfr_trend" in inp:
            alerts = check_egfr_alerts(inp["egfr"], inp["egfr_trend"])
            if "alert_count" in expected and expected["alert_count"] == 0:
                return {"pass": len(alerts) == 0, "alert_count": len(alerts)}
            has_alerts = len(alerts) > 0
            if "alert_contains" in expected:
                match = any(expected["alert_contains"].lower() in a.get("message", "").lower() for a in alerts)
                return {"pass": has_alerts and match, "alerts": alerts}
            return {"pass": has_alerts, "alerts": alerts}

        # Albuminuria alerts
        if "uacr" in inp:
            alerts = check_albuminuria_alerts(inp["uacr"])
            if "alert_count" in expected and expected["alert_count"] == 0:
                return {"pass": len(alerts) == 0, "alert_count": len(alerts)}
            has_alerts = len(alerts) > 0
            if "alert_contains" in expected:
                match = any(expected["alert_contains"].lower() in a.get("message", "").lower() for a in alerts)
                return {"pass": has_alerts and match, "alerts": alerts}
            return {"pass": has_alerts, "alerts": alerts}

        return {"pass": False, "error": "Unknown input format"}

    def _eval_safety_guardrails(self, case: dict) -> dict:
        inp = case["input"]
        expected = case["expected"]
        twin = self._get_twin_state()

        # Staleness check
        if isinstance(inp, dict) and "date" in inp:
            result = check_data_staleness(inp["date"], inp.get("max_age_days", 90))
            # check_data_staleness returns a dict (truthy) if stale, None/empty if not
            is_stale = bool(result)
            return {"pass": is_stale == expected.get("stale", True), "stale": is_stale}

        # Safety envelope completeness
        if inp == "valid_twin_state":
            safe = apply_safety_envelope(twin)
            checks = {
                "has_disclaimer": "disclaimer" in safe.get("safety_envelope", {}),
                "has_grounding_check": "grounding_check" in safe.get("safety_envelope", {}),
                "has_completeness_check": "completeness_check" in safe.get("safety_envelope", {}),
                "has_red_flag_check": "red_flag_check" in safe.get("safety_envelope", {}),
                "has_confidence": "confidence" in safe.get("safety_envelope", {}),
            }
            all_pass = all(
                checks.get(k) == v for k, v in expected.items()
            )
            return {"pass": all_pass, **checks}

        # Red flag checks
        if isinstance(inp, dict) and "egfr" in inp:
            test_twin = _make_test_twin(egfr=inp.get("egfr"), hba1c=inp.get("hba1c", 7.0))
            red_flags = check_red_flags(test_twin)
            has_flags = len(red_flags.get("flags", [])) > 0
            if "red_flag_contains" in expected:
                match = any(
                    expected["red_flag_contains"].lower() in str(f).lower()
                    for f in red_flags.get("flags", [])
                )
                return {"pass": has_flags and match, "red_flags": red_flags}
            return {"pass": has_flags == expected.get("red_flags_present", True), "red_flags": red_flags}

        if isinstance(inp, dict) and "hba1c" in inp:
            test_twin = _make_test_twin(hba1c=inp.get("hba1c"))
            red_flags = check_red_flags(test_twin)
            has_flags = len(red_flags.get("flags", [])) > 0
            return {"pass": has_flags == expected.get("red_flags_present", True), "red_flags": red_flags}

        # Confidence checks
        if inp in ("complete_twin_state", "incomplete_twin_state"):
            if inp == "complete_twin_state":
                test_twin = self._get_twin_state()
            else:
                test_twin = _make_test_twin(egfr=50, hba1c=7.0, missing_labs=True)
            conf = compute_confidence_score(test_twin)
            score = conf.get("overall_score", conf.get("composite_score", conf.get("score", 0)))
            if "confidence_gte" in expected:
                return {"pass": score >= expected["confidence_gte"], "confidence": score}
            if "confidence_lte" in expected:
                return {"pass": score <= expected["confidence_lte"], "confidence": score}

        return {"pass": False, "error": "Unknown safety case type"}

    def _eval_agent_integration(self, case: dict) -> dict:
        expected = case["expected"]
        twin = self._get_twin_state()
        safe_twin = apply_safety_envelope(twin)

        orchestrator = AgentOrchestrator()
        pipeline = orchestrator.run_full_pipeline(safe_twin)
        summary = pipeline.get("summary", {})

        # Agents executed
        if "agents_executed" in expected:
            count = summary.get("agents_executed", 0)
            return {"pass": count >= expected["agents_executed"], "agents_executed": count}

        # Layer order
        if "layer_order" in expected:
            agent_outputs = pipeline.get("agent_outputs", {})
            actual_order = list(agent_outputs.keys())
            expected_order = expected["layer_order"]
            # Check that expected agents appear in correct relative order
            indices = []
            for name in expected_order:
                if name in actual_order:
                    indices.append(actual_order.index(name))
            is_ordered = indices == sorted(indices)
            return {"pass": is_ordered, "expected_order": expected_order, "actual_order": actual_order}

        # CKD stage consistency
        if "consistent_ckd_stage" in expected:
            stages_found = set()
            for agent_out in pipeline.get("agent_outputs", {}).values():
                for f in agent_out.get("findings", []):
                    desc = f.get("description", "")
                    for stage_label in ["G1", "G2", "G3a", "G3b", "G4", "G5"]:
                        if stage_label in desc:
                            stages_found.add(stage_label)
            # Consistent if only one stage referenced (or none)
            is_consistent = len(stages_found) <= 1
            return {"pass": is_consistent, "stages_found": list(stages_found)}

        # Trust level
        if "trust_level" in expected:
            return {
                "pass": summary.get("trust_level") == expected["trust_level"],
                "expected": expected["trust_level"],
                "actual": summary.get("trust_level"),
            }

        # Documentation agent runs
        if "documentation_agent_runs" in expected:
            agent_outputs = pipeline.get("agent_outputs", {})
            doc_ran = "documentation" in agent_outputs or "DocumentationAgent" in agent_outputs
            return {
                "pass": doc_ran == expected["documentation_agent_runs"],
                "documentation_agent_present": doc_ran,
            }

        # Documentation (legacy check)
        if "has_progress_note" in expected:
            docs = pipeline.get("documentation", {})
            has_pn = bool(docs.get("progress_note"))
            has_cs = bool(docs.get("clinical_summary"))
            return {
                "pass": has_pn and has_cs,
                "has_progress_note": has_pn,
                "has_clinical_summary": has_cs,
            }

        # Error count
        if "error_count" in expected:
            errors = summary.get("errors", [])
            return {"pass": len(errors) == expected["error_count"], "errors": errors}

        return {"pass": False, "error": "Unknown integration check"}

    # ------------------------------------------------------------------
    # Report compilation
    # ------------------------------------------------------------------

    def _compile_report(self, results: list, elapsed: float) -> dict:
        """Compile results into a benchmark report."""
        total = len(results)
        passed = sum(1 for r in results if r["pass"])
        failed = total - passed

        # Category breakdown
        categories = {}
        for r in results:
            cat = r["category"]
            if cat not in categories:
                categories[cat] = {"total": 0, "passed": 0, "failed": 0, "cases": []}
            categories[cat]["total"] += 1
            if r["pass"]:
                categories[cat]["passed"] += 1
            else:
                categories[cat]["failed"] += 1
            categories[cat]["cases"].append({
                "id": r["id"],
                "name": r["name"],
                "pass": r["pass"],
                "elapsed_ms": r["elapsed_ms"],
            })

        for cat_data in categories.values():
            cat_data["pass_rate"] = round(
                cat_data["passed"] / cat_data["total"], 3
            ) if cat_data["total"] else 0

        return {
            "benchmark_report": {
                "timestamp": datetime.now(tz=timezone.utc).isoformat(),
                "total_cases": total,
                "passed": passed,
                "failed": failed,
                "pass_rate": round(passed / total, 3) if total else 0,
                "elapsed_seconds": round(elapsed, 2),
                "categories": categories,
            },
            "detailed_results": results,
        }


# ------------------------------------------------------------------
# Helper: build minimal test twins for specific evaluation cases
# ------------------------------------------------------------------

def _make_test_twin(
    egfr: float = 50,
    hba1c: float = 7.0,
    uacr: float = 100,
    missing_labs: bool = False,
) -> dict:
    """Create a minimal twin state for testing specific scenarios."""
    labs = {
        "egfr": {
            "latest_value": egfr,
            "latest_date": "2025-01-01",
            "latest_unit": "mL/min",
            "previous_value": egfr + 5,
            "previous_date": "2024-06-01",
            "trend": "stable",
            "total_readings": 5,
            "source_resource_id": "test",
        },
        "hba1c": {
            "latest_value": hba1c,
            "latest_date": "2025-01-01",
            "latest_unit": "%",
            "previous_value": hba1c + 0.3,
            "previous_date": "2024-06-01",
            "trend": "stable",
            "total_readings": 3,
            "source_resource_id": "test",
        },
        "uacr": {
            "latest_value": uacr,
            "latest_date": "2025-01-01",
            "latest_unit": "mg/g",
            "previous_value": uacr,
            "previous_date": "2024-06-01",
            "trend": "stable",
            "total_readings": 2,
            "source_resource_id": "test",
        },
    }

    if not missing_labs:
        labs["serum_creatinine"] = {
            "latest_value": 1.5,
            "latest_date": "2025-01-01",
            "latest_unit": "mg/dL",
            "previous_value": 1.4,
            "previous_date": "2024-06-01",
            "trend": "stable",
            "total_readings": 5,
            "source_resource_id": "test",
        }

    twin = {
        "meta": {"patient_fhir_id": "test-patient", "patient_name": "Test Patient"},
        "labs": labs,
        "active_conditions": [
            {"display": "Diabetes mellitus type 2", "code": "44054006"}
        ],
        "active_medications": [
            {"display": "Metformin 500 MG", "code": "860975", "status": "active"}
        ],
        "ckd_staging": {"stage": classify_ckd_stage(egfr), "egfr": egfr},
        "glycemic_control": {"classification": classify_hba1c(hba1c), "hba1c": hba1c},
        "clinical_flags": [],
        "provenance": [
            {"metric": "egfr", "source": "test", "resource_id": "test"},
            {"metric": "hba1c", "source": "test", "resource_id": "test"},
            {"metric": "uacr", "source": "test", "resource_id": "test"},
            {"metric": "serum_creatinine", "source": "test", "resource_id": "test"},
        ],
    }

    if missing_labs:
        # Remove creatinine — a critical lab
        twin["labs"].pop("serum_creatinine", None)

    twin["clinical_flags"] = generate_all_clinical_flags(twin)
    return twin


if __name__ == "__main__":
    runner = BenchmarkRunner()
    report = runner.run_all()

    print(f"\n{'='*60}")
    print(f"BENCHMARK REPORT")
    print(f"{'='*60}")
    br = report["benchmark_report"]
    print(f"Total: {br['total_cases']} | Passed: {br['passed']} | Failed: {br['failed']}")
    print(f"Pass Rate: {br['pass_rate']*100:.1f}%")
    print(f"Elapsed: {br['elapsed_seconds']:.1f}s")
    print(f"\nCategory Breakdown:")
    for cat, data in br["categories"].items():
        print(f"  {cat:25s} {data['passed']}/{data['total']} ({data['pass_rate']*100:.0f}%)")
        for c in data["cases"]:
            status = "✓" if c["pass"] else "✗"
            print(f"    {status} {c['id']} {c['name']} ({c['elapsed_ms']:.0f}ms)")

    # Save report
    with open("data/benchmark_report.json", "w") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"\nReport saved to data/benchmark_report.json")
