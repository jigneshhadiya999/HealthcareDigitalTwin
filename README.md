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
- **8 n8n Workflow Orchestrations** for end-to-end automation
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
  1. Glycemic Management    5. Medication Safety
  2. Renal Function         6. Risk Stratification
  3. Cardiovascular Risk    7. Clinical Documentation
  4. Clinical Evidence      8. Patient Communication

  5-Layer Orchestrator: Validation > Parallel Execution
  > Cross-Agent Synthesis > Safety Review > Formatting
        |
        v
SAFETY & OUTPUT LAYER
  Grounding Checks | Red-Flag Escalation | Confidence Score
  Streamlit Dashboard (12 sections) | FastAPI (5 endpoints)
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

| # | Agent | Key Analysis | Safety Integration |
|---|-------|-------------|-------------------|
| 1 | Glycemic Management | HbA1c trends, glucose patterns, insulin needs | Hypoglycemia risk flags |
| 2 | Renal Function | eGFR staging, UACR trends, CKD progression | Nephrotoxic drug alerts |
| 3 | Cardiovascular Risk | BP analysis, lipid trends, cardiac risk | Hypertensive crisis flags |
| 4 | Clinical Evidence | Literature matching, guideline adherence | Evidence grounding checks |
| 5 | Medication Safety | Drug interactions, renal dosing, contraindications | Red-flag escalation |
| 6 | Risk Stratification | Multi-morbidity scoring, progression modeling | Composite risk alerts |
| 7 | Clinical Documentation | Structured summaries, timeline generation | Completeness validation |
| 8 | Patient Communication | Health literacy adaptation, action items | Safety message review |

### 5-Layer Orchestrator Pipeline

1. **Input Validation** - Twin state completeness and schema verification
2. **Parallel Agent Execution** - All 8 agents run concurrently on validated twin state
3. **Cross-Agent Synthesis** - Conflict detection, finding correlation, priority ranking
4. **Safety Review** - Red-flag aggregation, grounding verification, confidence scoring
5. **Output Formatting** - Structured clinical report with citations and confidence levels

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
| Twin Builder | 8 | 100% | State construction, lab summaries, CKD staging |
| Clinical Rules | 10 | 100% | Medication safety, threshold alerts, interactions |
| Agent Pipeline | 8 | 100% | Individual agent outputs, orchestrator flow |
| Safety Guardrails | 8 | 100% | Grounding checks, red flags, confidence scoring |
| Scenario Simulation | 4 | 100% | What-if events, state transitions, alert cascades |
| API & Integration | 4 | 100% | Endpoint responses, data flow, error handling |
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
|   |-- settings.py              # Configuration and environment
|-- src/
|   |-- ingest.py                # FHIR R4 bundle parser
|   |-- twin_builder.py          # Digital twin state builder
|   |-- clinical_rules.py        # Clinical rule engine
|   |-- safety_guardrails.py     # Safety and grounding checks
|   |-- api.py                   # FastAPI service (5 endpoints)
|   |-- dashboard.py             # Streamlit dashboard (12 sections)
|   |-- agents/
|   |   |-- base_agent.py        # Base agent class
|   |   |-- glycemic_agent.py    # Glycemic management
|   |   |-- renal_agent.py       # Renal function analysis
|   |   |-- cardiovascular_agent.py
|   |   |-- evidence_agent.py    # Clinical evidence
|   |   |-- medication_agent.py  # Medication safety
|   |   |-- risk_agent.py        # Risk stratification
|   |   |-- documentation_agent.py
|   |   |-- communication_agent.py
|   |   |-- orchestrator.py      # 5-layer pipeline orchestrator
|   |-- evaluation/
|   |   |-- benchmark_runner.py  # Evaluation framework
|   |   |-- golden_dataset.py    # 42 golden test cases
|   |-- scenarios/
|       |-- scenario_library.py  # 22+ clinical scenarios
|       |-- scenario_runner.py   # Scenario execution engine
|-- scripts/
|   |-- run_pipeline.py          # Pipeline runner
|   |-- generate_sample_bundles.py
|-- tests/
|   |-- eval_twin.py             # 53-test evaluation harness
|-- sql/
|   |-- schema.sql               # Database schema
|   |-- sample_data.sql          # Synthetic patient data
|   |-- micro_batch.sql          # Incremental processing
|-- docs/
|   |-- TECHNICAL_DOCUMENTATION.md
|   |-- RESEARCH_PRESENTATION.md
|-- requirements.txt
|-- .gitignore
|-- start_platform.bat           # Windows one-click launcher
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
2. Run `sql/schema.sql` in the SQL editor
3. Run `sql/sample_data.sql` to load synthetic patient data
4. Enable Row Level Security (RLS) on all tables
5. Update `.env` with your Supabase URL and API key

## API Endpoints

| Method | Endpoint | Description |
|--------|---------|-------------|
| GET | `/patients` | List all patients |
| GET | `/patients/{id}/twin` | Get digital twin state |
| GET | `/patients/{id}/analysis` | Run full agent pipeline |
| POST | `/scenarios/simulate` | Execute what-if scenario |
| GET | `/health` | System health check |

## Database Schema

12 Supabase (PostgreSQL) tables with RLS enabled:

| Table | Records | Purpose |
|-------|---------|--------|
| patients | 10 | FHIR Patient resources |
| observations | 16,865 | Lab results (LOINC coded) |
| conditions | 182 | Diagnoses (SNOMED CT) |
| medications | 516 | Prescriptions (RxNorm) |
| twin_states | Dynamic | Digital twin snapshots |
| agent_outputs | Dynamic | Agent analysis results |
| clinical_alerts | Dynamic | Safety alert history |
| scenarios | 22+ | Simulation definitions |
| scenario_results | Dynamic | Simulation outputs |
| eval_results | 42 | Benchmark test results |
| audit_log | Dynamic | System audit trail |
| user_preferences | Dynamic | Dashboard settings |

## Contributing

This project is for portfolio demonstration and educational purposes. Contributions, suggestions, and feedback are welcome.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/improvement`)
3. Commit changes (`git commit -m 'Add improvement'`)
4. Push to branch (`git push origin feature/improvement`)
5. Open a Pull Request

## License

This project is licensed for research and educational use only. See the disclaimer above.

## Author

**Dr. Jignesh Hadiya, MBBS**

- Clinical AI Validation & Medical Safety Specialist
- Medical Affairs AI Innovation, Eli Lilly
- LinkedIn: [Dr. Jignesh Hadiya](https://www.linkedin.com/in/dr-jignesh-hadiya/)
- GitHub: [jigneshhadiya999](https://github.com/jigneshhadiya999)

---

*Built with clinical precision and AI safety principles. Every output includes confidence scoring, grounding verification, and requires human clinical review.*
