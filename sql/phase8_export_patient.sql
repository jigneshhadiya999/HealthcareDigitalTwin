-- Phase 8 Verification: Export patient data for twin builder testing
-- Target patient: 8143897c-e650-4e55-b08d-8306e2f424bb (Coleman27 Huel628)

-- Patient record
SELECT json_build_object(
  'patient', (SELECT row_to_json(p) FROM (
    SELECT fhir_id, given_name, family_name, birth_date, gender
    FROM patients WHERE fhir_id = '8143897c-e650-4e55-b08d-8306e2f424bb'
  ) p),
  'observations', (SELECT json_agg(row_to_json(o)) FROM (
    SELECT fhir_id, patient_fhir_id, loinc_code, value, unit, effective_date
    FROM observations
    WHERE patient_fhir_id = '8143897c-e650-4e55-b08d-8306e2f424bb'
    ORDER BY effective_date ASC
  ) o),
  'conditions', (SELECT json_agg(row_to_json(c)) FROM (
    SELECT fhir_id, patient_fhir_id, snomed_code, display, clinical_status, onset_date
    FROM conditions
    WHERE patient_fhir_id = '8143897c-e650-4e55-b08d-8306e2f424bb'
  ) c),
  'medications', (SELECT json_agg(row_to_json(m)) FROM (
    SELECT fhir_id, patient_fhir_id, rxnorm_code, display, status, authored_on
    FROM medications
    WHERE patient_fhir_id = '8143897c-e650-4e55-b08d-8306e2f424bb'
  ) m)
) AS twin_export;
