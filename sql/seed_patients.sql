-- =====================================================================
-- Seed the patients table for the bundled sample cohort
--
-- Run after sql/schema.sql and before any data load.
--
-- Why this file exists: observations, conditions, medications and
-- clinician_signoffs all carry a foreign key to patients(fhir_id), but the
-- Synthea bundles in data/sample_bundles/ contain only Observation,
-- Condition and MedicationRequest resources - no Patient resources - and
-- src/ingest.py reads the subject reference rather than creating the patient
-- row. Without these rows every insert fails on the foreign key.
--
-- The five ids below are the distinct Patient/<id> subject references found
-- across data/sample_bundles/. Demographics are left NULL because the
-- bundles do not carry them; the pipeline only needs fhir_id to join on.
-- Fill in full_name, birth_date and gender from your own Synthea Patient
-- resources if you have them.
--
-- Synthetic data only. No real PHI.
-- =====================================================================

INSERT INTO patients (fhir_id, full_name, birth_date, gender)
VALUES
    ('6e38fda8-af7a-4097-aaf1-7f064207ca4f', NULL, NULL, NULL),
    ('8055d1ca-46b7-44a3-a033-b918e4c3ecfb', NULL, NULL, NULL),
    ('8143897c-e650-4e55-b08d-8306e2f424bb', NULL, NULL, NULL),
    ('b0f49c80-b59b-4df6-8292-40ce8b8f8612', NULL, NULL, NULL),
    ('cf8014cd-71cb-4a58-9ead-505dad58b5db', NULL, NULL, NULL)
ON CONFLICT (fhir_id) DO NOTHING;

-- Verify
-- SELECT fhir_id, full_name FROM patients ORDER BY fhir_id;
