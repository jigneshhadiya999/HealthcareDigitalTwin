"""
Generate realistic Synthea-style FHIR R4 bundles for T2DM + CKD cohort patients.
Creates bundles with Observation, Condition, and MedicationRequest resources
linked to the existing patients in Supabase.
"""

import json
import uuid
import random
from datetime import datetime, timedelta
from pathlib import Path

OUTPUT_DIR = Path(__file__).parent.parent / "data" / "sample_bundles"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Existing patient fhir_ids from Supabase
PATIENT_FHIR_IDS = [
    "8143897c-e650-4e55-b08d-8306e2f424bb",
    "b0f49c80-b59b-4df6-8292-40ce8b8f8612",
    "6e38fda8-af7a-4097-aaf1-7f064207ca4f",
    "8055d1ca-46b7-44a3-a033-b918e4c3ecfb",
    "cf8014cd-71cb-4a58-9ead-505dad58b5db",
]


def make_observation(patient_id, code, display, value, unit, effective_date, system="http://loinc.org"):
    return {
        "fullUrl": f"urn:uuid:{uuid.uuid4()}",
        "resource": {
            "resourceType": "Observation",
            "id": str(uuid.uuid4()),
            "status": "final",
            "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category", "code": "laboratory"}]}],
            "code": {"coding": [{"system": system, "code": code, "display": display}], "text": display},
            "subject": {"reference": f"Patient/{patient_id}"},
            "effectiveDateTime": effective_date,
            "valueQuantity": {"value": value, "unit": unit, "system": "http://unitsofmeasure.org", "code": unit},
        },
        "request": {"method": "POST", "url": "Observation"},
    }


def make_condition(patient_id, code, display, clinical_status, onset_date, system="http://snomed.info/sct"):
    return {
        "fullUrl": f"urn:uuid:{uuid.uuid4()}",
        "resource": {
            "resourceType": "Condition",
            "id": str(uuid.uuid4()),
            "clinicalStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": clinical_status}]},
            "verificationStatus": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed"}]},
            "code": {"coding": [{"system": system, "code": code, "display": display}], "text": display},
            "subject": {"reference": f"Patient/{patient_id}"},
            "onsetDateTime": onset_date,
        },
        "request": {"method": "POST", "url": "Condition"},
    }


def make_medication_request(patient_id, code, display, status, authored_date, system="http://www.nlm.nih.gov/research/umls/rxnorm"):
    return {
        "fullUrl": f"urn:uuid:{uuid.uuid4()}",
        "resource": {
            "resourceType": "MedicationRequest",
            "id": str(uuid.uuid4()),
            "status": status,
            "intent": "order",
            "medicationCodeableConcept": {"coding": [{"system": system, "code": code, "display": display}], "text": display},
            "subject": {"reference": f"Patient/{patient_id}"},
            "authoredOn": authored_date,
        },
        "request": {"method": "POST", "url": "MedicationRequest"},
    }


