"""
Phase 10: FastAPI Service Layer for Healthcare Digital Twin.
Provides REST endpoints for health checks, patient listing, and twin state retrieval.

Usage:
  uvicorn src.api:app --host 0.0.0.0 --port 8000 --reload
  # or
  python src/api.py
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

# Ensure project root on path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

try:
    from fastapi import FastAPI, HTTPException, Query
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import JSONResponse
except ImportError:
    print("FastAPI not installed. Run: pip install fastapi uvicorn --break-system-packages")
    sys.exit(1)

from config.settings import SUPABASE_URL, SUPABASE_KEY
from src.twin_builder import TwinBuilder, SupabaseClient, build_twin_from_sql_export
from src.clinical_rules import generate_all_clinical_flags

app = FastAPI(
    title="Healthcare Digital Twin API",
    description="Clinical digital twin service for T2DM + CKD patient management. "
                "Provides deterministic, rule-based clinical decision support — NOT a diagnostic tool.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Shared state ---
_client: Optional[SupabaseClient] = None
_builder: Optional[TwinBuilder] = None
SNAPSHOT_DIR = PROJECT_ROOT / "data" / "twin_snapshots"


def get_client() -> SupabaseClient:
    global _client
    if _client is None:
        _client = SupabaseClient()
    return _client


def get_builder() -> TwinBuilder:
    global _builder
    if _builder is None:
        _builder = TwinBuilder(get_client())
    return _builder


# --- Endpoints ---

@app.get("/health", tags=["System"])
async def health_check():
    """Health check endpoint."""
    supabase_ok = bool(SUPABASE_URL and SUPABASE_KEY)
    return {
        "status": "healthy",
        "service": "Healthcare Digital Twin API",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "supabase_configured": supabase_ok,
        "disclaimer": "This system is for clinical decision support only. Not a diagnostic tool. "
                       "All outputs require clinician review before clinical action.",
    }


@app.get("/patients", tags=["Patients"])
async def list_patients():
    """List all patients in the system."""
    client = get_client()
    if not client.available:
        # Fall back to snapshot files
        snapshots = list(SNAPSHOT_DIR.glob("twin_*.json")) if SNAPSHOT_DIR.exists() else []
        patients = []
        for snap_path in snapshots:
            with open(snap_path) as f:
                twin = json.load(f)
                patients.append({
                    "fhir_id": twin["meta"]["patient_fhir_id"],
                    "name": twin["meta"]["patient_name"],
                    "birth_date": twin["meta"]["birth_date"],
                    "gender": twin["meta"]["gender"],
                    "ckd_stage": twin["ckd_staging"].get("stage"),
                    "snapshot_available": True,
                })
        return {"patients": patients, "count": len(patients), "source": "snapshots"}

    try:
        patients = client.query("patients", {"select": "fhir_id,full_name,birth_date,gender", "order": "full_name.asc"})
        result = []
        for p in patients:
            result.append({
                "id": p["fhir_id"],
                "fhir_id": p["fhir_id"],
                "name": p.get("full_name") or "",
                "birth_date": p.get("birth_date"),
                "gender": p.get("gender"),
            })
        return {"patients": result, "count": len(result), "source": "supabase"}
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Database error: {e}")


@app.get("/patients/{fhir_id}/twin", tags=["Digital Twin"])
async def get_patient_twin(
    fhir_id: str,
    refresh: bool = Query(False, description="Force rebuild from database (ignore cached snapshot)")
):
    """
    Get the Digital Twin State for a specific patient.
    Returns longitudinal lab summaries, CKD staging, medication safety flags, and clinical alerts.

    **DISCLAIMER**: This output is for clinical decision support only. It does NOT constitute
    a diagnosis or treatment recommendation. All findings require review by a qualified clinician.
    """
    # Try cached snapshot first (unless refresh requested)
    if not refresh and SNAPSHOT_DIR.exists():
        snapshot_path = SNAPSHOT_DIR / f"twin_{fhir_id[:8]}.json"
        if snapshot_path.exists():
            with open(snapshot_path) as f:
                twin = json.load(f)
                twin["_source"] = "cached_snapshot"
                twin["_disclaimer"] = ("Clinical decision support only. "
                                        "Not a diagnostic tool. Clinician review required.")
                return twin

    # Build fresh from Supabase
    builder = get_builder()
    if not builder.client.available:
        # Try local export
        export_path = PROJECT_ROOT / "data" / "test_patient_export.json"
        if export_path.exists():
            try:
                twin = build_twin_from_sql_export(str(export_path))
                if twin["meta"]["patient_fhir_id"] == fhir_id:
                    twin["_source"] = "local_export"
                    twin["_disclaimer"] = ("Clinical decision support only. "
                                            "Not a diagnostic tool. Clinician review required.")
                    return twin
            except Exception:
                pass
        raise HTTPException(status_code=503, detail="Supabase not configured and no local data available")

    try:
        twin = builder.build_from_supabase(fhir_id)
        twin["_source"] = "live_supabase"
        twin["_disclaimer"] = ("Clinical decision support only. "
                                "Not a diagnostic tool. Clinician review required.")
        return twin
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Twin build error: {e}")


@app.get("/patients/{fhir_id}/flags", tags=["Clinical Flags"])
async def get_patient_flags(
    fhir_id: str,
    severity: Optional[str] = Query(None, description="Filter by severity: critical, high, moderate, warning")
):
    """Get clinical flags/alerts for a patient."""
    # Get twin state first
    twin_response = await get_patient_twin(fhir_id)
    flags = twin_response.get("clinical_flags", [])

    if severity:
        flags = [f for f in flags if f.get("severity") == severity]

    return {
        "patient_fhir_id": fhir_id,
        "patient_name": twin_response["meta"]["patient_name"],
        "flags": flags,
        "total": len(flags),
        "disclaimer": "Clinical decision support only. Clinician review required.",
    }


@app.get("/cohort/summary", tags=["Cohort"])
async def get_cohort_summary():
    """Get the latest cohort summary from the pipeline."""
    summary_path = SNAPSHOT_DIR / "cohort_summary.json"
    if not summary_path.exists():
        raise HTTPException(status_code=404, detail="No cohort summary available. Run the pipeline first.")
    with open(summary_path) as f:
        return json.load(f)


if __name__ == "__main__":
    try:
        import uvicorn
    except ImportError:
        print("uvicorn not installed. Run: pip install uvicorn --break-system-packages")
        sys.exit(1)
    uvicorn.run(app, host="0.0.0.0", port=8000)


# ======================================================================
# Routes used by the n8n workflows (thin wrappers over the twin builder)
# ======================================================================

@app.get("/cohort/ids", tags=["n8n"])
async def n8n_cohort_ids():
    """Flat list of patients. n8n turns each array element into one workflow item."""
    listing = await list_patients()
    return [{"id": p["fhir_id"], "name": p["name"]} for p in listing["patients"]]


@app.get("/twin/{fhir_id}", tags=["n8n"])
async def n8n_get_twin(fhir_id: str):
    """Twin state for one patient (alias used by the Agent Pipeline workflow)."""
    return await get_patient_twin(fhir_id, refresh=True)


@app.post("/twin/{fhir_id}/build", tags=["n8n"])
async def n8n_build_twin(fhir_id: str):
    """Rebuild one twin from Supabase and report success (used by the Twin Builder workflow)."""
    twin = await get_patient_twin(fhir_id, refresh=True)
    return {
        "status": "built",
        "patient_id": fhir_id,
        "patient_name": twin["meta"]["patient_name"],
        "flag_count": len(twin.get("clinical_flags", [])),
    }


@app.post("/monitor", tags=["n8n"])
async def n8n_monitor(payload: dict):
    """Clinical flags for one patient (used by the Clinical Monitoring workflow)."""
    fhir_id = payload.get("patient_id")
    if not fhir_id:
        raise HTTPException(status_code=400, detail="patient_id is required")
    twin = await get_patient_twin(fhir_id, refresh=True)
    flags = twin.get("clinical_flags", [])
    return {"patient_id": fhir_id, "alert_count": len(flags), "flags": flags}


@app.post("/evaluate", tags=["n8n"])
async def n8n_evaluate(payload: dict | None = None):
    """Run the 42-case golden benchmark (used by the Benchmark and Reporting workflows)."""
    from src.evaluation.benchmark_runner import BenchmarkRunner
    runner = BenchmarkRunner(str(PROJECT_ROOT / "data" / "test_patient_export.json"))
    report = runner.run_all()
    report = report.get("benchmark_report", report)
    return {
        "passed": report.get("passed", 0),
        "failed": report.get("failed", 0),
        "total_tests": report.get("total_cases", report.get("total_tests", 0)),
        "pass_rate": report.get("pass_rate", 0),
        "timestamp": report.get("timestamp"),
    }


@app.post("/scenario/run", tags=["n8n"])
async def n8n_scenario_run(payload: dict):
    """Run one what-if scenario against a twin (used by the Scenario Simulation workflow)."""
    from src.scenarios.scenario_runner import run_scenario_suite
    scenario_id = payload.get("scenario_id")
    twin = payload.get("twin_state") or {}
    result = run_scenario_suite(twin, [scenario_id] if scenario_id else None)
    if isinstance(result, dict):
        result["scenario_id"] = scenario_id
    return result


@app.post("/pipeline/run", tags=["n8n"])
async def n8n_pipeline_run(payload: dict):
    """Run the 8-agent pipeline on a twin state (used by the Agent Pipeline workflow)."""
    from src.agents.orchestrator import AgentOrchestrator
    return AgentOrchestrator().run_full_pipeline(payload)


@app.post("/ingest", tags=["n8n"])
async def n8n_ingest(payload: dict | None = None):
    """Load the Synthea FHIR bundles into Supabase (used by the Data Ingestion workflow)."""
    import json as _json
    from src.ingest import BUNDLE_DIR, process_bundle, ingest_via_rest
    files = sorted(BUNDLE_DIR.glob("cohort_t2dm_ckd_[0-9]*.json"))
    if not files:
        raise HTTPException(status_code=404, detail=f"No bundle files found in {BUNDLE_DIR}")
    loaded = 0
    for f in files:
        with open(f, encoding="utf-8") as fh:
            parsed = process_bundle(_json.load(fh))
        ingest_via_rest(parsed)
        loaded += 1
    return {"status": "completed", "files_processed": loaded, "records": loaded}
