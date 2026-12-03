# Trustworthy Healthcare Digital Twin & Multi-Agent Clinical Intelligence Platform

### T2DM + CKD Clinical Decision Support System

**Built by Dr. Jignesh Hadiya** | MBBS Physician | Clinical AI Validation & Medical Safety

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)](https://streamlit.io)
[![FHIR R4](https://img.shields.io/badge/FHIR-R4-orange.svg)](https://hl7.org/fhir/R4/)
[![Supabase](https://img.shields.io/badge/Supabase-PostgreSQL-darkgreen.svg)](https://supabase.com)
[![n8n](https://img.shields.io/badge/n8n-Workflows-purple.svg)](https://n8n.io)
[![Tests](https://img.shields.io/badge/Benchmarks-42%2F42%20Passing-brightgreen.svg)]()
[![License](https://img.shields.io/badge/License-Research%20%26%20Educational-lightgrey.svg)]()

> **Disclaimer**: This system is for research, portfolio demonstration, and educational purposes only. It does not provide medical advice, diagnosis, or treatment recommendations. All outputs require review by qualified healthcare professionals before any clinical use.

---

## Overview

A production-grade **clinical digital twin platform** that combines FHIR-compliant data ingestion, deterministic clinical rules, an **8-agent AI pipeline**, and safety guardrails to deliver trustworthy clinical intelligence for **Type 2 Diabetes Mellitus (T2DM)** and **Chronic Kidney Disease (CKD)** patients.

The platform ingests Synthea-generated synthetic patient data (10 patients, 17,500+ FHIR R4 records), builds longitudinal digital twin states, runs multi-agent analysis, and surfaces actionable clinical flags with built-in safety checks, grounding verification, and confidence scoring.

### Key Highlights

- **8 Specialized AI Agents** with a 5-layer orchestrator pipeline
- **42/42 Golden Benchmark Tests** passing at 100%
- **FHIR R4 Compliant** with LOINC, SNOMED CT, RxNorm coding
- **KDIGO 2012 Guidelines** for CKD staging (G1-G5)
- **Safety-First Architecture** with grounding checks, red-flag escalation, confidence scoring
- **22+ Clinical Scenarios** with what-if simulation
- **8 n8n Workflow Orchestrations** driving the automation endpoints (configured in n8n Cloud; workflow exports are not included in this repository)
- **12-Section Clinician Dashboard** built with Streamlit

---

## System Architecture

```
DATA INGESTION LAYER
  Synthea FHIR R4 Bundles > Parser > Supabase PostgreSQL
  (Patient, Observation, Condition, MedicationRequest)
        |
        v
DIGITAL TWIN BUILDER
  Lab Summaries | CKD Staging | Medication Safety
  Comorbidity Mapping | Clinical Flags | Twin State JSON
        |
        v
8-AGENT AI ANALYSIS PIPELINE
  1. Patient Data           5. Clinical Evidence
  2. Clinical Monitoring    6. Twin Simulation
  3. Medication Safety      7. Trust & Safety
  4. Clinical Reasoning     8. Documentation

  5-Layer Orchestrator: Data > Reasoning > Simulation
  > Trust & Safety > Documentation
        |
        v
SAFETY & OUTPUT LAYER
  Grounding Checks | Red-Flag Escalation | Confidence Score
  Streamlit Dashboard (12 sections) | FastAPI (13 endpoints)
```

## Clinical Domain Coverage

### Type 2 Diabetes (T2DM)
| Parameter | LOINC Code | Clinical Use |
|-----------|------------|-------------|
| HbA1c | 4548-4 | Glycemic control (target <7%) |
| Fasting Glucose | 1558-6 | Acute glucose monitoring |
| Random Glucose | 2345-7 | Point-of-care testing |
| BMI | 39156-5 | Metabolic risk assessment |

### Chronic Kidney Disease (CKD)
| Parameter | LOINC Code | Clinical Use |
|-----------|------------|-------------|
| eGFR (CKD-EPI) | 33914-3 | Kidney function staging |
| Serum Creatinine | 2160-0 | Renal filtration marker |
| UACR | 9318-7 | Albuminuria detection |
| BUN | 3094-0 | Nitrogen waste monitoring |

### KDIGO 2012 CKD Staging
| Stage | eGFR Range | Description | Action Level |
|-------|-----------|-------------|-------------|
| G1 | >=90 | Normal/High | Monitor |
| G2 | 60-89 | Mildly decreased | Monitor |
| G3a | 45-59 | Mild-moderate decrease | Caution |
| G3b | 30-44 | Moderate-severe decrease | Adjust meds |
| G4 | 15-29 | Severely decreased | Specialist |
| G5 | <15 | Kidney failure | Urgent |

## 8-Agent AI Pipeline

| # | Agent | Module | Key Analysis |
|---|-------|--------|--------------|
| 1 | Patient Data | `patient_data_agent.py` | Longitudinal history, FHIR resource organisation, missing/conflicting data detection, structured context for other agents |
| 2 | Clinical Monitoring | `clinical_monitoring_agent.py` | Vitals and lab evaluation, current vs previous comparison, clinically significant change and deterioration flags |
| 3 | Medication Safety | `medication_safety_agent.py` | Medication list review, allergies, interactions, renal-function dosing concerns, unsafe-recommendation detection |
| 4 | Clinical Reasoning | `clinical_reasoning_agent.py` | Synthesis across agents, interpretation of findings, differential considerations, uncertainty, escalation triggers |
| 5 | Clinical Evidence | `evidence_agent.py` | Verification of claims against KDIGO, ADA and other authoritative guidance |
| 6 | Digital Twin Simulation | `simulation_agent.py` | Hypothetical event application, twin state transitions, pre- vs post-event comparison |
| 7 | Trust & Safety Validation | `trust_safety_agent.py` | Hallucination, contradiction and grounding review of every other agent's output; produces the trust report |
| 8 | Clinical Documentation | `documentation_agent.py` | Clinical summaries, progress notes and structured reports from twin state and agent outputs |

### 5-Layer Orchestrator Pipeline

Agents are grouped into dependency layers by `src/agents/orchestrator.py`, so each layer only runs once the inputs it depends on exist:

1. **Data layer** - Patient Data, Clinical Monitoring and Medication Safety agents build the factual picture from the twin state
2. **Reasoning layer** - Clinical Reasoning and Clinical Evidence agents interpret those findings against guidelines
3. **Simulation layer** (optional) - the Simulation agent runs only when a what-if scenario is supplied
4. **Trust & safety layer** - the Trust & Safety Validation agent reviews every preceding output for grounding, contradictions and safety violations
5. **Documentation layer** - the Clinical Documentation agent assembles the structured clinical report

Layer order is fixed; within the data layer the agents are independent and the layer is structured to allow parallel execution.

## Medication-Renal Safety Rules

| Medication Class | eGFR Threshold | Rule | Severity |
|-----------------|---------------|------|----------|
| Metformin | <30 | Contraindicated | Critical |
| Metformin | 30-44 | Reduce dose | Warning |
| SGLT2 Inhibitors | <20 | Do not initiate | Critical |
| NSAIDs | <30 | Avoid | Critical |
| ACE Inhibitors | <15 | Specialist review | Warning |

## Safety Guardrails

- **Grounding Checks**: Every agent output verified against source FHIR data
- **Red-Flag Escalation**: Critical findings (eGFR <15, HbA1c >10%) trigger immediate alerts
- **Confidence Scoring**: Multi-dimensional scoring (data completeness, clinical consistency, evidence support)
- **Data Gap Detection**: Missing labs, outdated results, incomplete medication lists flagged
- **Human-in-the-Loop**: All outputs marked as decision-support requiring clinician review

## Evaluation & Benchmarks

### Golden Dataset Results: 42/42 Tests Passing (100%)

| Category | Tests | Pass Rate | Description |
|----------|-------|-----------|-------------|
| `ckd_staging` | 8 | 100% | KDIGO G1-G5 classification across eGFR boundaries |
| `glycemic_control` | 6 | 100% | HbA1c and glucose interpretation, target thresholds |
| `medication_safety` | 8 | 100% | Renal dosing rules, contraindications, interactions |
| `clinical_alerts` | 8 | 100% | Threshold alerts and red-flag generation |
| `safety_guardrails` | 6 | 100% | Grounding checks, data-gap detection, confidence scoring |
| `agent_integration` | 6 | 100% | Agent outputs and orchestrator pipeline flow |
| **Total** | **42** | **100%** | **Zero regressions across all categories** |

## Clinical Scenario Simulation

22+ pre-built clinical scenarios for what-if analysis:

| Category | Scenarios | Example |
|----------|----------|--------|
| CKD Progression | 5 | eGFR decline 60 to 30, stage transition alerts |
| Glycemic Events | 4 | HbA1c spike >10%, medication adjustment triggers |
| Medication Changes | 5 | SGLT2i initiation at low eGFR, NSAID in CKD |
| Cardiovascular | 4 | Hypertensive crisis, new cardiac risk factors |
| Multi-System | 4 | Combined CKD+DM deterioration, polypharmacy risks |

## n8n Workflow Orchestration

8 automated workflows for end-to-end clinical intelligence:

| # | Workflow | Function |
|---|---------|----------|
| 1 | Data Ingestion Pipeline | FHIR bundle parsing and database loading |
| 2 | Twin Builder | Digital twin state construction |
| 3 | Agent Pipeline | 8-agent analysis orchestration |
| 4 | Clinical Monitoring | Threshold-based alerting |
| 5 | Scenario Simulation | What-if event processing |
| 6 | Evaluation Benchmark | Golden dataset test execution |
| 7 | Alert & Notification | Multi-channel alert routing |
| 8 | Reporting | Clinical report generation |

## Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|--------|
| Backend | Python 3.10+, FastAPI | API services, clinical logic |
| Database | Supabase (PostgreSQL) | FHIR data storage, RLS security |
| Frontend | Streamlit | 12-section clinician dashboard |
| Standards | FHIR R4, LOINC, SNOMED CT, RxNorm | Healthcare interoperability |
| Orchestration | n8n | Workflow automation (8 workflows) |
| AI/ML | Rule-based + Optional LLM | Deterministic with AI enhancement |
| Testing | Custom evaluation harness | 42 golden benchmark tests |

## Project Structure

```
HealthcareDigitalTwin/
|-- config/
|   |-- settings.py                    # Configuration and environment
|-- src/
|   |-- ingest.py                      # FHIR R4 bundle parser
|   |-- twin_builder.py                # Digital twin state builder
|   |-- clinical_rules.py              # Clinical rule engine
|   |-- safety_guardrails.py           # Safety and grounding checks
|   |-- api.py                         # FastAPI service (13 endpoints)
|   |-- dashboard.py                   # Streamlit dashboard (12 sections)
|   |-- agents/
|   |   |-- base_agent.py              # Base agent class
|   |   |-- patient_data_agent.py      # Agent 1: patient data
|   |   |-- clinical_monitoring_agent.py  # Agent 2: vitals and labs
|   |   |-- medication_safety_agent.py # Agent 3: medication safety
|   |   |-- clinical_reasoning_agent.py   # Agent 4: clinical reasoning
|   |   |-- evidence_agent.py          # Agent 5: clinical evidence
|   |   |-- simulation_agent.py        # Agent 6: twin simulation
|   |   |-- trust_safety_agent.py      # Agent 7: trust and safety
|   |   |-- documentation_agent.py     # Agent 8: documentation
|   |   |-- orchestrator.py            # 5-layer pipeline orchestrator
|   |-- evaluation/
|   |   |-- benchmark_runner.py        # Evaluation framework
|   |   |-- golden_dataset.py          # Golden test cases (42 run)
|   |-- scenarios/
|       |-- scenario_library.py        # 22+ clinical scenarios
|       |-- scenario_runner.py         # Scenario execution engine
|-- scripts/
|   |-- run_pipeline.py                # End-to-end pipeline runner
|   |-- generate_sample_bundles.py     # Synthea bundle generator
|-- tests/
|   |-- eval_twin.py                   # 53-test evaluation harness
|-- sql/
|   |-- schema.sql                     # Consolidated database schema (start here)
|   |-- phase7_create_tables.sql       # Historical incremental schema
|   |-- seed_patients.sql              # Patient rows for the sample cohort
|   |-- phase7_ingest_data.sql         # Synthetic cohort load
|   |-- phase8_export_patient.sql      # Patient export query
|   |-- phase10_clinician_signoffs.sql # Sign-off table (historical)
|   |-- batch_1..6.sql, exec_batch_1..8.sql  # Chunked loads
|   |-- micro/mb_01..35.sql            # Micro-batch loads for large inserts
|-- data/
|   |-- sample_bundles/                # Synthea FHIR R4 bundles
|   |-- twin_snapshots/                # Generated twin states
|   |-- pipeline_result.json           # Latest pipeline output
|   |-- benchmark_report.json          # Latest benchmark results
|   |-- test_patient_export.json       # Offline test fixture
|-- docs/
|   |-- TECHNICAL_DOCUMENTATION.md     # Full technical documentation
|   |-- RESEARCH_PRESENTATION.md       # Research write-up
|   |-- research_presentation.html      # Presentation (HTML)
|   |-- system_architecture.html       # Architecture diagram (HTML)
|-- requirements.txt
|-- .env.example                       # Environment template
|-- .gitignore
|-- LICENSE
|-- start_platform.bat                 # Windows one-click launcher
|-- README.md
```

## Quick Start

### Prerequisites

- Python 3.10+
- Supabase account (free tier works)
- n8n account (optional, for workflow orchestration)

### Installation

```bash
# Clone the repository
git clone https://github.com/jigneshhadiya999/HealthcareDigitalTwin.git
cd HealthcareDigitalTwin

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your Supabase credentials
```

### Running the Platform

```bash
# Windows: One-click launcher
start_platform.bat

# Or run components individually:

# Start FastAPI backend
uvicorn src.api:app --reload --port 8000

# Start Streamlit dashboard (new terminal)
streamlit run src/dashboard.py

# Run evaluation benchmarks
python -m tests.eval_twin
```

### Database Setup

1. Create a Supabase project
2. Run `sql/schema.sql` in the SQL Editor - this creates all six tables, their indexes, Row Level Security and service-role grants in one step
3. Run `sql/seed_patients.sql` - the sample bundles carry no Patient resources, and every other table has a foreign key to `patients(fhir_id)`, so the loads below fail without it
4. Load the synthetic cohort with `sql/phase7_ingest_data.sql`, or run the chunked files (`sql/batch_1..6.sql`, then `sql/micro/mb_01..35.sql`) if your editor times out on the single large file
5. Copy `.env.example` to `.env` and set `SUPABASE_URL` and `SUPABASE_KEY`

RLS is enabled with no policies defined, so only the `service_role` key can read or write. Add explicit policies before exposing any table to an anon client.

The database is optional: with no Supabase credentials configured, the pipeline and dashboard fall back to the Synthea bundles in `data/sample_bundles/` and the twin snapshots in `data/twin_snapshots/`.

## API Endpoints

**Core endpoints**

| Method | Endpoint | Description |
|--------|---------|-------------|
| GET | `/health` | System health check |
| GET | `/patients` | List all patients |
| GET | `/patients/{fhir_id}/twin` | Get digital twin state |
| GET | `/patients/{fhir_id}/flags` | Clinical flags for one patient |
| GET | `/cohort/summary` | Cohort-level summary |

**Automation endpoints** (called by the n8n workflows)

| Method | Endpoint | Description |
|--------|---------|-------------|
| GET | `/cohort/ids` | Patient id list for workflow fan-out |
| GET | `/twin/{fhir_id}` | Fetch a stored twin state |
| POST | `/twin/{fhir_id}/build` | Rebuild a twin state |
| POST | `/pipeline/run` | Run the full 8-agent pipeline |
| POST | `/monitor` | Threshold monitoring sweep |
| POST | `/evaluate` | Execute the golden benchmark suite |
| POST | `/scenario/run` | Execute a what-if scenario |
| POST | `/ingest` | Trigger FHIR bundle ingestion |

Interactive OpenAPI docs are served at `/docs` once the API is running.

## Database Schema

Six Supabase (PostgreSQL) tables, all with RLS enabled (`sql/schema.sql`):

| Table | Records | Purpose |
|-------|---------|--------|
| `patients` | 10 | FHIR Patient resources |
| `observations` | 16,865 | Lab results (LOINC coded) |
| `conditions` | 182 | Diagnoses (SNOMED CT) |
| `medications` | 516 | Prescriptions (RxNorm) |
| `ingestion_runs` | Per load | Ingestion audit trail (counts, failures, run metadata) |
| `clinician_signoffs` | Per review | Human-in-the-loop sign-off decisions and comments |

Twin states, agent outputs, scenario results and benchmark reports are **not** database tables - they are generated artifacts written to `data/` as JSON (`data/twin_snapshots/`, `data/pipeline_result.json`, `data/benchmark_report.json`), which keeps every run reproducible from the repository alone.

## Contributing

This project is for portfolio demonstration and educational purposes. Contributions, suggestions, and feedback are welcome.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/improvement`)
3. Commit changes (`git commit -m 'Add improvement'`)
4. Push to branch (`git push origin feature/improvement`)
5. Open a Pull Request

## License

Released under a **Research and Educational Use License** - see [LICENSE](LICENSE) for the full terms, including the non-commercial condition and the clinical disclaimer.

## Author

**Dr. Jignesh Hadiya, MBBS**

- Clinical AI Validation & Medical Safety Specialist
- Medical Affairs AI Innovation, Eli Lilly
- LinkedIn: [Dr. Jignesh Hadiya](https://www.linkedin.com/in/dr-jignesh-hadiya/)
- GitHub: [jigneshhadiya999](https://github.com/jigneshhadiya999)

---

*Built with clinical precision and AI safety principles. Every output includes confidence scoring, grounding verification, and requires human clinical review.*