def generate_patient_bundle(patient_fhir_id, patient_index):
    """Generate a complete FHIR bundle for one T2DM + CKD patient."""
    entries = []
    base_date = datetime(2023, 1, 15)
    random.seed(hash(patient_fhir_id))

    # --- Longitudinal Lab Observations (3 time points over ~18 months) ---
    egfr_values = [random.uniform(25, 75), None, None]
    egfr_values[1] = egfr_values[0] + random.uniform(-8, 3)
    egfr_values[2] = egfr_values[1] + random.uniform(-10, 2)
    egfr_values = [max(10, v) for v in egfr_values]

    hba1c_values = [random.uniform(6.5, 11.0), None, None]
    hba1c_values[1] = hba1c_values[0] + random.uniform(-1.5, 1.0)
    hba1c_values[2] = hba1c_values[1] + random.uniform(-1.0, 0.8)
    hba1c_values = [round(max(5.0, v), 1) for v in hba1c_values]

    uacr_values = [random.uniform(30, 500), None, None]
    uacr_values[1] = uacr_values[0] + random.uniform(-50, 100)
    uacr_values[2] = uacr_values[1] + random.uniform(-30, 80)
    uacr_values = [round(max(5, v), 1) for v in uacr_values]

    creatinine_base = random.uniform(1.0, 3.5)
    systolic_bp = [random.randint(120, 180) for _ in range(3)]
    diastolic_bp = [random.randint(70, 100) for _ in range(3)]
    glucose_values = [random.uniform(100, 300) for _ in range(3)]

    for i, months_offset in enumerate([0, 6, 14]):
        date_str = (base_date + timedelta(days=months_offset * 30)).strftime("%Y-%m-%dT%H:%M:%SZ")

        entries.append(make_observation(patient_fhir_id, "33914-3", "Glomerular filtration rate/1.73 sq M.predicted", round(egfr_values[i], 1), "mL/min/{1.73_m2}", date_str))
        entries.append(make_observation(patient_fhir_id, "4548-4", "Hemoglobin A1c/Hemoglobin.total in Blood", hba1c_values[i], "%", date_str))
        entries.append(make_observation(patient_fhir_id, "9318-7", "Albumin/Creatinine [Mass Ratio] in Urine", uacr_values[i], "mg/g", date_str))
        entries.append(make_observation(patient_fhir_id, "2160-0", "Creatinine [Mass/volume] in Serum or Plasma", round(creatinine_base + i * 0.3, 2), "mg/dL", date_str))
        entries.append(make_observation(patient_fhir_id, "8480-6", "Systolic blood pressure", systolic_bp[i], "mmHg", date_str))
        entries.append(make_observation(patient_fhir_id, "8462-4", "Diastolic blood pressure", diastolic_bp[i], "mmHg", date_str))
        entries.append(make_observation(patient_fhir_id, "2345-7", "Glucose [Mass/volume] in Serum or Plasma", round(glucose_values[i], 1), "mg/dL", date_str))

    # BMI (once)
    entries.append(make_observation(patient_fhir_id, "39156-5", "Body mass index (BMI)", round(random.uniform(25, 42), 1), "kg/m2", base_date.strftime("%Y-%m-%dT%H:%M:%SZ")))

    # Potassium
    entries.append(make_observation(patient_fhir_id, "2823-3", "Potassium [Moles/volume] in Serum or Plasma", round(random.uniform(3.5, 5.8), 1), "mmol/L", (base_date + timedelta(days=420)).strftime("%Y-%m-%dT%H:%M:%SZ")))

    # Hemoglobin
    entries.append(make_observation(patient_fhir_id, "718-7", "Hemoglobin [Mass/volume] in Blood", round(random.uniform(9.0, 15.0), 1), "g/dL", (base_date + timedelta(days=420)).strftime("%Y-%m-%dT%H:%M:%SZ")))

    # --- Conditions ---
    t2dm_onset = (base_date - timedelta(days=random.randint(365, 3650))).strftime("%Y-%m-%d")
    ckd_onset = (base_date - timedelta(days=random.randint(180, 1825))).strftime("%Y-%m-%d")

    entries.append(make_condition(patient_fhir_id, "44054006", "Diabetes mellitus type 2", "active", t2dm_onset))

    # CKD stage based on latest eGFR
    latest_egfr = egfr_values[-1]
    if latest_egfr >= 60:
        ckd_code, ckd_display = "431855005", "Chronic kidney disease stage 2"
    elif latest_egfr >= 45:
        ckd_code, ckd_display = "433144002", "Chronic kidney disease stage 3A"
    elif latest_egfr >= 30:
        ckd_code, ckd_display = "431856006", "Chronic kidney disease stage 3B"
    elif latest_egfr >= 15:
        ckd_code, ckd_display = "431857002", "Chronic kidney disease stage 4"
    else:
        ckd_code, ckd_display = "433146000", "Chronic kidney disease stage 5"

    entries.append(make_condition(patient_fhir_id, ckd_code, ckd_display, "active", ckd_onset))

    # Hypertension
    if any(s > 140 for s in systolic_bp):
        entries.append(make_condition(patient_fhir_id, "59621000", "Essential hypertension", "active", t2dm_onset))

    # Dyslipidemia (common comorbidity)
    if random.random() > 0.3:
        entries.append(make_condition(patient_fhir_id, "55822004", "Hyperlipidemia", "active", t2dm_onset))

    # Diabetic nephropathy if UACR > 300
    if uacr_values[-1] > 300:
        entries.append(make_condition(patient_fhir_id, "236499007", "Diabetic nephropathy", "active", ckd_onset))

    # --- MedicationRequests ---
    med_date = base_date.strftime("%Y-%m-%dT%H:%M:%SZ")

    # Metformin (if eGFR allows)
    if latest_egfr >= 30:
        entries.append(make_medication_request(patient_fhir_id, "860975", "Metformin hydrochloride 500 MG Oral Tablet", "active", med_date))
    else:
        entries.append(make_medication_request(patient_fhir_id, "860975", "Metformin hydrochloride 500 MG Oral Tablet", "stopped", med_date))

    # SGLT2 inhibitor (empagliflozin or dapagliflozin)
    if latest_egfr >= 20:
        sglt2 = random.choice([
            ("1545653", "Empagliflozin 10 MG Oral Tablet"),
            ("1488564", "Dapagliflozin 10 MG Oral Tablet"),
        ])
        entries.append(make_medication_request(patient_fhir_id, sglt2[0], sglt2[1], "active", med_date))

    # GLP-1 RA
    if random.random() > 0.4:
        glp1 = random.choice([
            ("1991302", "Semaglutide 0.5 MG Injection"),
            ("897122", "Liraglutide 1.8 MG/ML Injectable Solution"),
        ])
        entries.append(make_medication_request(patient_fhir_id, glp1[0], glp1[1], "active", med_date))

    # ACEi/ARB (RAAS blocker)
    raas = random.choice([
        ("314076", "Lisinopril 10 MG Oral Tablet"),
        ("979480", "Losartan potassium 50 MG Oral Tablet"),
    ])
    entries.append(make_medication_request(patient_fhir_id, raas[0], raas[1], "active", med_date))

    # Statin
    entries.append(make_medication_request(patient_fhir_id, "597967", "Atorvastatin 20 MG Oral Tablet", "active", med_date))

    # Diuretic (if hypertension)
    if any(s > 140 for s in systolic_bp):
        entries.append(make_medication_request(patient_fhir_id, "310798", "Hydrochlorothiazide 25 MG Oral Tablet", "active", med_date))

    bundle = {
        "resourceType": "Bundle",
        "id": str(uuid.uuid4()),
        "type": "transaction",
        "entry": entries,
    }
    return bundle


def main():
    all_bundles = []
    for idx, pid in enumerate(PATIENT_FHIR_IDS):
        bundle = generate_patient_bundle(pid, idx)
        all_bundles.append(bundle)
        print(f"  Generated bundle for patient {pid}: {len(bundle['entry'])} resources")

    # Write as a single combined file
    output_file = OUTPUT_DIR / "cohort_t2dm_ckd.json"
    with open(output_file, "w") as f:
        json.dump(all_bundles, f, indent=2)
    print(f"\nWrote {len(all_bundles)} bundles to {output_file}")

    # Also write individual bundles
    for idx, (pid, bundle) in enumerate(zip(PATIENT_FHIR_IDS, all_bundles)):
        individual_file = OUTPUT_DIR / f"cohort_t2dm_ckd_{idx+1}.json"
        with open(individual_file, "w") as f:
            json.dump(bundle, f, indent=2)

    print(f"Also wrote {len(all_bundles)} individual bundle files")


if __name__ == "__main__":
    main()
