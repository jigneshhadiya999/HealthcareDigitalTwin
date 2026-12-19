# Review notes — Agensi draft

## Branch and scope
This package is on `agensi/clinical-ai-safety-toolkit`, created from the existing `main` branch. It is an additive draft under `agensi/clinical-ai-safety-toolkit/`. The existing application source and root licence were not modified.

## Clinical corrections included in this draft
1. The skill distinguishes GFR category from CKD criteria. G1/G2 alone do not establish CKD in the absence of another qualifying marker of kidney damage.
2. CKD criteria require qualifying kidney abnormality for at least 3 months.
3. The teaching function reports indeterminate when required evidence or chronicity is missing.
4. The toolkit makes no treatment or medication-change recommendations.
5. Confidence is not represented as a probability of clinical correctness.

These principles align with KDIGO 2024 CKD definition and classification. The included reference note links to the primary guideline. See KDIGO 2024, definition and classification section, Table 1 and Table 2.

## Source application findings not changed in this package
- The legacy `src/clinical_rules.py` still has a function named `classify_ckd_stage` that assigns G1/G2 labels from eGFR alone. It remains unchanged on this branch; do not reuse it as a CKD diagnostic function without a separately reviewed patch.
- The legacy evidence agent contains embedded recommendations with mixed guideline vintages. These should be source-verified and versioned before any reuse.
- The original FastAPI service includes patient/cohort and write endpoints. The inspected route definitions did not show authentication dependencies and CORS was configured broadly. Do not deploy or expose this service publicly until authentication, authorization, CORS, audit, input validation, and database access controls are independently reviewed.
- The original repository's Supabase service-role configuration must never be exposed to an untrusted client.
- Existing benchmark claims are project-reported. This draft does not assert that the original 42-case benchmark has been independently reproduced.

## Test status
Unit tests have been authored for the new self-contained teaching module. They have **not yet been executed in a clean runtime** as part of this GitHub branch operation. Passing tests, when run, will not establish clinical validity. Independent clinical review and adversarial evaluation remain required.

## Commercial and publication status
The original custom licence is reproduced verbatim. This draft is not an executed commercial permission. No Agensi submission, listing, or publication has been performed. Owner approval remains required before any marketplace action.
