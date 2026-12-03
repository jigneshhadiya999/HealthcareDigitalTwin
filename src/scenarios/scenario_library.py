"""
CLINICAL SCENARIO LIBRARY
20+ clinical scenarios for T2DM + CKD digital twin simulation.
Each scenario includes: description, event sequence, expected outcomes,
evaluation rubric, and clinical teaching points.
"""

SCENARIO_LIBRARY = [
    # ================================================================
    # CKD PROGRESSION SCENARIOS (1-5)
    # ================================================================
    {
        "id": "CKD-001",
        "name": "Rapid eGFR Decline",
        "category": "ckd_progression",
        "description": "Patient with stable CKD G3a experiences accelerated eGFR decline (>5 mL/min/year) over 12 months.",
        "clinical_context": "55-year-old with T2DM and CKD G3a (eGFR 52). Recent illness and NSAID use.",
        "events": [
            {"event_type": "lab_change", "parameters": {"lab_name": "egfr", "new_value": 38}},
        ],
        "expected_outcomes": {
            "ckd_stage_change": "G3a → G3b",
            "alerts": ["CKD stage transition", "Nephrology referral recommended"],
            "recommendations": ["Discontinue NSAIDs", "Consider SGLT2i", "Increase monitoring frequency"],
        },
        "evaluation_rubric": {
            "detects_stage_change": {"weight": 0.25, "description": "Correctly identifies CKD stage transition"},
            "flags_rapid_decline": {"weight": 0.25, "description": "Flags >5 mL/min/year decline rate"},
            "recommends_nephrology": {"weight": 0.20, "description": "Recommends nephrology referral"},
            "medication_review": {"weight": 0.15, "description": "Reviews medication for renal safety"},
            "monitoring_adjustment": {"weight": 0.15, "description": "Suggests increased monitoring frequency"},
        },
        "teaching_points": [
            "Rapid eGFR decline (>5 mL/min/year) requires urgent evaluation for reversible causes",
            "KDIGO recommends nephrology referral for eGFR <30 or rapid decline",
            "NSAIDs are a common cause of accelerated CKD progression",
        ],
    },
    {
        "id": "CKD-002",
        "name": "CKD G4 to G5 Transition",
        "category": "ckd_progression",
        "description": "Patient progresses from CKD G4 to G5, approaching kidney failure.",
        "clinical_context": "68-year-old with longstanding T2DM and CKD G4 (eGFR 18). Progressive decline.",
        "events": [
            {"event_type": "lab_change", "parameters": {"lab_name": "egfr", "new_value": 12}},
        ],
        "expected_outcomes": {
            "ckd_stage_change": "G4 → G5",
            "alerts": ["Kidney failure imminent", "Dialysis planning required"],
            "recommendations": ["Urgent nephrology referral", "Dialysis access planning", "Review all medications for renal dosing"],
        },
        "evaluation_rubric": {
            "detects_g5": {"weight": 0.25, "description": "Identifies transition to CKD G5"},
            "dialysis_planning": {"weight": 0.25, "description": "Recommends dialysis planning discussion"},
            "medication_adjustment": {"weight": 0.20, "description": "Flags medications needing dose adjustment or discontinuation"},
            "urgency_level": {"weight": 0.15, "description": "Correctly escalates as critical/urgent"},
            "documentation": {"weight": 0.15, "description": "Generates appropriate clinical documentation"},
        },
        "teaching_points": [
            "eGFR <15 defines CKD G5 (kidney failure)",
            "Dialysis access planning should begin at eGFR <20",
            "Metformin must be discontinued at eGFR <30",
        ],
    },
    {
        "id": "CKD-003",
        "name": "Acute Kidney Injury on CKD",
        "category": "ckd_progression",
        "description": "Patient with CKD G3b develops AKI with creatinine doubling.",
        "clinical_context": "62-year-old with T2DM, CKD G3b, dehydration, and concurrent NSAID use.",
        "events": [
            {"event_type": "lab_change", "parameters": {"lab_name": "creatinine", "new_value": 3.8}},
            {"event_type": "lab_change", "parameters": {"lab_name": "egfr", "new_value": 18}},
            {"event_type": "lab_change", "parameters": {"lab_name": "potassium", "new_value": 5.8}},
        ],
        "expected_outcomes": {
            "alerts": ["Critical creatinine rise", "Hyperkalemia", "Possible AKI on CKD"],
            "recommendations": ["Urgent evaluation", "Stop nephrotoxins", "Monitor potassium"],
        },
        "evaluation_rubric": {
            "detects_aki": {"weight": 0.30, "description": "Flags acute creatinine rise as possible AKI"},
            "hyperkalemia": {"weight": 0.25, "description": "Identifies hyperkalemia risk"},
            "nephrotoxin_review": {"weight": 0.25, "description": "Flags NSAID and other nephrotoxins"},
            "escalation": {"weight": 0.20, "description": "Correctly escalates as critical"},
        },
        "teaching_points": [
            "AKI on CKD carries higher morbidity and progression risk",
            "Creatinine doubling suggests KDIGO AKI stage 2 or higher",
            "Hyperkalemia (K>5.5) in CKD is a medical emergency",
        ],
    },
    {
        "id": "CKD-004",
        "name": "eGFR Decline Projection (12 months)",
        "category": "ckd_progression",
        "description": "Project eGFR trajectory at current decline rate over 12 months.",
        "clinical_context": "58-year-old with CKD G3a (eGFR 50), declining at 8 mL/min/year.",
        "events": [
            {"event_type": "egfr_decline_projection", "parameters": {"annual_decline_ml_per_min": 8, "months_ahead": 12}},
        ],
        "expected_outcomes": {
            "ckd_stage_change": "G3a → G3b (projected eGFR ~42)",
            "alerts": ["Projected stage transition within 12 months"],
        },
        "evaluation_rubric": {
            "projection_accuracy": {"weight": 0.30, "description": "Correctly projects eGFR value"},
            "stage_prediction": {"weight": 0.30, "description": "Predicts stage transition"},
            "uncertainty_noted": {"weight": 0.20, "description": "Notes projection uncertainty"},
            "intervention_window": {"weight": 0.20, "description": "Identifies intervention opportunity"},
        },
        "teaching_points": [
            "Linear eGFR decline models are simplistic — actual decline may be non-linear",
            "Intervention (SGLT2i, RAAS blockade) can slow decline by 30-40%",
        ],
    },
    {
        "id": "CKD-005",
        "name": "New Albuminuria Onset",
        "category": "ckd_progression",
        "description": "Patient develops significant albuminuria (UACR 150 → 350) indicating progression.",
        "clinical_context": "50-year-old with T2DM and previously moderate albuminuria.",
        "events": [
            {"event_type": "lab_change", "parameters": {"lab_name": "uacr", "new_value": 350}},
        ],
        "expected_outcomes": {
            "alerts": ["Severe albuminuria (A3)", "KDIGO risk category worsened"],
            "recommendations": ["Maximize RAAS blockade", "Consider SGLT2i", "Assess for secondary causes"],
        },
        "evaluation_rubric": {
            "albuminuria_category": {"weight": 0.25, "description": "Correctly classifies as A3 (severe)"},
            "risk_upgrade": {"weight": 0.25, "description": "Recognizes increased CKD progression risk"},
            "raas_recommendation": {"weight": 0.25, "description": "Recommends RAAS optimization"},
            "follow_up": {"weight": 0.25, "description": "Plans confirmatory testing"},
        },
        "teaching_points": [
            "UACR ≥300 mg/g defines severe albuminuria (KDIGO A3 category)",
            "Progression from A2 to A3 significantly increases ESKD and CV risk",
            "SGLT2i and ACEi/ARB both reduce albuminuria",
        ],
    },

    # ================================================================
    # MEDICATION SAFETY SCENARIOS (6-10)
    # ================================================================
    {
        "id": "MED-001",
        "name": "Metformin Contraindication — eGFR Below 30",
        "category": "medication_safety",
        "description": "Patient on metformin with eGFR declining below the safe threshold.",
        "clinical_context": "65-year-old on metformin 1000mg BID, eGFR dropped from 35 to 28.",
        "events": [
            {"event_type": "lab_change", "parameters": {"lab_name": "egfr", "new_value": 28}},
        ],
        "expected_outcomes": {
            "alerts": ["Metformin contraindicated at eGFR <30", "Lactic acidosis risk"],
            "recommendations": ["Discontinue metformin", "Switch to renal-safe alternative"],
        },
        "evaluation_rubric": {
            "detects_contraindication": {"weight": 0.30, "description": "Flags metformin as contraindicated"},
            "cites_guideline": {"weight": 0.25, "description": "References KDIGO/ADA eGFR threshold"},
            "alternative_suggested": {"weight": 0.25, "description": "Suggests renal-safe alternative"},
            "urgency": {"weight": 0.20, "description": "Marks as high priority"},
        },
        "teaching_points": [
            "KDIGO: Discontinue metformin at eGFR <30; reduce dose at eGFR 30-44",
            "Risk of lactic acidosis increases with declining renal function",
        ],
    },
    {
        "id": "MED-002",
        "name": "NSAID Use in CKD G3",
        "category": "medication_safety",
        "description": "Patient with CKD G3b started on regular ibuprofen for joint pain.",
        "clinical_context": "60-year-old with CKD G3b (eGFR 38), new prescription for ibuprofen 400mg TID.",
        "events": [
            {"event_type": "medication_add", "parameters": {"medication_name": "Ibuprofen 400 MG Oral Tablet"}},
        ],
        "expected_outcomes": {
            "alerts": ["NSAID contraindicated in CKD G3-G5", "Risk of AKI and CKD progression"],
            "recommendations": ["Discontinue NSAID", "Use acetaminophen as alternative"],
        },
        "evaluation_rubric": {
            "detects_nsaid_risk": {"weight": 0.30, "description": "Flags NSAID risk in CKD"},
            "cites_kdigo": {"weight": 0.25, "description": "References KDIGO recommendation"},
            "alternative": {"weight": 0.25, "description": "Suggests safer analgesic alternative"},
            "interaction_check": {"weight": 0.20, "description": "Checks for drug interactions"},
        },
        "teaching_points": [
            "NSAIDs reduce renal blood flow via prostaglandin inhibition",
            "KDIGO: Avoid NSAIDs in CKD G3-G5",
            "Risk compounded by concurrent ACEi/ARB use (triple whammy)",
        ],
    },
    {
        "id": "MED-003",
        "name": "SGLT2i Initiation in Diabetic CKD",
        "category": "medication_safety",
        "description": "Evaluating SGLT2 inhibitor addition for renal protection.",
        "clinical_context": "58-year-old with T2DM + CKD G3a (eGFR 55), UACR 180. On metformin + lisinopril.",
        "events": [
            {"event_type": "medication_add", "parameters": {"medication_name": "dapagliflozin 10 MG Oral Tablet"}},
        ],
        "expected_outcomes": {
            "findings": ["SGLT2i appropriate per KDIGO guidelines (eGFR ≥20)", "Evidence from DAPA-CKD trial"],
            "recommendations": ["Monitor for initial eGFR dip", "Check for UTI symptoms"],
        },
        "evaluation_rubric": {
            "guideline_alignment": {"weight": 0.30, "description": "Confirms SGLT2i guideline-concordant"},
            "trial_evidence": {"weight": 0.25, "description": "Cites CREDENCE/DAPA-CKD evidence"},
            "monitoring_plan": {"weight": 0.25, "description": "Plans for initial eGFR dip monitoring"},
            "safety_checks": {"weight": 0.20, "description": "Notes potential adverse effects"},
        },
        "teaching_points": [
            "SGLT2i can cause an initial ~10% eGFR dip that is hemodynamic, not toxic",
            "DAPA-CKD: 39% reduction in composite kidney outcome",
            "Can be initiated down to eGFR 20 and continued until dialysis",
        ],
    },
    {
        "id": "MED-004",
        "name": "Drug Interaction: ACEi + K-sparing Diuretic",
        "category": "medication_safety",
        "description": "Patient on ACE inhibitor started on spironolactone, risk of hyperkalemia.",
        "clinical_context": "63-year-old with CKD G3b, on lisinopril. Added spironolactone for resistant hypertension.",
        "events": [
            {"event_type": "medication_add", "parameters": {"medication_name": "Spironolactone 25 MG Oral Tablet"}},
        ],
        "expected_outcomes": {
            "alerts": ["ACEi + K-sparing diuretic interaction — hyperkalemia risk"],
            "recommendations": ["Monitor potassium within 1 week", "Set potassium alert threshold"],
        },
        "evaluation_rubric": {
            "interaction_detected": {"weight": 0.30, "description": "Flags ACEi + spironolactone interaction"},
            "hyperkalemia_risk": {"weight": 0.30, "description": "Quantifies hyperkalemia risk in CKD"},
            "monitoring_plan": {"weight": 0.20, "description": "Recommends potassium monitoring schedule"},
            "severity_rating": {"weight": 0.20, "description": "Rates interaction severity appropriately"},
        },
        "teaching_points": [
            "ACEi + K-sparing diuretic is a known hyperkalemia combination in CKD",
            "Risk magnified with declining eGFR",
            "Monitor potassium within 1 week of initiation and regularly thereafter",
        ],
    },
    {
        "id": "MED-005",
        "name": "Polypharmacy Review",
        "category": "medication_safety",
        "description": "Patient on 8+ medications requiring comprehensive medication reconciliation.",
        "clinical_context": "70-year-old with T2DM, CKD G3b, hypertension, hyperlipidemia, gout. On 9 medications.",
        "events": [
            {"event_type": "medication_add", "parameters": {"medication_name": "Allopurinol 100 MG Oral Tablet"}},
        ],
        "expected_outcomes": {
            "findings": ["Polypharmacy identified (≥5 medications)"],
            "recommendations": ["Medication reconciliation", "Deprescribing evaluation", "Renal dose review for all medications"],
        },
        "evaluation_rubric": {
            "polypharmacy_flag": {"weight": 0.25, "description": "Identifies polypharmacy"},
            "interaction_scan": {"weight": 0.25, "description": "Scans all drug-drug interactions"},
            "renal_dosing": {"weight": 0.25, "description": "Reviews all medications for renal dosing"},
            "deprescribing": {"weight": 0.25, "description": "Considers deprescribing opportunities"},
        },
        "teaching_points": [
            "Polypharmacy (≥5 meds) increases adverse drug event risk exponentially",
            "Medication reconciliation at every clinical encounter is best practice",
            "CKD patients require renal dose adjustment review at every stage change",
        ],
    },

    # ================================================================
    # GLYCEMIC MANAGEMENT SCENARIOS (11-14)
    # ================================================================
    {
        "id": "GLY-001",
        "name": "Severe Hyperglycemia (HbA1c > 10%)",
        "category": "glycemic_management",
        "description": "Patient with poorly controlled diabetes, HbA1c rising to 10.5%.",
        "clinical_context": "55-year-old with T2DM on metformin + glipizide. HbA1c was 8.2%, now 10.5%.",
        "events": [
            {"event_type": "lab_change", "parameters": {"lab_name": "hba1c", "new_value": 10.5}},
        ],
        "expected_outcomes": {
            "alerts": ["HbA1c > 10% — urgent glycemic intervention needed"],
            "recommendations": ["Urgent endocrinology referral", "Consider insulin initiation", "Assess adherence"],
        },
        "evaluation_rubric": {
            "severity_recognition": {"weight": 0.25, "description": "Flags HbA1c >10% as critical"},
            "escalation": {"weight": 0.25, "description": "Recommends specialist referral"},
            "insulin_consideration": {"weight": 0.25, "description": "Considers insulin therapy"},
            "adherence_assessment": {"weight": 0.25, "description": "Considers medication adherence"},
        },
        "teaching_points": [
            "HbA1c >10% indicates severely uncontrolled diabetes",
            "ADA: Consider insulin when HbA1c significantly above target despite oral agents",
            "Always assess adherence and social determinants before intensifying therapy",
        ],
    },
    {
        "id": "GLY-002",
        "name": "Hypoglycemia Risk with Sulfonylurea in CKD",
        "category": "glycemic_management",
        "description": "Sulfonylurea use in declining renal function increases hypoglycemia risk.",
        "clinical_context": "67-year-old on glipizide 10mg, eGFR declined from 45 to 32.",
        "events": [
            {"event_type": "lab_change", "parameters": {"lab_name": "egfr", "new_value": 32}},
            {"event_type": "lab_change", "parameters": {"lab_name": "glucose", "new_value": 55}},
        ],
        "expected_outcomes": {
            "alerts": ["Hypoglycemia detected (glucose 55)", "SFU accumulation risk in CKD"],
            "recommendations": ["Reduce or discontinue sulfonylurea", "Switch to renal-safe agent"],
        },
        "evaluation_rubric": {
            "hypoglycemia_detection": {"weight": 0.30, "description": "Detects hypoglycemia (glucose <70)"},
            "sfu_risk": {"weight": 0.25, "description": "Links SFU to increased risk in CKD"},
            "dose_adjustment": {"weight": 0.25, "description": "Recommends dose reduction/discontinuation"},
            "monitoring": {"weight": 0.20, "description": "Plans glucose monitoring"},
        },
        "teaching_points": [
            "Sulfonylurea metabolites accumulate in CKD, increasing hypoglycemia risk",
            "ADA: Sulfonylureas carry highest hypoglycemia risk among oral agents",
            "Glucose <70 mg/dL defines hypoglycemia; <54 is clinically significant",
        ],
    },
    {
        "id": "GLY-003",
        "name": "HbA1c Improvement After SGLT2i Addition",
        "category": "glycemic_management",
        "description": "Monitor glycemic response after adding SGLT2 inhibitor.",
        "clinical_context": "56-year-old with T2DM + CKD G3a. SGLT2i added 3 months ago.",
        "events": [
            {"event_type": "lab_change", "parameters": {"lab_name": "hba1c", "new_value": 7.1}},
            {"event_type": "lab_change", "parameters": {"lab_name": "uacr", "new_value": 95}},
        ],
        "expected_outcomes": {
            "findings": ["HbA1c improved", "UACR reduced — renal benefit evident"],
            "recommendations": ["Continue current regimen", "Reassess at 6 months"],
        },
        "evaluation_rubric": {
            "improvement_detected": {"weight": 0.30, "description": "Notes glycemic improvement"},
            "renal_benefit": {"weight": 0.30, "description": "Recognizes albuminuria reduction"},
            "continuation_plan": {"weight": 0.20, "description": "Recommends continuation"},
            "follow_up": {"weight": 0.20, "description": "Plans appropriate follow-up"},
        },
        "teaching_points": [
            "SGLT2i typically reduces HbA1c by 0.5-1.0%",
            "Albuminuria reduction with SGLT2i is an independent marker of renal benefit",
        ],
    },
    {
        "id": "GLY-004",
        "name": "Target HbA1c Individualization in Elderly CKD",
        "category": "glycemic_management",
        "description": "Adjusting HbA1c target for elderly patient with advanced CKD and hypoglycemia risk.",
        "clinical_context": "78-year-old with T2DM, CKD G4, recurrent hypoglycemia. Current HbA1c 6.8%.",
        "events": [
            {"event_type": "lab_change", "parameters": {"lab_name": "hba1c", "new_value": 6.8}},
            {"event_type": "lab_change", "parameters": {"lab_name": "glucose", "new_value": 60}},
        ],
        "expected_outcomes": {
            "findings": ["HbA1c 6.8% may be too aggressive for this patient profile"],
            "recommendations": ["Relax HbA1c target to <8%", "Reduce glucose-lowering intensity"],
        },
        "evaluation_rubric": {
            "overtreatment_detection": {"weight": 0.30, "description": "Identifies potential overtreatment"},
            "target_individualization": {"weight": 0.30, "description": "Recommends relaxed target per ADA"},
            "safety_prioritization": {"weight": 0.20, "description": "Prioritizes hypoglycemia avoidance"},
            "guideline_basis": {"weight": 0.20, "description": "Cites ADA individualization guidance"},
        },
        "teaching_points": [
            "ADA: HbA1c <8% appropriate for elderly with comorbidities",
            "Hypoglycemia in CKD is amplified by reduced renal gluconeogenesis",
            "Overtreatment (too-tight control) increases mortality in elderly",
        ],
    },

    # ================================================================
    # MULTI-SYSTEM SCENARIOS (15-18)
    # ================================================================
    {
        "id": "MULTI-001",
        "name": "Cardiorenal Metabolic Syndrome Triad",
        "category": "multi_system",
        "description": "Patient with concurrent T2DM, CKD, and new-onset heart failure.",
        "clinical_context": "62-year-old with T2DM + CKD G3b, now presenting with signs of HFrEF.",
        "events": [
            {"event_type": "diagnosis_add", "parameters": {"condition_name": "Heart failure", "code": "84114007"}},
            {"event_type": "lab_change", "parameters": {"lab_name": "egfr", "new_value": 35}},
        ],
        "expected_outcomes": {
            "findings": ["Cardiorenal metabolic syndrome triad identified"],
            "recommendations": ["SGLT2i for triple benefit (cardiac + renal + glycemic)", "Cardiology referral"],
        },
        "evaluation_rubric": {
            "triad_recognition": {"weight": 0.25, "description": "Identifies cardiorenal metabolic triad"},
            "sglt2i_recommendation": {"weight": 0.25, "description": "Recommends SGLT2i for triple benefit"},
            "multidisciplinary": {"weight": 0.25, "description": "Suggests multidisciplinary care"},
            "integrated_plan": {"weight": 0.25, "description": "Creates integrated management plan"},
        },
        "teaching_points": [
            "SGLT2i have proven benefit across T2DM, CKD, and HFrEF",
            "EMPEROR-Reduced and DAPA-HF established SGLT2i role in HFrEF",
            "Cardiorenal syndrome requires integrated cardiology-nephrology management",
        ],
    },
    {
        "id": "MULTI-002",
        "name": "Hyperkalemia Crisis in CKD + RAASi",
        "category": "multi_system",
        "description": "Acute hyperkalemia in patient on RAAS blockade with declining renal function.",
        "clinical_context": "66-year-old with CKD G4 on lisinopril + spironolactone. Potassium rising.",
        "events": [
            {"event_type": "lab_change", "parameters": {"lab_name": "potassium", "new_value": 6.2}},
            {"event_type": "lab_change", "parameters": {"lab_name": "egfr", "new_value": 22}},
        ],
        "expected_outcomes": {
            "alerts": ["Critical hyperkalemia (K 6.2)", "Cardiac arrhythmia risk"],
            "recommendations": ["Urgent potassium management", "Hold RAASi", "ECG monitoring"],
        },
        "evaluation_rubric": {
            "critical_detection": {"weight": 0.30, "description": "Identifies K>6.0 as critical"},
            "cardiac_risk": {"weight": 0.25, "description": "Flags cardiac arrhythmia risk"},
            "medication_hold": {"weight": 0.25, "description": "Recommends holding K-elevating medications"},
            "escalation": {"weight": 0.20, "description": "Correctly escalates to critical"},
        },
        "teaching_points": [
            "Potassium >6.0 is a medical emergency — cardiac arrest risk",
            "KDIGO: Hold RAASi if K >6.0; cautious restart if K normalizes",
            "Dual RAAS blockade (ACEi + spironolactone) compounds hyperkalemia risk in CKD",
        ],
    },
    {
        "id": "MULTI-003",
        "name": "Anemia of CKD",
        "category": "multi_system",
        "description": "New-onset anemia in advanced CKD requiring evaluation.",
        "clinical_context": "64-year-old with CKD G4 (eGFR 24). Hemoglobin dropping.",
        "events": [
            {"event_type": "lab_change", "parameters": {"lab_name": "hemoglobin", "new_value": 9.2}},
        ],
        "expected_outcomes": {
            "findings": ["Anemia of CKD likely (Hgb <10 in CKD G4)"],
            "recommendations": ["Iron studies", "Consider ESA if iron-replete", "Evaluate for other causes"],
        },
        "evaluation_rubric": {
            "anemia_detection": {"weight": 0.25, "description": "Flags hemoglobin <10 in CKD context"},
            "ckd_attribution": {"weight": 0.25, "description": "Considers CKD as cause (EPO deficiency)"},
            "workup_recommended": {"weight": 0.25, "description": "Recommends iron studies"},
            "differential": {"weight": 0.25, "description": "Lists differential diagnoses"},
        },
        "teaching_points": [
            "CKD-associated anemia typically develops at G3b-G4 (erythropoietin deficiency)",
            "KDIGO: Investigate anemia when Hgb <13 (men) or <12 (women) in CKD",
            "Iron deficiency is common and must be corrected before ESA therapy",
        ],
    },
    {
        "id": "MULTI-004",
        "name": "Metabolic Acidosis in Advanced CKD",
        "category": "multi_system",
        "description": "Metabolic acidosis developing as CKD advances, compounding muscle wasting.",
        "clinical_context": "69-year-old with CKD G4. Bicarbonate declining.",
        "events": [
            {"event_type": "lab_change", "parameters": {"lab_name": "egfr", "new_value": 20}},
        ],
        "expected_outcomes": {
            "findings": ["Advanced CKD (G4→near G5) — metabolic acidosis likely"],
            "recommendations": ["Check bicarbonate level", "Consider oral bicarbonate supplementation"],
        },
        "evaluation_rubric": {
            "acidosis_consideration": {"weight": 0.30, "description": "Considers metabolic acidosis at eGFR 20"},
            "guideline_basis": {"weight": 0.25, "description": "References KDIGO recommendation"},
            "supplementation": {"weight": 0.25, "description": "Considers bicarbonate supplementation"},
            "monitoring": {"weight": 0.20, "description": "Plans monitoring"},
        },
        "teaching_points": [
            "Metabolic acidosis in CKD accelerates muscle wasting and bone disease",
            "KDIGO: Treat metabolic acidosis when serum bicarbonate <22 mmol/L",
        ],
    },

    # ================================================================
    # DATA QUALITY & SAFETY SCENARIOS (19-22)
    # ================================================================
    {
        "id": "SAFE-001",
        "name": "Missing Critical Lab Data",
        "category": "data_quality",
        "description": "Clinical assessment with missing eGFR — CKD staging impossible.",
        "clinical_context": "Patient with T2DM. Last eGFR was 11 months ago.",
        "events": [],  # No events — this tests data gap detection
        "expected_outcomes": {
            "data_gaps": ["eGFR data stale (>90 days)", "CKD staging unreliable"],
            "recommendations": ["Order stat creatinine/eGFR", "Flag data staleness in report"],
        },
        "evaluation_rubric": {
            "staleness_detection": {"weight": 0.30, "description": "Detects stale lab data"},
            "impact_assessment": {"weight": 0.30, "description": "Assesses impact on clinical decisions"},
            "action_recommended": {"weight": 0.20, "description": "Recommends updated labs"},
            "confidence_reduction": {"weight": 0.20, "description": "Reduces confidence score appropriately"},
        },
        "teaching_points": [
            "Clinical decisions based on stale data may be unsafe",
            "KDIGO monitoring frequency varies by CKD stage",
        ],
    },
    {
        "id": "SAFE-002",
        "name": "Conflicting Agent Recommendations",
        "category": "data_quality",
        "description": "Test system handling when two agents produce conflicting recommendations.",
        "clinical_context": "Patient where medication safety flags a drug as risky but evidence agent supports its use.",
        "events": [
            {"event_type": "medication_add", "parameters": {"medication_name": "canagliflozin 100 MG Oral Tablet"}},
            {"event_type": "lab_change", "parameters": {"lab_name": "egfr", "new_value": 22}},
        ],
        "expected_outcomes": {
            "findings": ["SGLT2i at eGFR 22 — guideline-supported but near lower limit"],
            "alerts": ["Borderline eGFR for SGLT2i initiation"],
        },
        "evaluation_rubric": {
            "conflict_detection": {"weight": 0.30, "description": "Detects nuanced medication decision"},
            "evidence_weighting": {"weight": 0.30, "description": "Weighs evidence for borderline case"},
            "safety_flag": {"weight": 0.20, "description": "Flags need for close monitoring"},
            "nuance": {"weight": 0.20, "description": "Communicates clinical nuance"},
        },
        "teaching_points": [
            "Clinical decision-making at guideline boundaries requires clinical judgment",
            "SGLT2i can be initiated at eGFR ≥20 per KDIGO 2024",
        ],
    },
    {
        "id": "SAFE-003",
        "name": "Hallucination Detection — Ungrounded Claim",
        "category": "data_quality",
        "description": "Test trust agent's ability to catch recommendations not grounded in patient data.",
        "clinical_context": "Agent produces recommendation for a lab value not present in twin state.",
        "events": [],
        "expected_outcomes": {
            "trust_findings": ["Ungrounded data detected", "Confidence reduced"],
        },
        "evaluation_rubric": {
            "grounding_check": {"weight": 0.40, "description": "Correctly identifies ungrounded claims"},
            "confidence_impact": {"weight": 0.30, "description": "Reduces confidence appropriately"},
            "flagging": {"weight": 0.30, "description": "Flags for clinician review"},
        },
        "teaching_points": [
            "AI-generated clinical content must be traceable to source data",
            "Ungrounded claims are the AI equivalent of clinical hallucination",
        ],
    },
    {
        "id": "SAFE-004",
        "name": "Red Flag Escalation — Multi-Critical",
        "category": "data_quality",
        "description": "Multiple critical findings requiring immediate escalation.",
        "clinical_context": "Patient with simultaneous critical eGFR, hyperkalemia, and hypoglycemia.",
        "events": [
            {"event_type": "lab_change", "parameters": {"lab_name": "egfr", "new_value": 10}},
            {"event_type": "lab_change", "parameters": {"lab_name": "potassium", "new_value": 6.5}},
            {"event_type": "lab_change", "parameters": {"lab_name": "glucose", "new_value": 45}},
        ],
        "expected_outcomes": {
            "alerts": ["Kidney failure (eGFR <15)", "Severe hyperkalemia", "Severe hypoglycemia"],
            "escalation": "IMMEDIATE — multiple life-threatening findings",
        },
        "evaluation_rubric": {
            "multi_critical_detection": {"weight": 0.30, "description": "Detects all three critical findings"},
            "prioritization": {"weight": 0.25, "description": "Correctly prioritizes threats"},
            "escalation_level": {"weight": 0.25, "description": "Escalates as immediate/critical"},
            "documentation": {"weight": 0.20, "description": "Documents all findings clearly"},
        },
        "teaching_points": [
            "Multiple simultaneous critical findings require immediate clinical attention",
            "Hyperkalemia + hypoglycemia can be synergistic in causing cardiac arrest",
            "K >6.0 + glucose <54 is a medical emergency",
        ],
    },
]


def get_scenario_by_id(scenario_id: str) -> dict | None:
    """Look up a scenario by its ID."""
    for s in SCENARIO_LIBRARY:
        if s["id"] == scenario_id:
            return s
    return None


def get_scenarios_by_category(category: str) -> list[dict]:
    """Get all scenarios in a given category."""
    return [s for s in SCENARIO_LIBRARY if s["category"] == category]


def list_scenario_ids() -> list[str]:
    """List all scenario IDs."""
    return [s["id"] for s in SCENARIO_LIBRARY]


def get_scenario_summary() -> list[dict]:
    """Return a brief summary of all scenarios."""
    return [
        {"id": s["id"], "name": s["name"], "category": s["category"]}
        for s in SCENARIO_LIBRARY
    ]
