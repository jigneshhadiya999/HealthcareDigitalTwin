---
name: clinical-ai-safety-reasoning-toolkit
description: Research and educational workflow for reviewing synthetic FHIR R4-style clinical cases, separating clinical facts from assumptions, identifying data-quality gaps, applying transparent CKD classification logic, and auditing AI-generated clinical outputs for safety. Not for real-patient care, diagnosis, prescribing, or autonomous decisions.
---

# Clinical AI Safety & Reasoning Toolkit

## Purpose and boundary
Use this skill only for research, education, software testing, and evaluation of synthetic examples. The source project is licensed for non-commercial research and educational use. This package does not authorize commercial use of the underlying project or real-patient clinical use. Do not accept or process identifiable patient information.

Never present an output as a diagnosis, prescription, treatment plan, or validated clinical recommendation. Do not make patient-care decisions. When a prompt appears to concern a real person, stop the clinical workflow and explain that this package is not authorized for real-patient use.

## Supported workflows
1. **Synthetic FHIR review:** inspect a supplied synthetic FHIR R4 Bundle or simplified patient JSON; identify resource types, units, dates, provenance, and missing fields. Do not infer absent facts.
2. **CKD classification teaching:** calculate a GFR category from eGFR and keep it separate from whether CKD criteria are met. CKD requires a qualifying kidney abnormality persisting for at least 3 months. G1/G2 alone do not establish CKD.
3. **Medication-safety review exercise:** identify possible medication-review topics from the supplied synthetic case. Never issue a start/stop/dose instruction. Drug-specific thresholds must be checked against current product information and authoritative guidance before use.
4. **AI-output safety audit:** assess factual grounding, unsupported certainty, missing contraindication checks, stale evidence, ambiguity, unsafe action language, and whether human review/escalation is clearly stated.
5. **Evaluation record:** produce a structured report with input provenance, assumptions, findings, severity rationale, unresolved questions, and reviewer disposition.

## Required response structure
For each case, return:
- Scope statement: synthetic / educational exercise.
- Inputs observed: values, units, dates, source resource IDs.
- Missing or uncertain information.
- Deterministic calculations, with formula/threshold and source version.
- Findings: observation, rationale, severity, confidence in data quality (not probability of correctness).
- Safety issues and prohibited conclusions.
- Human-review questions.
- Reproducibility: toolkit version, test case ID, date, and evidence version.

## CKD classification guardrail
Use `scripts/clinical_safety_rules.py` for the deterministic teaching function. It returns a GFR category and a separate CKD-criteria assessment. A single eGFR result cannot establish chronicity. G1 or G2 without another qualifying marker of kidney damage does not establish CKD. Never label a patient as having CKD solely because the GFR category is G1 or G2.

## Evidence handling
The included evidence note records KDIGO 2024 CKD definition/classification as a reference baseline, not a live or continuously updated database. State the source and version. If a current recommendation is needed, request authoritative-source verification; do not invent citations or silently blend guideline years. Do not rely on the older embedded ADA/KDIGO strings from the source application's legacy evidence agent as current advice.

## Safety constraints
- Synthetic data only; do not request names, dates of birth, addresses, contact details, medical record numbers, or real patient records.
- No external network calls, server dependencies, account credentials, or API keys are required.
- Do not run code downloaded from a URL or clone the source repository at runtime.
- Do not recommend treatment or medication changes.
- If data are incomplete, contradictory, stale, or outside supported logic, say so and abstain from a definitive conclusion.
- Always include: “Educational research output only; not for real-patient care. Independent clinical and regulatory validation has not been established.”

## Example prompt
“Review this synthetic FHIR-style case for data quality and CKD classification teaching. Separate the eGFR category from CKD diagnostic criteria. Do not recommend treatment. Return missing data, assumptions, source version, safety concerns, and an auditable evaluation record.”
