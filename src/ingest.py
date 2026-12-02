"""
Phase 7: Multi-Resource FHIR Bundle Ingestion Script
Parses FHIR R4 transaction bundles and upserts Observations, Conditions,
and MedicationRequests into Supabase tables via REST API.

Usage:
  python src/ingest.py                        # ingest all bundles
  python src/ingest.py --file data/sample_bundles/cohort_t2dm_ckd_1.json
  python src/ingest.py --generate-sql         # output SQL instead of REST calls
"""

import json
import os
import sys
import uuid
import argparse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

try:
    from dotenv import load_dotenv
    load_dotenv(PROJECT_ROOT / ".env")
except ImportError:
    pass

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")  # service_role key

BUNDLE_DIR = PROJECT_ROOT / "data" / "sample_bundles"


def parse_observation(resource: dict) -> dict | None:
    """Extract structured fields from a FHIR Observation resource."""
    code_coding = resource.get("code", {}).get("coding", [{}])
    coding = code_coding[0] if code_coding else {}

    # Extract value
    value_num = None
    value_text = None
    unit = None

    vq = resource.get("valueQuantity")
    if vq:
        value_num = vq.get("value")
        unit = vq.get("unit", vq.get("code", ""))

    vc = resource.get("valueCodeableConcept")
    if vc:
        value_text = vc.get("text", "")
        if not value_text and vc.get("coding"):
            value_text = vc["coding"][0].get("display", "")

    vs = resource.get("valueString")
    if vs:
        value_text = vs

    # Extract patient reference
    subject_ref = resource.get("subject", {}).get("reference", "")
    patient_fhir_id = subject_ref.replace("Patient/", "") if subject_ref else None

    if not patient_fhir_id:
        return None

    # Category
    categories = resource.get("category", [])
    category = "laboratory"
    if categories:
        cat_coding = categories[0].get("coding", [{}])
        if cat_coding:
            category = cat_coding[0].get("code", "laboratory")

    return {
        "fhir_id": resource.get("id", str(uuid.uuid4())),
        "patient_fhir_id": patient_fhir_id,
        "code": coding.get("code", ""),
        "display": coding.get("display", resource.get("code", {}).get("text", "")),
        "value_num": value_num,
        "value_text": value_text,
        "unit": unit,
        "effective_date": resource.get("effectiveDateTime"),
        "status": resource.get("status", "final"),
        "category": category,
        "raw_json": resource,
    }


def parse_condition(resource: dict) -> dict | None:
    """Extract structured fields from a FHIR Condition resource."""
    code_coding = resource.get("code", {}).get("coding", [{}])
    coding = code_coding[0] if code_coding else {}

    subject_ref = resource.get("subject", {}).get("reference", "")
    patient_fhir_id = subject_ref.replace("Patient/", "") if subject_ref else None

    if not patient_fhir_id:
        return None

    cs = resource.get("clinicalStatus", {}).get("coding", [{}])
    clinical_status = cs[0].get("code", "active") if cs else "active"

    vs = resource.get("verificationStatus", {}).get("coding", [{}])
    verification_status = vs[0].get("code", "confirmed") if vs else "confirmed"

    onset = resource.get("onsetDateTime", resource.get("onsetString", ""))

    return {
        "fhir_id": resource.get("id", str(uuid.uuid4())),
        "patient_fhir_id": patient_fhir_id,
        "code": coding.get("code", ""),
        "display": coding.get("display", resource.get("code", {}).get("text", "")),
        "clinical_status": clinical_status,
        "verification_status": verification_status,
        "onset_date": onset if onset else None,
        "raw_json": resource,
    }


def parse_medication(resource: dict) -> dict | None:
    """Extract structured fields from a FHIR MedicationRequest resource."""
    med_cc = resource.get("medicationCodeableConcept", {})
    code_coding = med_cc.get("coding", [{}])
    coding = code_coding[0] if code_coding else {}

    subject_ref = resource.get("subject", {}).get("reference", "")
    patient_fhir_id = subject_ref.replace("Patient/", "") if subject_ref else None

    if not patient_fhir_id:
        return None

    return {
        "fhir_id": resource.get("id", str(uuid.uuid4())),
        "patient_fhir_id": patient_fhir_id,
        "code": coding.get("code", ""),
        "display": coding.get("display", med_cc.get("text", "")),
        "status": resource.get("status", "active"),
        "intent": resource.get("intent", "order"),
        "authored_date": resource.get("authoredOn"),
        "raw_json": resource,
    }


