-- =====================================================================
-- Healthcare Digital Twin — consolidated database schema
-- Target: Supabase (PostgreSQL 15+). Run this once in the SQL Editor.
--
-- This file supersedes the incremental phase files for a fresh setup:
--   sql/phase7_create_tables.sql       (observations, conditions, medications,
--                                       ingestion_runs)
--   sql/phase10_clinician_signoffs.sql (clinician_signoffs)
-- Those files are kept for history. New installs need only this file,
-- followed by sql/phase7_ingest_data.sql (or the sql/batch_*.sql and
-- sql/micro/mb_*.sql files) to load the synthetic cohort.
--
-- All data is Synthea-generated synthetic patient data. No real PHI.
-- =====================================================================

-- ---------------------------------------------------------------------
-- 1. Patients (FHIR Patient) — parent table referenced by all others
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS patients (
    patient_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fhir_id TEXT NOT NULL,
    full_name TEXT,
    birth_date DATE,
    gender TEXT,
    raw_json JSONB DEFAULT '{}'::jsonb,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT patients_fhir_id_key UNIQUE (fhir_id)
);

CREATE INDEX IF NOT EXISTS idx_patients_name ON patients(full_name);

-- ---------------------------------------------------------------------
-- 2. Observations (eGFR, HbA1c, UACR, creatinine, BP, etc.)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS observations (
    observation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fhir_id TEXT NOT NULL,
    patient_fhir_id TEXT NOT NULL REFERENCES patients(fhir_id),
    code TEXT NOT NULL,
    display TEXT NOT NULL,
    value_num DOUBLE PRECISION,
    value_text TEXT,
    unit TEXT,
    effective_date TIMESTAMPTZ,
    status TEXT DEFAULT 'final',
    category TEXT DEFAULT 'laboratory',
    raw_json JSONB DEFAULT '{}'::jsonb,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT observations_fhir_id_key UNIQUE (fhir_id)
);

CREATE INDEX IF NOT EXISTS idx_observations_patient ON observations(patient_fhir_id);
CREATE INDEX IF NOT EXISTS idx_observations_code ON observations(code);
CREATE INDEX IF NOT EXISTS idx_observations_date ON observations(effective_date);

-- ---------------------------------------------------------------------
-- 3. Conditions (T2DM, CKD stage, hypertension, etc.)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS conditions (
    condition_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fhir_id TEXT NOT NULL,
    patient_fhir_id TEXT NOT NULL REFERENCES patients(fhir_id),
    code TEXT NOT NULL,
    display TEXT NOT NULL,
    clinical_status TEXT DEFAULT 'active',
    verification_status TEXT DEFAULT 'confirmed',
    onset_date TEXT,
    raw_json JSONB DEFAULT '{}'::jsonb,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT conditions_fhir_id_key UNIQUE (fhir_id)
);

CREATE INDEX IF NOT EXISTS idx_conditions_patient ON conditions(patient_fhir_id);
CREATE INDEX IF NOT EXISTS idx_conditions_code ON conditions(code);

-- ---------------------------------------------------------------------
-- 4. Medications (antihyperglycemics, SGLT2i, GLP-1 RA, RAAS, statins)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS medications (
    medication_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    fhir_id TEXT NOT NULL,
    patient_fhir_id TEXT NOT NULL REFERENCES patients(fhir_id),
    code TEXT NOT NULL,
    display TEXT NOT NULL,
    status TEXT DEFAULT 'active',
    intent TEXT DEFAULT 'order',
    authored_date TEXT,
    raw_json JSONB DEFAULT '{}'::jsonb,
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT medications_fhir_id_key UNIQUE (fhir_id)
);

CREATE INDEX IF NOT EXISTS idx_medications_patient ON medications(patient_fhir_id);
CREATE INDEX IF NOT EXISTS idx_medications_status ON medications(status);

-- ---------------------------------------------------------------------
-- 5. Ingestion runs (audit trail for each FHIR load)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS ingestion_runs (
    run_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    finished_at TIMESTAMPTZ,
    status TEXT NOT NULL DEFAULT 'running',
    files_total INTEGER DEFAULT 0,
    patients_upserted INTEGER DEFAULT 0,
    observations_upserted INTEGER DEFAULT 0,
    conditions_upserted INTEGER DEFAULT 0,
    medications_upserted INTEGER DEFAULT 0,
    fhir_412_count INTEGER DEFAULT 0,
    error_summary TEXT,
    run_metadata JSONB DEFAULT '{}'::jsonb
);

-- ---------------------------------------------------------------------
-- 6. Clinician sign-offs (human-in-the-loop persistence)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS clinician_signoffs (
    signoff_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_fhir_id TEXT NOT NULL REFERENCES patients(fhir_id),
    reviewer_name TEXT NOT NULL,
    reviewer_role TEXT,
    decision TEXT NOT NULL CHECK (decision IN ('approved', 'approved_with_changes', 'needs_review', 'rejected')),
    comments TEXT,
    twin_snapshot_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_signoffs_patient ON clinician_signoffs(patient_fhir_id);

-- ---------------------------------------------------------------------
-- 7. Row Level Security
-- With RLS enabled and no policies defined, only service_role can read or
-- write. Add explicit policies before exposing any table to anon clients.
-- ---------------------------------------------------------------------
ALTER TABLE patients            ENABLE ROW LEVEL SECURITY;
ALTER TABLE observations        ENABLE ROW LEVEL SECURITY;
ALTER TABLE conditions          ENABLE ROW LEVEL SECURITY;
ALTER TABLE medications         ENABLE ROW LEVEL SECURITY;
ALTER TABLE ingestion_runs      ENABLE ROW LEVEL SECURITY;
ALTER TABLE clinician_signoffs  ENABLE ROW LEVEL SECURITY;

-- ---------------------------------------------------------------------
-- 8. Service-role privileges
-- ---------------------------------------------------------------------
GRANT ALL ON patients           TO service_role;
GRANT ALL ON observations       TO service_role;
GRANT ALL ON conditions         TO service_role;
GRANT ALL ON medications        TO service_role;
GRANT ALL ON ingestion_runs     TO service_role;
GRANT ALL ON clinician_signoffs TO service_role;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO service_role;
