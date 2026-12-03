-- Phase 7: Create observations, conditions, medications tables
-- Run this in Supabase SQL Editor

-- 1. Observations table (eGFR, HbA1c, UACR, creatinine, BP, etc.)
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

-- 2. Conditions table (T2DM, CKD stage, hypertension, etc.)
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

-- 3. Medications table (antihyperglycemics, SGLT2i, GLP-1 RA, RAAS, statins, etc.)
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

-- 4. Ingestion runs audit table (Phase 9)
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

-- 5. Grant service_role privileges
GRANT ALL ON observations TO service_role;
GRANT ALL ON conditions TO service_role;
GRANT ALL ON medications TO service_role;
GRANT ALL ON ingestion_runs TO service_role;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO service_role;