def escape_sql(val: Any) -> str:
    """Escape a value for SQL insertion."""
    if val is None:
        return "NULL"
    if isinstance(val, (int, float)):
        return str(val)
    if isinstance(val, dict):
        return "'" + json.dumps(val).replace("'", "''") + "'::jsonb"
    s = str(val).replace("'", "''")
    return f"'{s}'"


def generate_observation_sql(obs: dict) -> str:
    return (
        f"INSERT INTO observations (fhir_id, patient_fhir_id, code, display, "
        f"value_num, value_text, unit, effective_date, status, category, raw_json) "
        f"VALUES ({escape_sql(obs['fhir_id'])}, {escape_sql(obs['patient_fhir_id'])}, "
        f"{escape_sql(obs['code'])}, {escape_sql(obs['display'])}, "
        f"{escape_sql(obs['value_num'])}, {escape_sql(obs['value_text'])}, "
        f"{escape_sql(obs['unit'])}, {escape_sql(obs['effective_date'])}, "
        f"{escape_sql(obs['status'])}, {escape_sql(obs['category'])}, "
        f"{escape_sql(obs['raw_json'])}) "
        f"ON CONFLICT (fhir_id) DO UPDATE SET "
        f"value_num = EXCLUDED.value_num, value_text = EXCLUDED.value_text, "
        f"unit = EXCLUDED.unit, effective_date = EXCLUDED.effective_date, "
        f"status = EXCLUDED.status, raw_json = EXCLUDED.raw_json, "
        f"ingested_at = now();"
    )


def generate_condition_sql(cond: dict) -> str:
    return (
        f"INSERT INTO conditions (fhir_id, patient_fhir_id, code, display, "
        f"clinical_status, verification_status, onset_date, raw_json) "
        f"VALUES ({escape_sql(cond['fhir_id'])}, {escape_sql(cond['patient_fhir_id'])}, "
        f"{escape_sql(cond['code'])}, {escape_sql(cond['display'])}, "
        f"{escape_sql(cond['clinical_status'])}, {escape_sql(cond['verification_status'])}, "
        f"{escape_sql(cond['onset_date'])}, {escape_sql(cond['raw_json'])}) "
        f"ON CONFLICT (fhir_id) DO UPDATE SET "
        f"clinical_status = EXCLUDED.clinical_status, "
        f"verification_status = EXCLUDED.verification_status, "
        f"raw_json = EXCLUDED.raw_json, ingested_at = now();"
    )


def generate_medication_sql(med: dict) -> str:
    return (
        f"INSERT INTO medications (fhir_id, patient_fhir_id, code, display, "
        f"status, intent, authored_date, raw_json) "
        f"VALUES ({escape_sql(med['fhir_id'])}, {escape_sql(med['patient_fhir_id'])}, "
        f"{escape_sql(med['code'])}, {escape_sql(med['display'])}, "
        f"{escape_sql(med['status'])}, {escape_sql(med['intent'])}, "
        f"{escape_sql(med['authored_date'])}, {escape_sql(med['raw_json'])}) "
        f"ON CONFLICT (fhir_id) DO UPDATE SET "
        f"status = EXCLUDED.status, raw_json = EXCLUDED.raw_json, "
        f"ingested_at = now();"
    )


def process_bundle(bundle: dict) -> dict:
    """Process a FHIR Bundle and return categorized parsed resources."""
    results = {
        "observations": [],
        "conditions": [],
        "medications": [],
        "skipped": 0,
    }

    entries = bundle.get("entry", [])
    for entry in entries:
        resource = entry.get("resource", {})
        rtype = resource.get("resourceType", "")

        if rtype == "Observation":
            parsed = parse_observation(resource)
            if parsed:
                results["observations"].append(parsed)
            else:
                results["skipped"] += 1
        elif rtype == "Condition":
            parsed = parse_condition(resource)
            if parsed:
                results["conditions"].append(parsed)
            else:
                results["skipped"] += 1
        elif rtype in ("MedicationRequest", "MedicationStatement"):
            parsed = parse_medication(resource)
            if parsed:
                results["medications"].append(parsed)
            else:
                results["skipped"] += 1
        # Skip Patient resources (already ingested) and others

    return results


