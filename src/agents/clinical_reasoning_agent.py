"""
AGENT 4 — CLINICAL REASONING AGENT
Synthesizes information from other agents, interprets clinical findings,
identifies differential considerations, explains uncertainty, and
identifies when escalation is necessary.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from src.agents.base_agent import BaseAgent, AgentOutput


class ClinicalReasoningAgent(BaseAgent):

    def __init__(self):
        super().__init__(name="ClinicalReasoningAgent", version="1.0.0")

    def get_system_instructions(self) -> str:
        return (
            "You are the Clinical Reasoning Agent. You synthesize outputs from the "
            "Patient Data, Clinical Monitoring, and Medication Safety agents to form "
            "an integrated clinical assessment. Identify patterns across findings, "
            "explain clinical significance, flag uncertainty, and determine whether "
            "escalation is needed. NEVER prescribe treatment or make definitive "
            "diagnoses — present clinical reasoning for clinician review."
        )

    def get_required_inputs(self) -> list[str]:
        return ["labs", "active_conditions", "active_medications", "ckd_staging", "glycemic_control"]

    def get_data_access_scope(self) -> dict:
        return {
            "allowed_fields": ["meta", "labs", "active_conditions", "active_medications",
                               "ckd_staging", "glycemic_control", "clinical_flags"],
        }

    def execute_deterministic(self, twin_state: dict) -> AgentOutput:
        output = AgentOutput(self.name, self.version)
        labs = twin_state.get("labs", {})
        conditions = twin_state.get("active_conditions", [])
        medications = twin_state.get("active_medications", [])
        ckd = twin_state.get("ckd_staging", {})
        glycemic = twin_state.get("glycemic_control", {})
        flags = twin_state.get("clinical_flags", [])

        # --- Integrated CKD + Diabetes Assessment ---
        ckd_stage = ckd.get("stage", "Unknown")
        hba1c_class = glycemic.get("classification", "Unknown")
        egfr_val = labs.get("egfr", {}).get("latest_value")
        hba1c_val = labs.get("hba1c", {}).get("latest_value")

        # Combined risk assessment
        risk_level = "low"
        risk_factors = []

        if ckd_stage in ("G4", "G5"):
            risk_level = "critical"
            risk_factors.append(f"Advanced CKD ({ckd_stage})")
        elif ckd_stage in ("G3a", "G3b"):
            risk_level = "high"
            risk_factors.append(f"Moderate CKD ({ckd_stage})")

        if hba1c_class == "Poorly controlled diabetes":
            if risk_level != "critical":
                risk_level = "high"
            risk_factors.append(f"Poorly controlled diabetes (HbA1c {hba1c_val}%)")
        elif hba1c_class == "Diabetes":
            risk_factors.append(f"Diabetes (HbA1c {hba1c_val}%)")

        # Declining eGFR trend
        egfr_trend = labs.get("egfr", {}).get("trend")
        if egfr_trend == "falling":
            risk_factors.append("Declining eGFR trend")
            if risk_level == "low":
                risk_level = "moderate"

        # Albuminuria
        uacr_val = labs.get("uacr", {}).get("latest_value")
        if uacr_val is not None and uacr_val >= 300:
            risk_factors.append(f"Severe albuminuria (UACR {uacr_val})")
            if risk_level in ("low", "moderate"):
                risk_level = "high"
        elif uacr_val is not None and uacr_val >= 30:
            risk_factors.append(f"Moderate albuminuria (UACR {uacr_val})")

        output.add_finding(
            category="integrated_risk_assessment",
            description=f"Overall risk level: {risk_level.upper()} — {'; '.join(risk_factors) if risk_factors else 'No major risk factors identified'}",
            severity=risk_level,
            evidence={"risk_level": risk_level, "risk_factors": risk_factors},
        )

        # --- Clinical pattern recognition ---
        # Cardiorenal metabolic syndrome pattern
        has_diabetes = any("diabetes" in c.get("display", "").lower() for c in conditions)
        has_ckd = any("kidney" in c.get("display", "").lower() or "renal" in c.get("display", "").lower() for c in conditions)
        has_hypertension = any("hypertension" in c.get("display", "").lower() for c in conditions)

        if has_diabetes and has_ckd:
            output.add_finding(
                category="clinical_pattern",
                description="Diabetic kidney disease pattern: concurrent T2DM and CKD. KDIGO guidelines recommend integrated management.",
                severity="moderate",
                evidence={"pattern": "diabetic_kidney_disease"},
            )

        if has_diabetes and has_ckd and has_hypertension:
            output.add_finding(
                category="clinical_pattern",
                description="Cardiorenal-metabolic syndrome triad: diabetes + CKD + hypertension. High cardiovascular risk.",
                severity="high",
                evidence={"pattern": "cardiorenal_metabolic_syndrome"},
            )

        # --- Medication-condition coherence ---
        has_raas_blockade = any(
            any(kw in m.get("display", "").lower() for kw in ["lisinopril", "losartan", "enalapril", "valsartan", "ramipril", "irbesartan"])
            for m in medications
        )
        if has_diabetes and has_ckd and not has_raas_blockade:
            output.add_recommendation(
                recommendation="Consider RAAS blockade (ACEi/ARB) — standard of care for diabetic kidney disease with albuminuria",
                rationale="KDIGO 2024: ACEi/ARB recommended for diabetic CKD with albuminuria",
                priority="high",
                evidence_basis="guideline_based",
            )

        has_sglt2i = any(
            any(kw in m.get("display", "").lower() for kw in ["empagliflozin", "dapagliflozin", "canagliflozin"])
            for m in medications
        )
        if has_diabetes and has_ckd and not has_sglt2i and egfr_val is not None and egfr_val >= 20:
            output.add_recommendation(
                recommendation="Consider SGLT2 inhibitor — cardiorenal protective benefit in T2DM with CKD (eGFR ≥ 20)",
                rationale="CREDENCE, DAPA-CKD trials: SGLT2i reduces CKD progression and cardiovascular events",
                priority="high",
                evidence_basis="evidence_based",
            )

        # --- Escalation assessment ---
        critical_flags = [f for f in flags if f.get("severity") == "critical"]
        high_flags = [f for f in flags if f.get("severity") == "high"]

        needs_escalation = False
        escalation_reasons = []

        if critical_flags:
            needs_escalation = True
            escalation_reasons.extend([f.get("message", "") for f in critical_flags])

        if ckd_stage in ("G4", "G5"):
            needs_escalation = True
            escalation_reasons.append(f"Advanced CKD ({ckd_stage}) — nephrology involvement recommended")

        if hba1c_val is not None and hba1c_val > 10:
            needs_escalation = True
            escalation_reasons.append(f"HbA1c {hba1c_val}% — urgent glycemic management review needed")

        if egfr_trend == "falling" and egfr_val is not None and egfr_val < 45:
            needs_escalation = True
            escalation_reasons.append("Rapidly declining eGFR in advanced CKD — assess for reversible causes")

        output.add_finding(
            category="escalation_assessment",
            description=(
                f"Escalation {'REQUIRED' if needs_escalation else 'not required at this time'}. "
                f"{len(escalation_reasons)} escalation triggers identified."
            ),
            severity="critical" if needs_escalation else "info",
            evidence={"needs_escalation": needs_escalation, "reasons": escalation_reasons},
        )

        # --- Uncertainty documentation ---
        uncertainties = []
        if egfr_val is None:
            uncertainties.append("Renal function unknown — CKD staging and medication review incomplete")
        if hba1c_val is None:
            uncertainties.append("Glycemic control unknown — diabetes management assessment incomplete")
        if uacr_val is None:
            uncertainties.append("Albuminuria status unknown — cannot assess KDIGO risk category")
        if egfr_trend == "insufficient_data":
            uncertainties.append("Insufficient eGFR readings to determine trajectory")

        if uncertainties:
            output.add_finding(
                category="clinical_uncertainty",
                description=f"{len(uncertainties)} areas of uncertainty identified",
                severity="moderate",
                evidence={"uncertainties": uncertainties},
            )

        # Confidence
        known_count = sum(1 for v in [egfr_val, hba1c_val, uacr_val] if v is not None)
        output.confidence_score = known_count / 3.0

        return output
