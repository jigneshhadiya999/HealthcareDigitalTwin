#!/usr/bin/env python3
"""
Phase 9: Master Pipeline Runner — Automated Sync, Scheduling & Ingestion Observability.
Orchestrates the full ingestion → twin-build pipeline with logging and audit trails.

Usage:
  python scripts/run_pipeline.py --mode full          # Full pipeline: ingest + build twins
  python scripts/run_pipeline.py --mode ingest-only   # Just run ingestion
  python scripts/run_pipeline.py --mode twins-only    # Just rebuild twin states
  python scripts/run_pipeline.py --mode single --patient-id <FHIR_ID>  # Single patient twin
"""

import argparse
import json
import logging
import os
import sys
import time
import glob
from datetime import datetime, timezone
from pathlib import Path

# Project root
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import SUPABASE_URL, SUPABASE_KEY
from src.twin_builder import TwinBuilder, SupabaseClient, build_twin_from_sql_export
from src.clinical_rules import generate_all_clinical_flags

# --- Logging setup ---
LOG_DIR = PROJECT_ROOT / "logs"
LOG_DIR.mkdir(exist_ok=True)

def setup_logging(run_id: str) -> logging.Logger:
    """Configure logging for a pipeline run."""
    logger = logging.getLogger("pipeline")
    logger.setLevel(logging.DEBUG)
    # File handler
    log_file = LOG_DIR / f"pipeline_{run_id}.log"
    fh = logging.FileHandler(log_file)
    fh.setLevel(logging.DEBUG)
    fh.setFormatter(logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    ))
    logger.addHandler(fh)
    # Console handler
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    ch.setFormatter(logging.Formatter("%(asctime)s | %(levelname)-8s | %(message)s", datefmt="%H:%M:%S"))
    logger.addHandler(ch)
    return logger


