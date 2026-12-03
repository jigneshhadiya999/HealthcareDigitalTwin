"""
Digital Twin State Builder for T2DM + CKD patients.
Queries patient data from Supabase and assembles a structured,
deterministic Digital Twin State object with longitudinal summaries,
CKD staging, active problem/medication lists, and clinical flags.
"""

import json
import os
import sys
from datetime import datetime
from typing import Any, Optional
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config.settings import LOINC_CODES, SUPABASE_URL, SUPABASE_KEY
from src.clinical_rules import (
    classify_ckd_stage,
    classify_hba1c,
    compute_trend,
    generate_all_clinical_flags,
)

# Reverse LOINC lookup: code -> lab name
LOINC_TO_NAME = {v: k for k, v in LOINC_CODES.items()}

# Key labs we track for the twin state
KEY_LABS = ["egfr", "hba1c", "uacr", "serum_creatinine", "systolic_bp", "diastolic_bp", "glucose", "bmi", "potassium", "hemoglobin"]


def _try_float(val: Any) -> Optional[float]:
    """Safely convert a value to float."""
    if val is None:
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None


class SupabaseClient:
    """Minimal Supabase REST client. Works when SUPABASE_URL and SUPABASE_KEY are set."""

    def __init__(self, url: str = None, key: str = None):
        self.url = (url or SUPABASE_URL or "").rstrip("/")
        self.key = key or SUPABASE_KEY or ""
        self._available = bool(self.url and self.key)

    @property
    def available(self) -> bool:
        return self._available

    def query(self, table: str, params: dict) -> list[dict]:
        """Execute a REST query against Supabase."""
        if not self._available:
            raise RuntimeError("Supabase credentials not configured. Set SUPABASE_URL and SUPABASE_KEY.")
        import urllib.request
        import urllib.parse

        query_string = "&".join(f"{k}={urllib.parse.quote(str(v))}" for k, v in params.items())
        url = f"{self.url}/rest/v1/{table}?{query_string}"
        req = urllib.request.Request(url, headers={
            "apikey": self.key,
            "Authorization": f"Bearer {self.key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation",
        })
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode())


