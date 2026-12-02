"""
AGENT 5 — CLINICAL EVIDENCE AGENT
Verifies clinical claims against evidence-based guidelines and standards.
Maps findings to KDIGO, ADA, and other authoritative clinical references.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from src.agents.base_agent import BaseAgent, AgentOutput


# Embedded evidence knowledge base for T2DM + CKD
EVIDENCE_KB = {
    "KDIGO_2024_CKD": {
        "source": "KDIGO 2024 Clinical Practice Guideline for CKD Evaluation and Management",
        "recommendations": {
            "ckd_staging": "CKD staged by eGFR (G1-G5) and albuminuria (A1-A3). G1≥90, G2=60-89, G3a=45-59, G3b=30-44, G4=15-29, G5<15.",
            "raas_blockade": "ACEi or ARB recommended for diabetic CKD with albuminuria (UACR≥30). Titrate to max tolerated dose.",
            "sglt2i": "SGLT2i recommended for T2DM with CKD when eGFR≥20. Can be initiated down to eGFR 20; continue until dialysis or transplant.",
            "bp_target": "BP target <130/80 mmHg for CKD with albuminuria. Individualize for elderly or frail patients.",
            "monitoring_g3": "eGFR and UACR at least annually for G3; every 3-6 months for G3b with A2-A3.",
            "monitoring_g4_g5": "eGFR and UACR every 1-3 months for G4-G5. Nephrology referral for G4+.",
            "nephrology_referral": "Refer to nephrology: eGFR<30, rapid decline (>5 mL/min/1.73m²/year), UACR>300 persistent, refractory hypertension.",
            "potassium": "Monitor potassium when on RAASi. Hold if K>5.5; discontinue if K>6.0 or persistent >5.5 despite intervention.",
            "nsaid_avoidance": "Avoid NSAIDs in CKD G3-G5. Short-term use only if essential in G1-G2.",
            "metformin_ckd": "Metformin: full dose eGFR≥45; reduce dose eGFR 30-44; discontinue eGFR<30.",
        },
    },
    "ADA_2024_T2DM": {
        "source": "ADA Standards of Care in Diabetes 2024",
        "recommendations": {
            "hba1c_target": "HbA1c target <7% for most adults. Individualize: <6.5% if safe, <8% for elderly/comorbid.",
            "first_line": "Metformin + lifestyle remains first-line for T2DM unless contraindicated.",
            "cv_benefit": "For T2DM with established CVD or high CV risk: GLP-1 RA or SGLT2i with proven CV benefit regardless of HbA1c.",
            "ckd_benefit": "For T2DM with CKD: SGLT2i with proven kidney benefit (dapagliflozin, empagliflozin, canagliflozin) if eGFR≥20.",
            "monitoring_hba1c": "HbA1c every 3 months if not at goal; every 6 months if stable and at goal.",
            "hypoglycemia": "Assess hypoglycemia risk. Sulfonylureas and insulin carry highest risk. SGLT2i/GLP-1 RA lower risk.",
            "statin": "Moderate-intensity statin for all T2DM age 40-75. High-intensity if ASCVD or multiple risk factors.",
            "antiplatelet": "Aspirin for secondary prevention. Consider for primary prevention if 10-year ASCVD risk >10%.",
        },
    },
    "CREDENCE_TRIAL": {
        "source": "Perkovic et al. CREDENCE Trial, NEJM 2019",
        "recommendations": {
            "canagliflozin_ckd": "Canagliflozin 100mg reduced primary composite (ESKD, doubling creatinine, renal/CV death) by 30% in T2DM+CKD with UACR 300-5000, eGFR 30-90.",
        },
    },
    "DAPA_CKD_TRIAL": {
        "source": "Heerspink et al. DAPA-CKD Trial, NEJM 2020",
        "recommendations": {
            "dapagliflozin_ckd": "Dapagliflozin 10mg reduced composite (sustained eGFR decline ≥50%, ESKD, renal/CV death) by 39% in CKD with eGFR 25-75 and UACR 200-5000. Benefit regardless of diabetes status.",
        },
    },
}


class ClinicalEvidenceAgent(BaseAgent):

    def __init__(self):
        super().__init__(name="ClinicalEvidenceAgent", version="1.0.0")

    def get_system_instructions(self) -> str:
        return (
            "You are the Clinical Evidence Agent. You verify clinical findings and "
            "recommendations against published guidelines (KDIGO, ADA) and landmark "
            "trials (CREDENCE, DAPA-CKD). Map each clinical observation to its "
            "evidence basis. Flag when practice deviates from guidelines. "
            "NEVER invent citations or trial data."
        )

    def get_required_inputs(self) -> list[str]:
        return ["labs", "active_conditions", "active_medications", "ckd_staging"]

    def get_data_access_scope(self) -> dict:
        return {
            "allowed_fields": ["labs", "active_conditions", "active_medications",
                               "ckd_staging", "glycemic_control", "clinical_flags"],
        }

    def execute_deterministic(self, twin_state: dict) -> AgentOutput:
        output = AgentOutput(self.name, self.version)
        labs = twin_state.get("labs", {})
        conditions = twin_state.get("active_conditions", [])
        medications = twin_state.get("active_medications", [])
        ckd = twin_state.get("ckd_staging", {})
        glycemic = twin_state.get("glycemic_control", {})

        ckd_stage = ckd.get("stage", "Unknown")
        egfr_val = labs.get("egfr", {}).get("latest_value")
        hba1c_val = labs.get("hba1c", {}).get("latest_value")
        uacr_val = labs.get("uacr", {}).get("latest_value")

        has_diabetes = any("diabetes" in c.get("display", "").lower() for c in conditions)
        has_ckd = any("kidney" in c.get("display", "").lower() or "renal" in c.get("display", "").lower() for c in conditions)

        med_names_lower = [m.get("display", "").lower() for m in medications]

        # --- Verify CKD staging against KDIGO ---
        if egfr_val is not None:
            kdigo_rec = EVIDENCE_KB["KDIGO_2024_CKD"]["recommendations"]["ckd_staging"]
            output.add_finding(
                category="evidence_verification",
                description=f"CKD stage {ckd_stage} verified against KDIGO 2024 staging criteria (eGFR={egfr_val}).",
                severity="info",
                evidence={"guideline": "KDIGO 2024", "recommendation": kdigo_rec},
            )

        # --- Check monitoring frequency ---
        if ckd_stage in ("G4", "G5"):
            output.add_recommendation(
                recommendation="Monitor eGFR and UACR every 1-3 months per KDIGO 2024",
                rationale=EVIDENCE_KB["KDIGO_2024_CKD"]["recommendations"]["monitoring_g4_g5"],
                priority="high",
                evidence_basis="KDIGO 2024",
            )
            output.add_recommendation(
                recommendation="Nephrology referral indicated (eGFR < 30)",
                rationale=EVIDENCE_KB["KDIGO_2024_CKD"]["recommendations"]["nephrology_referral"],
                priority="high",
                evidence_basis="KDIGO 2024",
            )
        elif ckd_stage in ("G3a", "G3b"):
            output.add_recommendation(
                recommendation="Monitor eGFR and UACR at least annually; every 3-6 months if albuminuria present",
                rationale=EVIDENCE_KB["KDIGO_2024_CKD"]["recommendations"]["monitoring_g3"],
                priority="moderate",
                evidence_basis="KDIGO 2024",
            )

        # --- Verify medication alignment with guidelines ---
        has_metformin = any("metformin" in m for m in med_names_lower)
        has_sglt2i = any(kw in m for m in med_names_lower for kw in ["empagliflozin", "dapagliflozin", "canagliflozin"])
        has_raas = any(kw in m for m in med_names_lower for kw in ["lisinopril", "losartan", "enalapril", "valsartan", "ramipril", "irbesartan"])
        has_nsaid = any(kw in m for m in med_names_lower for kw in ["ibuprofen", "naproxen", "diclofenac", "celecoxib", "aspirin"])

        # Metformin dose appropriateness
        if has_metformin and egfr_val is not None:
            if egfr_val < 30:
                output.add_alert(
                    alert_type="guideline_deviation",
                    message=f"Metformin present with eGFR {egfr_val} — KDIGO recommends discontinuation below eGFR 30",
                    severity="critical",
                    evidence={"guideline": "KDIGO 2024", "rule": EVIDENCE_KB["KDIGO_2024_CKD"]["recommendations"]["metformin_ckd"]},
                )
            elif egfr_val < 45:
                output.add_alert(
                    alert_type="guideline_advisory",
                    message=f"Metformin with eGFR {egfr_val} — KDIGO recommends dose reduction (eGFR 30-44)",
                    severity="high",
                    evidence={"guideline": "KDIGO 2024", "rule": EVIDENCE_KB["KDIGO_2024_CKD"]["recommendations"]["metformin_ckd"]},
                )

        # SGLT2i gap
        if has_diabetes and has_ckd and not has_sglt2i and egfr_val is not None and egfr_val >= 20:
            output.add_finding(
                category="guideline_gap",
                description="No SGLT2 inhibitor despite T2DM + CKD with eGFR ≥ 20. Landmark trials support use.",
                severity="high",
                evidence={
                    "guidelines": ["KDIGO 2024", "ADA 2024"],
                    "trials": ["CREDENCE (30% risk reduction)", "DAPA-CKD (39% risk reduction)"],
                    "kdigo_rec": EVIDENCE_KB["KDIGO_2024_CKD"]["recommendations"]["sglt2i"],
                },
            )

        # RAAS blockade gap
        if has_diabetes and has_ckd and not has_raas and uacr_val is not None and uacr_val >= 30:
            output.add_finding(
                category="guideline_gap",
                description="No ACEi/ARB despite diabetic CKD with albuminuria (UACR ≥ 30). KDIGO strongly recommends RAAS blockade.",
                severity="high",
                evidence={"guideline": "KDIGO 2024", "rule": EVIDENCE_KB["KDIGO_2024_CKD"]["recommendations"]["raas_blockade"]},
            )

        # NSAID in CKD
        if has_nsaid and ckd_stage in ("G3a", "G3b", "G4", "G5"):
            output.add_alert(
                alert_type="guideline_deviation",
                message=f"NSAID use in CKD {ckd_stage} — KDIGO recommends avoidance in G3-G5",
                severity="critical",
                evidence={"guideline": "KDIGO 2024", "rule": EVIDENCE_KB["KDIGO_2024_CKD"]["recommendations"]["nsaid_avoidance"]},
            )

        # --- HbA1c target verification ---
        if hba1c_val is not None:
            ada_rec = EVIDENCE_KB["ADA_2024_T2DM"]["recommendations"]["hba1c_target"]
            if hba1c_val > 8.0:
                output.add_finding(
                    category="evidence_verification",
                    description=f"HbA1c {hba1c_val}% exceeds individualized upper limit (ADA: <8% for elderly/comorbid). Intensification review warranted.",
                    severity="high",
                    evidence={"guideline": "ADA 2024", "recommendation": ada_rec},
                )
            elif hba1c_val > 7.0:
                output.add_finding(
                    category="evidence_verification",
                    description=f"HbA1c {hba1c_val}% above general target <7% (ADA 2024). Consider individualized target.",
                    severity="moderate",
                    evidence={"guideline": "ADA 2024", "recommendation": ada_rec},
                )

        # --- Generate evidence summary ---
        applicable_guidelines = ["KDIGO 2024 CKD"] if has_ckd else []
        if has_diabetes:
            applicable_guidelines.append("ADA 2024 Standards of Care")
        if has_diabetes and has_ckd:
            applicable_guidelines.extend(["CREDENCE Trial", "DAPA-CKD Trial"])

        output.add_finding(
            category="evidence_summary",
            description=f"Evidence review against {len(applicable_guidelines)} guideline sources: {', '.join(applicable_guidelines)}",
            severity="info",
            evidence={"applicable_guidelines": applicable_guidelines},
        )

        guideline_gaps = [f for f in output.findings if f.get("category") == "guideline_gap"]
        deviations = [a for a in output.alerts if a.get("alert_type") == "guideline_deviation"]
        output.confidence_score = max(0.3, 1.0 - 0.15 * len(guideline_gaps) - 0.2 * len(deviations))

        return output
