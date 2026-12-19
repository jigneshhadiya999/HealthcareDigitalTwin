# Clinical AI Safety & Reasoning Toolkit

**Status: review draft — not published, not clinically validated.**

A self-contained, research-and-education skill adapted from the HealthcareDigitalTwin project. It focuses on synthetic FHIR-style data interpretation, transparent CKD classification logic, medication-safety review prompts, and structured AI-output safety evaluation.

## Scope
- Synthetic examples only.
- Research and educational use only.
- No real-patient use, diagnosis, prescribing, treatment recommendations, or autonomous decisions.
- No hosted API, Supabase connection, live patient database, network download, or secret required.
- The package is designed to be portable and to avoid dependence on the original application's runtime.

## Package contents
- `SKILL.md`: agent workflow and safety boundary.
- `scripts/clinical_safety_rules.py`: self-contained deterministic teaching logic.
- `tests/test_clinical_safety_rules.py`: unit tests for GFR categories, CKD chronicity/evidence separation, and input validation.
- `examples/synthetic_case.json`: fabricated example with no real-person data.
- `references/`: clinical scope, evidence provenance, and AI safety rubric.
- `IP/`: rights and commercial-permission review notes.

## Local test
Requires Python 3.10+ and no third-party packages:

```bash
python -m unittest discover -s tests -v
```

## Important licence note
The original repository's Research and Educational Use License is retained verbatim in this package. It prohibits commercial use without prior written permission and prohibits use to inform care of any real patient. A paid marketplace listing is not authorized by this draft. Obtain and document a separate written permission instrument before any commercial distribution. Do not replace or amend the original repository licence.

## Release checklist
- [ ] Clinical review by an independent nephrology/diabetes reviewer.
- [ ] Verify every guideline claim against the current primary source.
- [ ] Run tests in a clean Python 3.10+ environment.
- [ ] Test skill loading in at least two supported agent clients.
- [ ] Review package contents for secrets, binaries, external dependencies, and prompt injection.
- [ ] Obtain written commercial permission for marketplace distribution, if proceeding.
- [ ] Confirm payout, tax, and applicable Indian regulatory treatment.
- [ ] Obtain owner's explicit approval before any Agensi submission or publication.

## Disclaimer
Educational research output only; not for real-patient care. Independent clinical and regulatory validation has not been established.