class TwinBuilder:
    """Builds a Digital Twin State for a given patient."""

    def __init__(self, client: SupabaseClient = None):
        self.client = client or SupabaseClient()

    def build_from_local_data(
        self,
        patient: dict,
        observations: list[dict],
        conditions: list[dict],
        medications: list[dict],
    ) -> dict:
        """
        Build twin state from pre-loaded data (for testing or browser-SQL mode).
        This is the core logic, independent of data source.
        """
        twin = {
            "meta": {
                "patient_fhir_id": patient.get("fhir_id"),
                "patient_name": patient.get("full_name") or f"{patient.get('given_name', '')} {patient.get('family_name', '')}".strip(),
                "birth_date": patient.get("birth_date"),
                "gender": patient.get("gender"),
                "generated_at": datetime.now(tz=__import__('datetime').timezone.utc).isoformat(),
                "version": "1.0.0",
            },
            "labs": {},
            "active_conditions": [],
            "active_medications": [],
            "ckd_staging": {},
            "glycemic_control": {},
            "clinical_flags": [],
            "provenance": [],
        }

        # --- Longitudinal lab summaries ---
        obs_by_lab = defaultdict(list)
        for obs in observations:
            loinc = obs.get("code") or obs.get("loinc_code", "")
            lab_name = LOINC_TO_NAME.get(loinc)
            if lab_name and lab_name in KEY_LABS:
                val = _try_float(obs.get("value_num") if obs.get("value_num") is not None else obs.get("value"))
                if val is not None:
                    obs_by_lab[lab_name].append({
                        "value": val,
                        "unit": obs.get("unit", ""),
                        "date": obs.get("effective_date", ""),
                        "source_resource_id": obs.get("fhir_id", ""),
                    })

        for lab_name in KEY_LABS:
            entries = obs_by_lab.get(lab_name, [])
            # Sort by date
            entries.sort(key=lambda x: x.get("date", ""))
            if entries:
                latest = entries[-1]
                previous = entries[-2] if len(entries) >= 2 else None
                trend = compute_trend(entries)
                twin["labs"][lab_name] = {
                    "latest_value": latest["value"],
                    "latest_date": latest["date"],
                    "latest_unit": latest["unit"],
                    "previous_value": previous["value"] if previous else None,
                    "previous_date": previous["date"] if previous else None,
                    "trend": trend,
                    "total_readings": len(entries),
                    "source_resource_id": latest["source_resource_id"],
                }
                twin["provenance"].append({
                    "metric": lab_name,
                    "source_resource_id": latest["source_resource_id"],
                    "effective_date": latest["date"],
                })
            else:
                twin["labs"][lab_name] = {
                    "latest_value": None,
                    "latest_date": None,
                    "latest_unit": None,
                    "previous_value": None,
                    "previous_date": None,
                    "trend": "insufficient_data",
                    "total_readings": 0,
                    "source_resource_id": None,
                }

        # --- Active conditions ---
        for cond in conditions:
            status = (cond.get("clinical_status") or "").lower()
            if status in ("active", "recurrence", "relapse", ""):
                twin["active_conditions"].append({
                    "code": cond.get("code") or cond.get("snomed_code", ""),
                    "display": cond.get("display", ""),
                    "clinical_status": cond.get("clinical_status", ""),
                    "onset_date": cond.get("onset_date", ""),
                    "source_resource_id": cond.get("fhir_id", ""),
                })

        # --- Active medications ---
        for med in medications:
            status = (med.get("status") or "").lower()
            if status in ("active", "intended", ""):
                twin["active_medications"].append({
                    "code": med.get("rxnorm_code", med.get("code", "")),
                    "display": med.get("display", ""),
                    "status": med.get("status", ""),
                    "authored_on": med.get("authored_date") or med.get("authored_on", ""),
                    "source_resource_id": med.get("fhir_id", ""),
                })

        # --- CKD staging ---
        egfr_val = twin["labs"].get("egfr", {}).get("latest_value")
        twin["ckd_staging"] = classify_ckd_stage(egfr_val)

        # --- Glycemic control ---
        hba1c_val = twin["labs"].get("hba1c", {}).get("latest_value")
        twin["glycemic_control"] = classify_hba1c(hba1c_val)

        # --- Clinical flags ---
        twin["clinical_flags"] = generate_all_clinical_flags(twin)

        return twin

    def build_from_supabase(self, patient_fhir_id: str) -> dict:
        """Build twin state by querying Supabase REST API."""
        if not self.client.available:
            raise RuntimeError("Supabase client not configured.")

        # Fetch patient
        patients = self.client.query("patients", {
            "fhir_id": f"eq.{patient_fhir_id}",
            "select": "*",
        })
        if not patients:
            raise ValueError(f"Patient {patient_fhir_id} not found")
        patient = patients[0]

        # Fetch observations
        observations = self.client.query("observations", {
            "patient_fhir_id": f"eq.{patient_fhir_id}",
            "select": "*",
            "order": "effective_date.asc",
        })

        # Fetch conditions
        conditions = self.client.query("conditions", {
            "patient_fhir_id": f"eq.{patient_fhir_id}",
            "select": "*",
        })

        # Fetch medications
        medications = self.client.query("medications", {
            "patient_fhir_id": f"eq.{patient_fhir_id}",
            "select": "*",
        })

        return self.build_from_local_data(patient, observations, conditions, medications)


def build_twin_from_sql_export(export_path: str) -> dict:
    """
    Build twin from a JSON export file (for use when Supabase API is unavailable).
    Expected format: {"patient": {...}, "observations": [...], "conditions": [...], "medications": [...]}
    """
    with open(export_path, "r") as f:
        data = json.load(f)
    builder = TwinBuilder(client=None)
    return builder.build_from_local_data(
        data["patient"],
        data["observations"],
        data["conditions"],
        data["medications"],
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Build Digital Twin State for a patient")
    parser.add_argument("--patient-id", required=False, help="Patient FHIR ID")
    parser.add_argument("--from-file", required=False, help="Path to JSON export file")
    parser.add_argument("--output", required=False, help="Output JSON file path")
    args = parser.parse_args()

    if args.from_file:
        twin_state = build_twin_from_sql_export(args.from_file)
    elif args.patient_id:
        builder = TwinBuilder()
        twin_state = builder.build_from_supabase(args.patient_id)
    else:
        parser.error("Provide --patient-id or --from-file")

    output = json.dumps(twin_state, indent=2, default=str)
    if args.output:
        with open(args.output, "w") as f:
            f.write(output)
        print(f"Twin state written to {args.output}")
    else:
        print(output)