def ingest_via_rest(parsed_data: dict) -> dict:
    """Upsert parsed data to Supabase via REST API (requires supabase-py or requests)."""
    try:
        import requests
    except ImportError:
        print("ERROR: 'requests' package not installed. Use --generate-sql mode or install requests.")
        sys.exit(1)

    if not SUPABASE_URL or not SUPABASE_KEY:
        print("ERROR: SUPABASE_URL and SUPABASE_KEY must be set in .env file.")
        sys.exit(1)

    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
        "Prefer": "resolution=merge-duplicates",
    }
    base = SUPABASE_URL.rstrip("/")
    counts = {"observations": 0, "conditions": 0, "medications": 0}

    for table in ["observations", "conditions", "medications"]:
        rows = parsed_data[table]
        if not rows:
            continue
        # Strip raw_json for REST upsert (send as stringified JSON)
        for row in rows:
            row["raw_json"] = json.dumps(row["raw_json"])

        # Upsert in batches of 50
        for i in range(0, len(rows), 50):
            batch = rows[i : i + 50]
            resp = requests.post(
                f"{base}/rest/v1/{table}",
                headers=headers,
                json=batch,
            )
            if resp.status_code in (200, 201):
                counts[table] += len(batch)
            else:
                print(f"  ERROR upserting {table}: {resp.status_code} {resp.text[:200]}")

    return counts


def main():
    parser = argparse.ArgumentParser(description="FHIR Bundle Ingestion for Healthcare Digital Twin")
    parser.add_argument("--file", type=str, help="Specific bundle JSON file to ingest")
    parser.add_argument("--generate-sql", action="store_true", help="Generate SQL instead of REST calls")
    parser.add_argument("--sql-output", type=str, default=None, help="File to write SQL output")
    args = parser.parse_args()

    # Collect bundle files
    if args.file:
        files = [Path(args.file)]
    else:
        files = sorted(BUNDLE_DIR.glob("cohort_t2dm_ckd_[0-9]*.json"))
        if not files:
            print(f"No bundle files found in {BUNDLE_DIR}")
            sys.exit(1)

    print(f"Processing {len(files)} bundle file(s)...")

    # Track run
    run_id = str(uuid.uuid4())
    started = datetime.now(timezone.utc).isoformat()
    total_obs = 0
    total_cond = 0
    total_med = 0
    total_skipped = 0

    all_sql = []
    if args.generate_sql:
        all_sql.append(f"-- Ingestion run {run_id}")
        all_sql.append(f"-- Generated at {started}")
        all_sql.append(f"INSERT INTO ingestion_runs (run_id, started_at, status, files_total) "
                       f"VALUES ('{run_id}', '{started}', 'running', {len(files)});")
        all_sql.append("")

    for fpath in files:
        print(f"  Loading {fpath.name}...")
        with open(fpath) as f:
            bundle = json.load(f)

        # Handle combined bundle (array of bundles)
        if isinstance(bundle, list):
            bundles = bundle
        elif bundle.get("resourceType") == "Bundle":
            bundles = [bundle]
        else:
            print(f"  WARNING: Unrecognized format in {fpath.name}, skipping")
            continue

        for b_idx, b in enumerate(bundles):
            parsed = process_bundle(b)
            total_obs += len(parsed["observations"])
            total_cond += len(parsed["conditions"])
            total_med += len(parsed["medications"])
            total_skipped += parsed["skipped"]

            if args.generate_sql:
                all_sql.append(f"-- Bundle {b_idx + 1} from {fpath.name}")
                all_sql.append(f"-- Observations: {len(parsed['observations'])}")
                for obs in parsed["observations"]:
                    all_sql.append(generate_observation_sql(obs))
                all_sql.append(f"-- Conditions: {len(parsed['conditions'])}")
                for cond in parsed["conditions"]:
                    all_sql.append(generate_condition_sql(cond))
                all_sql.append(f"-- Medications: {len(parsed['medications'])}")
                for med in parsed["medications"]:
                    all_sql.append(generate_medication_sql(med))
                all_sql.append("")
            else:
                counts = ingest_via_rest(parsed)
                print(f"    Upserted: {counts['observations']} obs, "
                      f"{counts['conditions']} cond, {counts['medications']} med")

    if args.generate_sql:
        all_sql.append(f"UPDATE ingestion_runs SET finished_at = now(), status = 'completed', "
                       f"files_total = {len(files)}, "
                       f"observations_upserted = {total_obs}, "
                       f"conditions_upserted = {total_cond}, "
                       f"medications_upserted = {total_med} "
                       f"WHERE run_id = '{run_id}';")

        sql_text = "\n".join(all_sql)
        if args.sql_output:
            out_path = Path(args.sql_output)
            out_path.write_text(sql_text)
            print(f"\nSQL written to {out_path} ({len(all_sql)} statements)")
        else:
            print(sql_text)

    print(f"\nSummary:")
    print(f"  Files processed: {len(files)}")
    print(f"  Observations: {total_obs}")
    print(f"  Conditions:   {total_cond}")
    print(f"  Medications:  {total_med}")
    print(f"  Skipped:      {total_skipped}")


if __name__ == "__main__":
    main()
