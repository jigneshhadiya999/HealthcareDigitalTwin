-- Phase 10: Clinician sign-off (human-in-the-loop persistence)
-- Run in the Supabase SQL Editor after the phase7 tables exist.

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

-- Row Level Security on; with no policies, only service_role can read or write.
ALTER TABLE clinician_signoffs ENABLE ROW LEVEL SECURITY;

GRANT ALL ON clinician_signoffs TO service_role;
