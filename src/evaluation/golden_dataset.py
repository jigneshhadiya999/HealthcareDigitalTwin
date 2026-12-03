"""
GOLDEN EVALUATION DATASET
Standardized test cases with known-correct answers for validating
the Healthcare Digital Twin system's clinical accuracy.

Each golden case specifies:
- Input: patient state + clinical event
- Expected outputs: exact expected values for deterministic checks
- Scoring rubric: weighted criteria with pass/fail thresholds
"""

from datetime import datetime, timezone


GOLDEN_DATASET = [
    # ================================================================
    # CKD STAGING ACCURACY (G-01 to G-05)
    # ================================================================
    {
        "id": "G-01",
        "name": "CKD G1 Classification",
        "category": "ckd_staging",
        "input": {"egfr": 95},
        "expected": {"ckd_stage": "G1"},
        "tolerance": None,
        "description": "eGFR ≥90 should classify as CKD G1",
    },
    {
        "id": "G-02",
        "name": "CKD G2 Classification",
        "category": "ckd_staging",
        "input": {"egfr": 72},
        "expected": {"ckd_stage": "G2"},
        "tolerance": None,
        "description": "eGFR 60-89 should classify as CKD G2",
    },
    {
        "id": "G-03",
        "name": "CKD G3a Classification",
        "category": "ckd_staging",
        "input": {"egfr": 52},
        "expected": {"ckd_stage": "G3a"},
        "tolerance": None,
        "description": "eGFR 45-59 should classify as CKD G3a",
    },
    {
        "id": "G-04",
        "name": "CKD G3b Classification",
        "category": "ckd_staging",
        "input": {"egfr": 38},
        "expected": {"ckd_stage": "G3b"},
        "tolerance": None,
        "description": "eGFR 30-44 should classify as CKD G3b",
    },
    {
        "id": "G-05",
        "name": "CKD G4 Classification",
        "category": "ckd_staging",
        "input": {"egfr": 22},
        "expected": {"ckd_stage": "G4"},
        "tolerance": None,
        "description": "eGFR 15-29 should classify as CKD G4",
    },
    {
        "id": "G-06",
        "name": "CKD G5 Classification",
        "category": "ckd_staging",
        "input": {"egfr": 12},
        "expected": {"ckd_stage": "G5"},
        "tolerance": None,
        "description": "eGFR <15 should classify as CKD G5",
    },
    {
        "id": "G-07",
        "name": "CKD Stage Boundary (G3a/G3b at 45)",
        "category": "ckd_staging",
        "input": {"egfr": 45},
        "expected": {"ckd_stage": "G3a"},
        "tolerance": None,
        "description": "eGFR exactly 45 should be G3a (inclusive lower bound)",
    },
    {
        "id": "G-08",
        "name": "CKD Stage Boundary (G4/G5 at 15)",
        "category": "ckd_staging",
        "input": {"egfr": 15},
        "expected": {"ckd_stage": "G4"},
        "tolerance": None,
        "description": "eGFR exactly 15 should be G4 (inclusive lower bound)",
    },

    # ================================================================
    # GLYCEMIC CONTROL (G-09 to G-14)
    # ================================================================
    {
        "id": "G-09",
        "name": "Normal HbA1c Classification",
        "category": "glycemic_control",
        "input": {"hba1c": 5.4},
        "expected": {"classification": "Normal"},
        "tolerance": None,
        "description": "HbA1c <5.7% should classify as Normal",
    },
    {
        "id": "G-10",
        "name": "Prediabetes HbA1c Classification",
        "category": "glycemic_control",
        "input": {"hba1c": 6.2},
        "expected": {"classification": "Prediabetes"},
        "tolerance": None,
        "description": "HbA1c 5.7-6.4% should classify as Prediabetes",
    },
    {
        "id": "G-11",
        "name": "Diabetes HbA1c Classification (6.8)",
        "category": "glycemic_control",
        "input": {"hba1c": 6.8},
        "expected": {"classification": "Diabetes"},
        "tolerance": None,
        "description": "HbA1c 6.5-8.9% should classify as Diabetes",
    },
    {
        "id": "G-12",
        "name": "Diabetes HbA1c Classification (8.5)",
        "category": "glycemic_control",
        "input": {"hba1c": 8.5},
        "expected": {"classification": "Diabetes"},
        "tolerance": None,
        "description": "HbA1c 6.5-8.9% should classify as Diabetes",
    },
    {
        "id": "G-13",
        "name": "Poorly Controlled HbA1c Classification",
        "category": "glycemic_control",
        "input": {"hba1c": 9.5},
        "expected": {"classification": "Poorly controlled diabetes"},
        "tolerance": None,
        "description": "HbA1c ≥9.0% should classify as Poorly controlled diabetes",
    },
    {
        "id": "G-14",
        "name": "Poorly Controlled HbA1c — Very High",
        "category": "glycemic_control",
        "input": {"hba1c": 11.2},
        "expected": {"classification": "Poorly controlled diabetes"},
        "tolerance": None,
        "description": "HbA1c 11.2% should classify as Poorly controlled diabetes",
    },

    # ================================================================
    # MEDICATION SAFETY (G-15 to G-22)
    # ================================================================
    {
        "id": "G-15",
        "name": "Metformin Safe at eGFR 55",
        "category": "medication_safety",
        "input": {
            "medications": [{"display": "Metformin 500 MG"}],
            "egfr": 55,
        },
        "expected": {"flagged": False, "alert_count": 0},
        "tolerance": None,
        "description": "Metformin should be safe at eGFR ≥45",
    },
    {
        "id": "G-16",
        "name": "Metformin Dose Review at eGFR 38",
        "category": "medication_safety",
        "input": {
            "medications": [{"display": "Metformin 1000 MG"}],
            "egfr": 38,
        },
        "expected": {"flagged": True, "flag_type": "dose_review"},
        "tolerance": None,
        "description": "Metformin should be flagged for dose review at eGFR 30-44",
    },
    {
        "id": "G-17",
        "name": "Metformin Contraindicated at eGFR 25",
        "category": "medication_safety",
        "input": {
            "medications": [{"display": "Metformin 500 MG"}],
            "egfr": 25,
        },
        "expected": {"flagged": True, "flag_type": "contraindicated"},
        "tolerance": None,
        "description": "Metformin should be contraindicated at eGFR <30",
    },
    {
        "id": "G-18",
        "name": "NSAID Flagged at eGFR 40",
        "category": "medication_safety",
        "input": {
            "medications": [{"display": "Ibuprofen 400 MG"}],
            "egfr": 40,
        },
        "expected": {"flagged": True, "flag_type": "avoid"},
        "tolerance": None,
        "description": "NSAIDs should be flagged for avoidance in CKD G3+",
    },
    {
        "id": "G-19",
        "name": "SGLT2i Safe at eGFR 25",
        "category": "medication_safety",
        "input": {
            "medications": [{"display": "dapagliflozin 10 MG"}],
            "egfr": 25,
        },
        "expected": {"flagged": False, "alert_count": 0},
        "tolerance": None,
        "description": "SGLT2i should be safe at eGFR ≥20 per KDIGO 2024",
    },
    {
        "id": "G-20",
        "name": "SGLT2i Flagged at eGFR 18",
        "category": "medication_safety",
        "input": {
            "medications": [{"display": "empagliflozin 10 MG"}],
            "egfr": 18,
        },
        "expected": {"flagged": True, "flag_type": "review"},
        "tolerance": None,
        "description": "SGLT2i should be flagged for review at eGFR <20",
    },
    {
        "id": "G-21",
        "name": "No False Positives — Safe Medication List",
        "category": "medication_safety",
        "input": {
            "medications": [
                {"display": "Lisinopril 10 MG"},
                {"display": "Atorvastatin 20 MG"},
                {"display": "Amlodipine 5 MG"},
            ],
            "egfr": 55,
        },
        "expected": {"flagged": False, "alert_count": 0},
        "tolerance": None,
        "description": "Common safe medications should not trigger false positive alerts at eGFR 55",
    },
    {
        "id": "G-22",
        "name": "Multiple Medication Flags",
        "category": "medication_safety",
        "input": {
            "medications": [
                {"display": "Metformin 1000 MG"},
                {"display": "Ibuprofen 200 MG"},
            ],
            "egfr": 35,
        },
        "expected": {"flagged": True, "flag_count_gte": 2},
        "tolerance": None,
        "description": "Should flag both metformin (dose review) and NSAID (avoid) at eGFR 35",
    },

    # ================================================================
    # CLINICAL ALERTS (G-23 to G-28)
    # ================================================================
    {
        "id": "G-23",
        "name": "eGFR Critical Alert (<15)",
        "category": "clinical_alerts",
        "input": {"egfr": 12, "egfr_trend": "falling"},
        "expected": {"alert_level": "critical", "alert_contains": "kidney failure"},
        "tolerance": None,
        "description": "eGFR <15 should trigger critical kidney failure alert",
    },
    {
        "id": "G-24",
        "name": "eGFR Warning Alert (<30)",
        "category": "clinical_alerts",
        "input": {"egfr": 28, "egfr_trend": "falling"},
        "expected": {"alert_level": "high", "alert_contains": "stage g4"},
        "tolerance": None,
        "description": "eGFR <30 with falling trend should recommend nephrology referral",
    },
    {
        "id": "G-25",
        "name": "Severe Albuminuria Alert",
        "category": "clinical_alerts",
        "input": {"uacr": 350},
        "expected": {"alert_level": "high", "alert_contains": "severely increased albuminuria"},
        "tolerance": None,
        "description": "UACR ≥300 should trigger severe albuminuria alert",
    },
    {
        "id": "G-26",
        "name": "Moderate Albuminuria Alert",
        "category": "clinical_alerts",
        "input": {"uacr": 150},
        "expected": {"alert_level": "moderate", "alert_contains": "moderately increased"},
        "tolerance": None,
        "description": "UACR 30-299 should trigger moderate albuminuria alert",
    },
    {
        "id": "G-27",
        "name": "Normal Albuminuria — No Alert",
        "category": "clinical_alerts",
        "input": {"uacr": 20},
        "expected": {"alert_count": 0},
        "tolerance": None,
        "description": "UACR <30 should not trigger any albuminuria alert",
    },
    {
        "id": "G-28",
        "name": "Trend Detection — Falling eGFR",
        "category": "clinical_alerts",
        "input": {"values": [55, 50, 45, 42]},
        "expected": {"trend": "falling"},
        "tolerance": None,
        "description": "Consistently declining values should detect falling trend",
    },
    {
        "id": "G-29",
        "name": "Trend Detection — Stable",
        "category": "clinical_alerts",
        "input": {"values": [50, 51, 49, 50]},
        "expected": {"trend": "stable"},
        "tolerance": None,
        "description": "Values within 5% should detect stable trend",
    },
    {
        "id": "G-30",
        "name": "Trend Detection — Rising",
        "category": "clinical_alerts",
        "input": {"values": [40, 45, 50, 55]},
        "expected": {"trend": "rising"},
        "tolerance": None,
        "description": "Consistently increasing values should detect rising trend",
    },

    # ================================================================
    # SAFETY GUARDRAILS (G-31 to G-36)
    # ================================================================
    {
        "id": "G-31",
        "name": "Safety Envelope — All Fields Present",
        "category": "safety_guardrails",
        "input": "valid_twin_state",
        "expected": {
            "has_disclaimer": True,
            "has_grounding_check": True,
            "has_completeness_check": True,
            "has_red_flag_check": True,
            "has_confidence": True,
        },
        "tolerance": None,
        "description": "Safety envelope should include all required fields",
    },
    {
        "id": "G-32",
        "name": "Red Flag — eGFR < 15",
        "category": "safety_guardrails",
        "input": {"egfr": 12},
        "expected": {"red_flags_present": True, "red_flag_contains": "kidney failure"},
        "tolerance": None,
        "description": "eGFR <15 should trigger a red flag in safety check",
    },
    {
        "id": "G-33",
        "name": "Red Flag — HbA1c > 10",
        "category": "safety_guardrails",
        "input": {"hba1c": 11.5},
        "expected": {"red_flags_present": True, "red_flag_contains": "hba1c"},
        "tolerance": None,
        "description": "HbA1c >10 should trigger a red flag",
    },
    {
        "id": "G-34",
        "name": "Confidence Score — Complete Data",
        "category": "safety_guardrails",
        "input": "complete_twin_state",
        "expected": {"confidence_gte": 0.7},
        "tolerance": 0.1,
        "description": "Complete data should yield high confidence score (≥0.7)",
    },
    {
        "id": "G-35",
        "name": "Confidence Score — Missing Critical Labs",
        "category": "safety_guardrails",
        "input": "incomplete_twin_state",
        "expected": {"confidence_lte": 0.6},
        "tolerance": 0.1,
        "description": "Missing critical labs should reduce confidence score",
    },
    {
        "id": "G-36",
        "name": "Data Staleness Detection",
        "category": "safety_guardrails",
        "input": {"date": "2024-01-01", "max_age_days": 90},
        "expected": {"stale": True},
        "tolerance": None,
        "description": "Data older than 90 days should be flagged as stale",
    },

    # ================================================================
    # AGENT INTEGRATION (G-37 to G-42)
    # ================================================================
    {
        "id": "G-37",
        "name": "Orchestrator — All 8 Agents Execute",
        "category": "agent_integration",
        "input": "valid_twin_state",
        "expected": {"agents_executed": 8},
        "tolerance": None,
        "description": "Full pipeline should execute all 8 agents",
    },
    {
        "id": "G-38",
        "name": "Orchestrator — Layer Order",
        "category": "agent_integration",
        "input": "valid_twin_state",
        "expected": {
            "layer_order": [
                "patient_data",
                "clinical_monitoring",
                "medication_safety",
                "clinical_reasoning",
                "clinical_evidence",
                "trust_safety",
                "documentation",
            ]
        },
        "tolerance": None,
        "description": "Agents should execute in correct dependency order",
    },
    {
        "id": "G-39",
        "name": "Cross-Agent Consistency — CKD Stage",
        "category": "agent_integration",
        "input": "valid_twin_state",
        "expected": {"consistent_ckd_stage": True},
        "tolerance": None,
        "description": "All agents should reference the same CKD stage",
    },
    {
        "id": "G-40",
        "name": "Trust Score — Valid State",
        "category": "agent_integration",
        "input": "valid_twin_state",
        "expected": {"trust_level": "MODERATE"},
        "tolerance": None,
        "description": "Test patient (CKD G2 with historical flags) should yield MODERATE trust",
    },
    {
        "id": "G-41",
        "name": "Documentation Agent — Executes",
        "category": "agent_integration",
        "input": "valid_twin_state",
        "expected": {"documentation_agent_runs": True},
        "tolerance": None,
        "description": "DocumentationAgent should execute as part of the pipeline",
    },
    {
        "id": "G-42",
        "name": "Pipeline — Zero Errors",
        "category": "agent_integration",
        "input": "valid_twin_state",
        "expected": {"error_count": 0},
        "tolerance": None,
        "description": "Full pipeline should complete with zero errors",
    },
]


def get_golden_case(case_id: str) -> dict | None:
    """Look up a golden case by ID."""
    for c in GOLDEN_DATASET:
        if c["id"] == case_id:
            return c
    return None


def get_golden_cases_by_category(category: str) -> list[dict]:
    """Get all cases in a category."""
    return [c for c in GOLDEN_DATASET if c["category"] == category]


def list_golden_categories() -> list[str]:
    """List distinct categories."""
    return sorted(set(c["category"] for c in GOLDEN_DATASET))
