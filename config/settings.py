"""
Configuration settings for the Healthcare Digital Twin system.
Loads from environment variables via .env file.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# Supabase configuration
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")  # service_role key

# FHIR Server (public HAPI FHIR R4)
FHIR_BASE_URL = os.getenv("FHIR_BASE_URL", "https://hapi.fhir.org/baseR4")

# Data paths
DATA_DIR = PROJECT_ROOT / "data"
SAMPLE_BUNDLES_DIR = DATA_DIR / "sample_bundles"
LOGS_DIR = PROJECT_ROOT / "logs"

# Ensure directories exist
LOGS_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Clinical thresholds for T2DM + CKD
CKD_STAGES = {
    "G1": {"min_egfr": 90, "max_egfr": 999, "label": "Normal or high"},
    "G2": {"min_egfr": 60, "max_egfr": 89, "label": "Mildly decreased"},
    "G3a": {"min_egfr": 45, "max_egfr": 59, "label": "Mildly to moderately decreased"},
    "G3b": {"min_egfr": 30, "max_egfr": 44, "label": "Moderately to severely decreased"},
    "G4": {"min_egfr": 15, "max_egfr": 29, "label": "Severely decreased"},
    "G5": {"min_egfr": 0, "max_egfr": 14, "label": "Kidney failure"},
}

HBA1C_THRESHOLDS = {
    "normal": {"max": 5.6},
    "prediabetes": {"min": 5.7, "max": 6.4},
    "diabetes": {"min": 6.5},
    "poorly_controlled": {"min": 9.0},
}

# LOINC codes for key observations
LOINC_CODES = {
    "egfr": "33914-3",
    "hba1c": "4548-4",
    "uacr": "9318-7",
    "serum_creatinine": "2160-0",
    "systolic_bp": "8480-6",
    "diastolic_bp": "8462-4",
    "glucose": "2345-7",
    "bmi": "39156-5",
    "potassium": "2823-3",
    "hemoglobin": "718-7",
}

# Medication safety rules for renal dosing
RENAL_DOSE_REVIEW_RULES = {
    "metformin": {
        "drug_class": "biguanide",
        "egfr_caution_below": 45,
        "egfr_contraindicated_below": 30,
        "note": "Reduce dose if eGFR 30-45; contraindicated if eGFR < 30",
    },
    "sglt2i": {
        "drug_class": "SGLT2 inhibitor",
        "egfr_initiation_min": 20,
        "egfr_discontinue_below": 20,
        "note": "Do not initiate if eGFR < 20; may continue for cardiorenal benefit",
    },
    "nsaid": {
        "drug_class": "NSAID",
        "egfr_avoid_below": 30,
        "note": "Avoid if eGFR < 30; use with caution if eGFR < 60",
    },
}