# --- Pipeline Run Record ---
class PipelineRun:
    """Tracks a pipeline execution for observability."""

    def __init__(self, run_id: str, mode: str):
        self.run_id = run_id
        self.mode = mode
        self.started_at = datetime.now(timezone.utc).isoformat()
        self.completed_at = None
        self.status = "running"
        self.steps = []
        self.errors = []
        self.twins_built = 0
        self.flags_generated = 0

    def add_step(self, name: str, status: str, detail: str = "", duration_ms: int = 0):
        self.steps.append({
            "step": name,
            "status": status,
            "detail": detail,
            "duration_ms": duration_ms,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    def add_error(self, step: str, error: str):
        self.errors.append({"step": step, "error": error, "timestamp": datetime.now(timezone.utc).isoformat()})

    def complete(self, status: str = "success"):
        self.status = status
        self.completed_at = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict:
        return {
            "run_id": self.run_id,
            "mode": self.mode,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "status": self.status,
            "twins_built": self.twins_built,
            "flags_generated": self.flags_generated,
            "steps": self.steps,
            "errors": self.errors,
        }

    def save(self):
        """Persist run record to logs directory."""
        out_path = LOG_DIR / f"run_{self.run_id}.json"
        with open(out_path, "w") as f:
            json.dump(self.to_dict(), f, indent=2)
        return out_path


# --- Pipeline Steps ---

def step_ingest_bundles(logger: logging.Logger, run: PipelineRun) -> bool:
    """Step 1: Ingest FHIR bundles from data/sample_bundles/."""
    t0 = time.time()
    bundle_dir = PROJECT_ROOT / "data" / "sample_bundles"
    bundles = sorted(glob.glob(str(bundle_dir / "*.json")))

    if not bundles:
        logger.warning("No FHIR bundles found in %s", bundle_dir)
        run.add_step("ingest_bundles", "skipped", "No bundles found")
        return True

    logger.info("Found %d FHIR bundle(s) to ingest", len(bundles))

    # Check if ingest.py can connect to Supabase
    if not (SUPABASE_URL and SUPABASE_KEY):
        logger.warning("Supabase credentials not set — skipping live ingestion. "
                        "Use browser SQL or set SUPABASE_URL/SUPABASE_KEY.")
        run.add_step("ingest_bundles", "skipped", "No Supabase credentials", int((time.time() - t0) * 1000))
        return True

    # Run ingest.py for each bundle
    import subprocess
    ingest_script = PROJECT_ROOT / "src" / "ingest.py"
    success_count = 0
    for bundle_path in bundles:
        logger.info("  Ingesting %s", Path(bundle_path).name)
        try:
            result = subprocess.run(
                [sys.executable, "-I", str(ingest_script), "--file", bundle_path, "--mode", "rest"],
                capture_output=True, text=True, timeout=120,
                cwd=str(PROJECT_ROOT),
            )
            if result.returncode == 0:
                success_count += 1
                logger.debug("  OK: %s", result.stdout.strip()[:200])
            else:
                logger.error("  FAIL: %s", result.stderr.strip()[:300])
                run.add_error("ingest_bundles", f"{Path(bundle_path).name}: {result.stderr.strip()[:200]}")
        except subprocess.TimeoutExpired:
            logger.error("  TIMEOUT: %s", Path(bundle_path).name)
            run.add_error("ingest_bundles", f"{Path(bundle_path).name}: timeout")

    duration = int((time.time() - t0) * 1000)
    run.add_step("ingest_bundles", "completed", f"{success_count}/{len(bundles)} bundles ingested", duration)
    logger.info("Ingestion complete: %d/%d bundles", success_count, len(bundles))
    return success_count > 0


def step_build_twins_from_files(logger: logging.Logger, run: PipelineRun) -> list[dict]:
    """Step 2 (file mode): Build twin states from local JSON exports."""
    t0 = time.time()
    export_dir = PROJECT_ROOT / "data"
    exports = sorted(glob.glob(str(export_dir / "*_export.json")) + glob.glob(str(export_dir / "test_*_export.json")))

    twins = []
    for export_path in exports:
        try:
            logger.info("  Building twin from %s", Path(export_path).name)
            twin = build_twin_from_sql_export(export_path)
            twins.append(twin)
            flag_count = len(twin.get("clinical_flags", []))
            run.flags_generated += flag_count
            logger.info("    Patient: %s | CKD: %s | Flags: %d",
                         twin["meta"]["patient_name"],
                         twin["ckd_staging"].get("stage", "?"),
                         flag_count)
        except Exception as e:
            logger.error("  Error building twin from %s: %s", Path(export_path).name, e)
            run.add_error("build_twins", f"{Path(export_path).name}: {e}")

    run.twins_built = len(twins)
    duration = int((time.time() - t0) * 1000)
    run.add_step("build_twins", "completed", f"{len(twins)} twins built from files", duration)
    return twins


def step_build_twins_from_supabase(logger: logging.Logger, run: PipelineRun) -> list[dict]:
    """Step 2 (API mode): Build twin states for all patients from Supabase."""
    t0 = time.time()
    if not (SUPABASE_URL and SUPABASE_KEY):
        logger.warning("Supabase not configured — falling back to file-based twin building")
        return step_build_twins_from_files(logger, run)

    client = SupabaseClient()
    builder = TwinBuilder(client)

    # Get all patients
    try:
        patients = client.query("patients", {"select": "fhir_id,given_name,family_name", "order": "created_at.asc"})
    except Exception as e:
        logger.error("Failed to fetch patients: %s", e)
        run.add_error("build_twins", f"Patient fetch failed: {e}")
        logger.info("Falling back to file-based twin building")
        return step_build_twins_from_files(logger, run)

    twins = []
    for patient in patients:
        pid = patient["fhir_id"]
        name = f"{patient.get('given_name', '')} {patient.get('family_name', '')}".strip()
        try:
            logger.info("  Building twin for %s (%s)", name, pid[:8])
            twin = builder.build_from_supabase(pid)
            twins.append(twin)
            flag_count = len(twin.get("clinical_flags", []))
            run.flags_generated += flag_count
            logger.info("    CKD: %s | Flags: %d", twin["ckd_staging"].get("stage", "?"), flag_count)
        except Exception as e:
            logger.error("  Error for %s: %s", name, e)
            run.add_error("build_twins", f"{name}: {e}")

    run.twins_built = len(twins)
    duration = int((time.time() - t0) * 1000)
    run.add_step("build_twins", "completed", f"{len(twins)} twins built from Supabase", duration)
    return twins


def step_save_twin_snapshots(twins: list[dict], logger: logging.Logger, run: PipelineRun):
    """Step 3: Persist twin snapshots to output directory."""
    t0 = time.time()
    output_dir = PROJECT_ROOT / "data" / "twin_snapshots"
    output_dir.mkdir(exist_ok=True)

    for twin in twins:
        pid = twin["meta"]["patient_fhir_id"]
        out_file = output_dir / f"twin_{pid[:8]}.json"
        with open(out_file, "w") as f:
            json.dump(twin, f, indent=2, default=str)
        logger.debug("  Saved %s", out_file.name)

    duration = int((time.time() - t0) * 1000)
    run.add_step("save_snapshots", "completed", f"{len(twins)} snapshots saved", duration)
    logger.info("Saved %d twin snapshots to %s", len(twins), output_dir)


def step_generate_summary(twins: list[dict], logger: logging.Logger, run: PipelineRun):
    """Step 4: Generate cohort summary report."""
    t0 = time.time()

    critical_flags = []
    for twin in twins:
        for flag in twin.get("clinical_flags", []):
            if flag.get("severity") in ("critical", "high"):
                critical_flags.append({
"patient": twin["meta"]["patient_name"],
                    "patient_id": twin["meta"]["patient_fhir_id"][:8],
                    **flag
                })

    summary = {
        "run_id": run.run_id,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "cohort_size": len(twins),
        "ckd_distribution": {},
        "glycemic_summary": {},
        "critical_and_high_flags": critical_flags,
        "total_flags": run.flags_generated,
    }

    # CKD distribution
    for twin in twins:
        stage = twin["ckd_staging"].get("stage", "Unknown")
        summary["ckd_distribution"][stage] = summary["ckd_distribution"].get(stage, 0) + 1

    # Glycemic summary
    for twin in twins:
        gc = twin["glycemic_control"].get("classification", "Unknown")
        summary["glycemic_summary"][gc] = summary["glycemic_summary"].get(gc, 0) + 1

    # Save
    summary_path = PROJECT_ROOT / "data" / "twin_snapshots" / "cohort_summary.json"
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)

    duration = int((time.time() - t0) * 1000)
    run.add_step("cohort_summary", "completed",
                  f"{len(critical_flags)} critical/high flags across {len(twins)} patients", duration)
    logger.info("Cohort summary: %d patients, %d critical/high flags", len(twins), len(critical_flags))

    if critical_flags:
        logger.warning("=== CRITICAL/HIGH ALERTS ===")
        for f in critical_flags:
            logger.warning("  [%s] %s — %s", f.get("severity", "").upper(), f["patient"], f.get("message", ""))


# --- Main ---

def main():
    parser = argparse.ArgumentParser(description="Healthcare Digital Twin Pipeline Runner")
    parser.add_argument("--mode", choices=["full", "ingest-only", "twins-only", "single"],
                        default="full", help="Pipeline mode")
    parser.add_argument("--patient-id", help="Patient FHIR ID (for single mode)")
    args = parser.parse_args()

    run_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    logger = setup_logging(run_id)
    run = PipelineRun(run_id, args.mode)

    logger.info("=" * 60)
    logger.info("Healthcare Digital Twin Pipeline — Run %s", run_id)
    logger.info("Mode: %s", args.mode)
    logger.info("=" * 60)

    try:
        twins = []

        # Ingestion step
        if args.mode in ("full", "ingest-only"):
            step_ingest_bundles(logger, run)
            if args.mode == "ingest-only":
                run.complete("success")
                run_path = run.save()
                logger.info("Pipeline complete. Run log: %s", run_path)
                return

        # Twin building step
        if args.mode in ("full", "twins-only"):
            twins = step_build_twins_from_supabase(logger, run)
        elif args.mode == "single":
            if not args.patient_id:
                logger.error("--patient-id required for single mode")
                run.complete("error")
                run.save()
                return
            # Try file-based first, then Supabase
            export_file = PROJECT_ROOT / "data" / "test_patient_export.json"
            if export_file.exists():
                twin = build_twin_from_sql_export(str(export_file))
                if twin["meta"]["patient_fhir_id"] == args.patient_id:
                    twins = [twin]
            if not twins:
                try:
                    builder = TwinBuilder()
                    twins = [builder.build_from_supabase(args.patient_id)]
                except Exception as e:
                    logger.error("Failed to build twin for %s: %s", args.patient_id, e)
                    run.add_error("build_single", str(e))
            run.twins_built = len(twins)

        # Save snapshots
        if twins:
            step_save_twin_snapshots(twins, logger, run)
            step_generate_summary(twins, logger, run)

        run.complete("success")

    except Exception as e:
        logger.exception("Pipeline failed: %s", e)
        run.add_error("pipeline", str(e))
        run.complete("error")

    run_path = run.save()
    logger.info("Pipeline complete (%s). Run log: %s", run.status, run_path)
    print(json.dumps(run.to_dict(), indent=2))


if __name__ == "__main__":
    main()
