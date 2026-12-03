"""
Healthcare Digital Twin — Clinician Dashboard (Streamlit UI).
Complete 12-section interactive dashboard for T2DM + CKD clinical decision support.

Usage:
  streamlit run src/dashboard.py

Sections:
  1. Patient Overview           7. Agent Pipeline Results
  2. Digital Twin State         8. Scenario Simulation
  3. Lab Trends & Charts        9. Trust & Safety
  4. CKD Staging Detail        10. Clinical Documentation
  5. Medication Safety         11. Benchmark Results
  6. Clinical Alerts           12. System Architecture
"""

import json
import sys
import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

try:
    import streamlit as st
except ImportError:
    print("Streamlit not installed. Run: pip install streamlit --break-system-packages")
    sys.exit(1)

# Streamlit Cloud stores credentials in st.secrets. Copy them into environment
# variables before src.* imports read config/settings.py.
import os
try:
    for _key in ("SUPABASE_URL", "SUPABASE_KEY"):
        if _key in st.secrets and not os.getenv(_key):
            os.environ[_key] = str(st.secrets[_key])
except Exception:
    pass

from src.clinical_rules import (
    classify_ckd_stage,
    classify_hba1c,
    compute_trend,
    check_egfr_alerts,
    check_albuminuria_alerts,
    check_medication_renal_safety,
    check_data_staleness,
    generate_all_clinical_flags,
)
from src.safety_guardrails import (
    apply_safety_envelope,
    check_grounding,
    check_data_completeness,
    check_red_flags,
    compute_confidence_score,
)

# --- Directories ---
SNAPSHOT_DIR = PROJECT_ROOT / "data" / "twin_snapshots"
DATA_DIR = PROJECT_ROOT / "data"

# --- Page config ---
st.set_page_config(
    page_title="Healthcare Digital Twin Dashboard",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- CSS ---
st.markdown("""
<style>
.metric-card {
    background: linear-gradient(135deg, #667eea11, #764ba211);
    border-radius: 10px;
    padding: 15px;
    border-left: 4px solid #667eea;
}
.severity-critical { color: #dc3545; font-weight: bold; }
.severity-high { color: #fd7e14; font-weight: bold; }
.severity-moderate { color: #ffc107; }
.section-divider { margin: 30px 0; border-top: 2px solid #eee; }
</style>
""", unsafe_allow_html=True)

st.title("🏥 Healthcare Digital Twin Dashboard")
st.caption("T2DM + CKD Clinical Decision Support — Trustworthy AI Multi-Agent Platform")


# ======================================================================
# DATA LOADING
# ======================================================================

from src.twin_builder import SupabaseClient, TwinBuilder


def _load_snapshot_twins() -> list[dict]:
    twins = []
    if SNAPSHOT_DIR.exists():
        for f in sorted(SNAPSHOT_DIR.glob("twin_*.json")):
            with open(f) as fh:
                twins.append(json.load(fh))
    return twins


@st.cache_data(ttl=600, show_spinner="Loading patient data...")
def load_twins_with_source() -> tuple[list[dict], str]:
    """Build twins from live Supabase when credentials are set; otherwise use snapshot files."""
    client = SupabaseClient()
    if client.available:
        try:
            builder = TwinBuilder(client)
            rows = client.query("patients", {"select": "fhir_id"})
            twins = [builder.build_from_supabase(r["fhir_id"]) for r in rows]
            if twins:
                return twins, f"live Supabase ({len(twins)} patients)"
        except Exception as exc:
            return _load_snapshot_twins(), f"snapshot files (Supabase error: {exc})"
    return _load_snapshot_twins(), "snapshot files (Supabase not configured)"


def save_signoff(client: SupabaseClient, payload: dict) -> None:
    """Insert one clinician sign-off row through the Supabase REST API."""
    import urllib.request
    req = urllib.request.Request(
        f"{client.url}/rest/v1/clinician_signoffs",
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "apikey": client.key,
            "Authorization": f"Bearer {client.key}",
            "Content-Type": "application/json",
            "Prefer": "return=minimal",
        },
    )
    with urllib.request.urlopen(req):
        pass

@st.cache_data
def load_cohort_summary() -> dict | None:
    path = SNAPSHOT_DIR / "cohort_summary.json"
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return None

@st.cache_data
def load_pipeline_result() -> dict | None:
    path = DATA_DIR / "pipeline_result.json"
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return None

@st.cache_data
def load_benchmark_report() -> dict | None:
    path = DATA_DIR / "benchmark_report.json"
    if path.exists():
        with open(path) as f:
            return json.load(f)
    return None

def load_scenario_library():
    try:
        from src.scenarios.scenario_library import SCENARIO_LIBRARY
        return SCENARIO_LIBRARY
    except ImportError:
        return []

twins, data_source = load_twins_with_source()
st.caption(f"Data source: {data_source}")
summary = load_cohort_summary()
pipeline = load_pipeline_result()
benchmark = load_benchmark_report()

if not twins:
    st.warning("No twin snapshots found. Run the pipeline first: `python scripts/run_pipeline.py --mode twins-only`")
    st.stop()

# ======================================================================
# SIDEBAR
# ======================================================================
st.sidebar.header("🧑‍⚕️ Patient Selection")
patient_options = {
    f"{t['meta']['patient_name']} ({t['meta']['patient_fhir_id'][:8]})": i
    for i, t in enumerate(twins)
}
selected = st.sidebar.selectbox("Select Patient", list(patient_options.keys()))
twin = twins[patient_options[selected]]

# Cohort sidebar
if summary:
    st.sidebar.markdown("---")
    st.sidebar.subheader("📊 Cohort Overview")
    st.sidebar.metric("Total Patients", summary.get("cohort_size", 0))
    st.sidebar.metric("Total Flags", summary.get("total_flags", 0))
    critical_count = len([
        f for f in summary.get("critical_and_high_flags", [])
        if f.get("severity") == "critical"
    ])
    high_count = len([
        f for f in summary.get("critical_and_high_flags", [])
        if f.get("severity") == "high"
    ])
    col_s1, col_s2 = st.sidebar.columns(2)
    col_s1.metric("🔴 Critical", critical_count)
    col_s2.metric("🟠 High", high_count)

# Navigation
st.sidebar.markdown("---")
st.sidebar.subheader("📑 Sections")
sections = [
    "1. Patient Overview",
    "2. Digital Twin State",
    "3. Lab Trends & Charts",
    "4. CKD Staging Detail",
    "5. Medication Safety",
    "6. Clinical Alerts",
    "7. Agent Pipeline Results",
    "8. Scenario Simulation",
    "9. Trust & Safety",
    "10. Clinical Documentation",
    "11. Benchmark Results",
    "12. System Architecture",
]
selected_sections = st.sidebar.multiselect(
    "Show sections:",
    sections,
    default=sections,
)

st.sidebar.markdown("---")
st.sidebar.info(
    "⚕️ **For clinician review only.** This dashboard does NOT constitute "
    "a diagnosis or treatment recommendation."
)


# ======================================================================
# SECTION 1: PATIENT OVERVIEW
# ======================================================================
if "1. Patient Overview" in selected_sections:
    st.markdown("---")
    st.header("1️⃣ Patient Overview")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.subheader("Demographics")
        st.write(f"**Name:** {twin['meta']['patient_name']}")
        st.write(f"**Date of Birth:** {twin['meta']['birth_date']}")
        st.write(f"**Gender:** {twin['meta']['gender']}")
        st.write(f"**FHIR ID:** `{twin['meta']['patient_fhir_id']}`")
        built_at = twin.get("meta", {}).get("built_at", "N/A")
        st.write(f"**Twin Built:** {built_at}")

    with col2:
        st.subheader("CKD Status")
        stage = twin["ckd_staging"]
        egfr = twin["labs"].get("egfr", {})
        stage_colors = {
            "G1": "🟢", "G2": "🟢", "G3a": "🟡", "G3b": "🟠", "G4": "🔴", "G5": "🔴"
        }
        color = stage_colors.get(stage.get("stage", ""), "⚪")
        st.write(f"{color} **Stage {stage.get('stage', '?')}** — {stage.get('label', '')}")
        if egfr.get("latest_value") is not None:
            st.metric(
                "Latest eGFR",
                f"{egfr['latest_value']:.1f} mL/min/1.73m²",
                delta=f"Trend: {egfr.get('trend', '?')}"
            )

    with col3:
        st.subheader("Glycemic Control")
        gc = twin["glycemic_control"]
        hba1c = twin["labs"].get("hba1c", {})
        alert = "⚠️ " if gc.get("alert") else "✅ "
        st.write(f"{alert}**{gc.get('classification', 'Unknown')}**")
        if hba1c.get("latest_value") is not None:
            st.metric(
                "Latest HbA1c",
                f"{hba1c['latest_value']:.1f}%",
                delta=f"Trend: {hba1c.get('trend', '?')}"
            )

    # Quick flag summary
    flags = twin.get("clinical_flags", [])
    if flags:
        severity_counts = {}
        for f in flags:
            sev = f.get("severity", "info")
            severity_counts[sev] = severity_counts.get(sev, 0) + 1
        flag_cols = st.columns(len(severity_counts))
        for i, (sev, count) in enumerate(sorted(severity_counts.items())):
            icon = {"critical": "🔴", "high": "🟠", "moderate": "🟡", "warning": "⚪"}.get(sev, "ℹ️")
            flag_cols[i].metric(f"{icon} {sev.title()}", count)
    else:
        st.success("✅ No clinical flags for this patient.")


# ======================================================================
# SECTION 2: DIGITAL TWIN STATE
# ======================================================================
if "2. Digital Twin State" in selected_sections:
    st.markdown("---")
    st.header("2️⃣ Digital Twin State")

    col_cond, col_med = st.columns(2)
    with col_cond:
        st.subheader("📋 Active Conditions")
        conditions = twin.get("active_conditions", [])
        if conditions:
            for cond in conditions:
                st.write(
                    f"• **{cond['display']}** (SNOMED: `{cond['code']}`) — "
                    f"onset: {cond.get('onset_date', 'N/A')}"
                )
        else:
            st.info("No active conditions recorded.")

    with col_med:
        st.subheader("💊 Active Medications")
        meds = twin.get("active_medications", [])
        if meds:
            for med in meds:
                st.write(
                    f"• **{med['display']}** (RxNorm: `{med['code']}`) — "
                    f"since: {med.get('authored_on', 'N/A')}"
                )
        else:
            st.info("No active medications recorded.")

    # Raw twin state viewer
    with st.expander("🔍 View Raw Twin State JSON"):
        st.json(twin)


# ======================================================================
# SECTION 3: LAB TRENDS & CHARTS
# ======================================================================
if "3. Lab Trends & Charts" in selected_sections:
    st.markdown("---")
    st.header("3️⃣ Lab Trends & Charts")

    # Key labs
    st.subheader("Key Lab Values")
    lab_cols = st.columns(4)
    key_labs = [
        ("eGFR", "egfr", "mL/min/1.73m²"),
        ("HbA1c", "hba1c", "%"),
        ("UACR", "uacr", "mg/g"),
        ("Creatinine", "serum_creatinine", "mg/dL"),
    ]
    for i, (label, key, unit) in enumerate(key_labs):
        lab = twin["labs"].get(key, {})
        with lab_cols[i]:
            val = lab.get("latest_value")
            if val is not None:
                st.metric(label, f"{val:.1f} {unit}", delta=lab.get("trend", ""))
                st.caption(
                    f"Date: {lab.get('latest_date', 'N/A')} | "
                    f"Readings: {lab.get('total_readings', 0)}"
                )
            else:
                st.metric(label, "N/A")

    # Vitals
    st.subheader("Vitals")
    bp_cols = st.columns(4)
    vitals = [
        ("Systolic BP", "systolic_bp", "mmHg"),
        ("Diastolic BP", "diastolic_bp", "mmHg"),
        ("Glucose", "glucose", "mg/dL"),
        ("BMI", "bmi", "kg/m²"),
    ]
    for i, (label, key, unit) in enumerate(vitals):
        lab = twin["labs"].get(key, {})
        with bp_cols[i]:
            val = lab.get("latest_value")
            if val is not None:
                st.metric(label, f"{val:.1f} {unit}", delta=lab.get("trend", ""))
            else:
                st.metric(label, "N/A")

    # Lab summary table
    st.subheader("All Lab Summary")
    lab_rows = []
    for lab_key, lab_data in twin.get("labs", {}).items():
        if isinstance(lab_data, dict) and "latest_value" in lab_data:
            lab_rows.append({
                "Lab": lab_key.replace("_", " ").title(),
                "Latest Value": lab_data.get("latest_value"),
                "Unit": lab_data.get("latest_unit", ""),
                "Date": lab_data.get("latest_date", "N/A"),
                "Previous": lab_data.get("previous_value"),
                "Trend": lab_data.get("trend", ""),
                "Total Readings": lab_data.get("total_readings", 0),
            })
    if lab_rows:
        st.dataframe(lab_rows, use_container_width=True)


# ======================================================================
# SECTION 4: CKD STAGING DETAIL
# ======================================================================
if "4. CKD Staging Detail" in selected_sections:
    st.markdown("---")
    st.header("4️⃣ CKD Staging Detail")

    stage = twin["ckd_staging"]
    egfr_data = twin["labs"].get("egfr", {})
    uacr_data = twin["labs"].get("uacr", {})

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Current CKD Classification")
        stage_name = stage.get("stage", "Unknown")
        stage_label = stage.get("label", "")
        stage_colors_bg = {
            "G1": "#28a745", "G2": "#28a745",
            "G3a": "#ffc107", "G3b": "#fd7e14",
            "G4": "#dc3545", "G5": "#dc3545",
        }
        bg = stage_colors_bg.get(stage_name, "#6c757d")
        st.markdown(
            f'<div style="background:{bg}; color:white; padding:20px; border-radius:10px; '
            f'text-align:center; font-size:24px;">'
            f'<b>CKD Stage {stage_name}</b><br>'
            f'<span style="font-size:16px;">{stage_label}</span></div>',
            unsafe_allow_html=True,
        )

        # KDIGO stage reference table
        st.markdown("#### KDIGO GFR Categories")
        kdigo_data = [
            {"Stage": "G1", "GFR Range": "≥90", "Description": "Normal or high"},
            {"Stage": "G2", "GFR Range": "60–89", "Description": "Mildly decreased"},
            {"Stage": "G3a", "GFR Range": "45–59", "Description": "Mildly to moderately decreased"},
            {"Stage": "G3b", "GFR Range": "30–44", "Description": "Moderately to severely decreased"},
            {"Stage": "G4", "GFR Range": "15–29", "Description": "Severely decreased"},
            {"Stage": "G5", "GFR Range": "<15", "Description": "Kidney failure"},
        ]
        st.dataframe(kdigo_data, use_container_width=True, hide_index=True)

    with col2:
        st.subheader("Kidney Function Markers")
        if egfr_data.get("latest_value") is not None:
            st.metric(
                "eGFR",
                f"{egfr_data['latest_value']:.1f} mL/min/1.73m²",
                delta=f"Trend: {egfr_data.get('trend', 'N/A')}",
            )
            st.caption(f"Last measured: {egfr_data.get('latest_date', 'N/A')}")
            if egfr_data.get("previous_value") is not None:
                st.write(f"Previous: {egfr_data['previous_value']:.1f}")

        if uacr_data.get("latest_value") is not None:
            uacr_val = uacr_data["latest_value"]
            alb_cat = (
                "Normal (<30)" if uacr_val < 30
                else "Moderately increased (30–300)" if uacr_val < 300
                else "Severely increased (>300)"
            )
            st.metric("UACR", f"{uacr_val:.1f} mg/g")
            st.write(f"**Albuminuria category:** {alb_cat}")

        # eGFR alerts
        if egfr_data.get("latest_value") is not None:
            alerts = check_egfr_alerts(
                egfr_data["latest_value"],
                egfr_data.get("trend", "stable")
            )
            if alerts:
                st.warning("⚠️ eGFR Alerts:")
                for a in alerts:
                    st.write(f"  - [{a.get('severity', '').upper()}] {a.get('message', '')}")


# ======================================================================
# SECTION 5: MEDICATION SAFETY
# ======================================================================
if "5. Medication Safety" in selected_sections:
    st.markdown("---")
    st.header("5️⃣ Medication Safety Review")

    meds = twin.get("active_medications", [])
    egfr_val = twin["labs"].get("egfr", {}).get("latest_value")

    if not meds:
        st.info("No active medications to review.")
    elif egfr_val is None:
        st.warning("Cannot perform medication safety review: eGFR not available.")
    else:
        st.write(f"Reviewing **{len(meds)}** medications against eGFR = **{egfr_val:.1f}** mL/min/1.73m²")

        safety_flags = check_medication_renal_safety(meds, egfr_val)

        if safety_flags:
            st.error(f"⚠️ **{len(safety_flags)} medication safety flag(s) detected**")
            for flag in safety_flags:
                sev = flag.get("severity", "warning")
                icon = {"critical": "🔴", "high": "🟠", "moderate": "🟡"}.get(sev, "⚪")
                with st.expander(
                    f"{icon} {flag.get('drug', 'Unknown')} — {flag.get('flag', '')}",
                    expanded=(sev in ("critical", "high"))
                ):
                    st.write(f"**Drug:** {flag.get('drug', '')}")
                    st.write(f"**Rule:** {flag.get('rule', '')}")
                    st.write(f"**Severity:** {sev.upper()}")
                    st.write(f"**Action:** {flag.get('flag', '')}")
        else:
            st.success("✅ All medications pass renal safety checks at current eGFR.")

        # Medication table
        st.subheader("Medication List")
        med_rows = []
        for med in meds:
            is_flagged = any(
                f.get("drug", "").lower() in med.get("display", "").lower()
                for f in safety_flags
            )
            med_rows.append({
                "Medication": med.get("display", "Unknown"),
                "RxNorm Code": med.get("code", ""),
                "Since": med.get("authored_on", "N/A"),
                "Renal Safety": "⚠️ FLAGGED" if is_flagged else "✅ OK",
            })
        st.dataframe(med_rows, use_container_width=True, hide_index=True)

        # Renal dosing reference
        with st.expander("📖 Renal Dosing Reference Guide"):
            st.markdown("""
            | Drug Class | eGFR Threshold | Action |
            |:-----------|:---------------|:-------|
            | Metformin | < 30 | **Contraindicated** |
            | Metformin | 30–45 | Dose reduction / review |
            | SGLT2 inhibitors | < 20 | Do not initiate |
            | NSAIDs | < 60 | Avoid if possible |
            | ACE/ARB | < 30 | Specialist review |

            *Based on KDIGO 2024 and ADA 2024 guidelines.*
            """)


# ======================================================================
# SECTION 6: CLINICAL ALERTS
# ======================================================================
if "6. Clinical Alerts" in selected_sections:
    st.markdown("---")
    st.header("6️⃣ Clinical Alerts & Flags")

    flags = twin.get("clinical_flags", [])

    if flags:
        # Summary by severity
        sev_order = ["critical", "high", "moderate", "warning", "info"]
        sev_counts = {}
        for f in flags:
            s = f.get("severity", "info")
            sev_counts[s] = sev_counts.get(s, 0) + 1

        flag_summary_cols = st.columns(len(sev_order))
        for i, s in enumerate(sev_order):
            icon = {"critical": "🔴", "high": "🟠", "moderate": "🟡", "warning": "⚪", "info": "ℹ️"}[s]
            flag_summary_cols[i].metric(f"{icon} {s.title()}", sev_counts.get(s, 0))

        st.markdown("---")

        # Filter
        filter_sev = st.multiselect(
            "Filter by severity:",
            sev_order,
            default=[s for s in sev_order if sev_counts.get(s, 0) > 0],
        )

        for flag in flags:
            sev = flag.get("severity", "info")
            if sev not in filter_sev:
                continue
            icon = {"critical": "🔴", "high": "🟠", "moderate": "🟡", "warning": "⚪"}.get(sev, "ℹ️")
            with st.expander(
                f"{icon} [{sev.upper()}] {flag.get('message', flag.get('type', 'Flag'))[:120]}",
                expanded=(sev in ("critical", "high"))
            ):
                st.write(f"**Message:** {flag.get('message', '')}")
                st.write(f"**Type:** {flag.get('type', 'N/A')}")
                st.write(f"**Severity:** {sev.upper()}")
                if flag.get("drug"):
                    st.write(f"**Drug:** {flag['drug']}")
                    st.write(f"**Rule:** {flag.get('rule', '')}")
                if flag.get("flag"):
                    st.write(f"**Recommended Action:** {flag['flag']}")
    else:
        st.success("✅ No clinical flags for this patient.")


# ======================================================================
# SECTION 7: AGENT PIPELINE RESULTS
# ======================================================================
if "7. Agent Pipeline Results" in selected_sections:
    st.markdown("---")
    st.header("7️⃣ Multi-Agent Pipeline Results")
    st.caption(
        "Deterministic rule-based agents with no LLM calls. This view shows the stored "
        "pipeline run from data/pipeline_result.json, so near-zero timings are expected."
    )

    if pipeline is None:
        st.info("No pipeline results found. Run: `python scripts/run_pipeline.py`")
    else:
        # Pipeline metadata
        col_p1, col_p2, col_p3, col_p4 = st.columns(4)
        col_p1.metric("Pipeline Version", pipeline.get("pipeline_version", "N/A"))
        col_p2.metric("Duration", f"{pipeline.get('duration_seconds', 0):.1f}s")
        errors = pipeline.get("errors", [])
        col_p3.metric("Errors", len(errors))
        agent_outputs = pipeline.get("agent_outputs", {})
        col_p4.metric("Agents Executed", len(agent_outputs))

        if errors:
            st.error("Pipeline errors:")
            for e in errors:
                st.write(f"  - {e}")

        # Agent-by-agent results
        agent_names = {
            "patient_data": "👤 Patient Data Agent",
            "clinical_monitoring": "📡 Clinical Monitoring Agent",
            "medication_safety": "💊 Medication Safety Agent",
            "clinical_reasoning": "🧠 Clinical Reasoning Agent",
            "clinical_evidence": "📚 Evidence Agent",
            "simulation": "🔮 Simulation Agent",
            "trust_safety": "🛡️ Trust & Safety Agent",
            "documentation": "📝 Documentation Agent",
        }

        for agent_key, display_name in agent_names.items():
            output = agent_outputs.get(agent_key)
            if output is None:
                st.warning(f"{display_name}: Not executed")
                continue

            with st.expander(f"{display_name}", expanded=False):
                if isinstance(output, dict):
                    status = output.get("status", "unknown")
                    st.write(f"**Status:** {status}")
                    if output.get("confidence"):
                        st.write(f"**Confidence:** {output['confidence']}")
                    if output.get("summary"):
                        st.write(f"**Summary:** {output['summary']}")
                    # Show data/findings
                    data = output.get("data") or output.get("findings") or output.get("result")
                    if data:
                        st.json(data)
                    elif output:
                        st.json(output)
                else:
                    st.write(str(output))

        # Pipeline summary
        ps = pipeline.get("summary")
        if ps:
            with st.expander("📋 Pipeline Summary"):
                if isinstance(ps, dict):
                    st.json(ps)
                else:
                    st.write(str(ps))


# ======================================================================
# SECTION 8: SCENARIO SIMULATION
# ======================================================================
if "8. Scenario Simulation" in selected_sections:
    st.markdown("---")
    st.header("8️⃣ Clinical Scenario Simulation")

    scenarios = load_scenario_library()

    if not scenarios:
        st.info("No scenarios loaded. Check `src/scenarios/scenario_library.py`.")
    else:
        st.write(f"**{len(scenarios)} clinical scenarios** available across multiple categories.")

        # Group by category
        categories = {}
        for sc in scenarios:
            cat = sc.get("category", "other")
            categories.setdefault(cat, []).append(sc)

        cat_names = {
            "ckd_progression": "🔬 CKD Progression",
            "glycemic_management": "🩸 Glycemic Management",
            "medication_safety": "💊 Medication Safety",
            "acute_events": "🚨 Acute Events",
            "multimorbidity": "🔗 Multimorbidity",
        }

        # Category tabs
        cat_tabs = st.tabs([
            cat_names.get(c, c.replace("_", " ").title())
            for c in categories.keys()
        ])

        for tab, (cat_key, cat_scenarios) in zip(cat_tabs, categories.items()):
            with tab:
                for sc in cat_scenarios:
                    with st.expander(f"**{sc['id']}** — {sc['name']}"):
                        st.write(f"**Description:** {sc['description']}")
                        st.write(f"**Clinical Context:** {sc.get('clinical_context', 'N/A')}")

                        # Events
                        st.markdown("**Events:**")
                        for ev in sc.get("events", []):
                            params = ev.get("parameters", {})
                            st.write(f"  - `{ev['event_type']}`: {json.dumps(params)}")

                        # Expected outcomes
                        outcomes = sc.get("expected_outcomes", {})
                        if outcomes:
                            st.markdown("**Expected Outcomes:**")
                            for k, v in outcomes.items():
                                if isinstance(v, list):
                                    st.write(f"  - **{k}:** {', '.join(str(x) for x in v)}")
                                else:
                                    st.write(f"  - **{k}:** {v}")

                        # Evaluation rubric
                        rubric = sc.get("evaluation_rubric", {})
                        if rubric:
                            st.markdown("**Evaluation Rubric:**")
                            rubric_rows = []
                            for r_key, r_val in rubric.items():
                                rubric_rows.append({
                                    "Criterion": r_key.replace("_", " ").title(),
                                    "Weight": f"{r_val.get('weight', 0):.0%}",
                                    "Description": r_val.get("description", ""),
                                })
                            st.dataframe(rubric_rows, use_container_width=True, hide_index=True)

                        # Teaching points
                        points = sc.get("teaching_points", [])
                        if points:
                            st.markdown("**Teaching Points:**")
                            for pt in points:
                                st.write(f"  📌 {pt}")

        # Scenario simulation runner
        st.markdown("---")
        st.subheader("🎮 Run Scenario Simulation")
        selected_scenario = st.selectbox(
            "Select scenario to simulate:",
            [f"{sc['id']} — {sc['name']}" for sc in scenarios],
        )
        if st.button("▶️ Run Simulation", type="primary"):
            sc_id = selected_scenario.split(" — ")[0]
            sc = next((s for s in scenarios if s["id"] == sc_id), None)
            if sc:
                try:
                    from src.scenarios.scenario_runner import ScenarioRunner
                    runner = ScenarioRunner()
                    result = runner.run_scenario(sc, twin)
                    st.success(f"Scenario **{sc_id}** completed.")
                    st.json(result)
                except Exception as e:
                    st.error(f"Simulation error: {e}")


# ======================================================================
# SECTION 9: TRUST & SAFETY
# ======================================================================
if "9. Trust & Safety" in selected_sections:
    st.markdown("---")
    st.header("9️⃣ Trust & Safety Validation")

    # Safety envelope: apply_safety_envelope returns the twin with a
    # "safety_envelope" key. Pass a shallow copy so the loaded twin is not mutated.
    st.subheader("🛡️ Safety Envelope")
    try:
        envelope = apply_safety_envelope(dict(twin)).get("safety_envelope", {})
        escalation = envelope.get("red_flag_check", {}).get("escalation_required", False)
        st.write(f"**Escalation required:** {'🔴 YES' if escalation else '🟢 No'}")
        st.write(f"**Safety version:** {envelope.get('safety_version', 'N/A')}")
        if escalation:
            st.warning(envelope.get("escalation_disclaimer", ""))
    except Exception as e:
        st.warning(f"Could not compute safety envelope: {e}")

    col_t1, col_t2 = st.columns(2)

    # Confidence score
    with col_t1:
        st.subheader("📊 Confidence Score")
        try:
            confidence = compute_confidence_score(twin)
            score = confidence.get("overall_score", 0)
            # Score gauge
            score_color = "🟢" if score >= 0.8 else "🟡" if score >= 0.6 else "🔴"
            st.write(f"{score_color} **Overall: {score:.1%}**")

            components = confidence.get("components", {})
            if components:
                for comp_name, comp_val in components.items():
                    if isinstance(comp_val, (int, float)):
                        st.write(f"  - {comp_name.replace('_', ' ').title()}: {comp_val:.1%}")
        except Exception as e:
            st.warning(f"Could not compute confidence: {e}")

    # Data completeness
    with col_t2:
        st.subheader("📋 Data Completeness")
        try:
            completeness = check_data_completeness(twin)
            # check_data_completeness checks 3 critical + 3 important labs
            critical_missing = completeness.get("critical_missing", [])
            important_missing = completeness.get("important_missing", [])
            total_checked = 6
            present_count = total_checked - len(critical_missing) - len(important_missing)
            pct = completeness.get("score", 0.0)
            st.progress(pct, text=f"{present_count}/{total_checked} key labs present ({pct:.0%})")
            if critical_missing:
                st.error(f"Critical missing: {', '.join(critical_missing)}")
            if important_missing:
                st.warning(f"Important missing: {', '.join(important_missing)}")
        except Exception as e:
            st.warning(f"Could not check completeness: {e}")

    # Red flags
    st.subheader("🚨 Red Flag Detection")
    try:
        # check_red_flags returns a dict; the individual flags live under "flags"
        red_flags = check_red_flags(twin).get("flags", [])
        if red_flags:
            for rf in red_flags:
                label = rf.get("message") or rf.get("trigger", "Red flag")
                st.error(f"🔴 {label} → {rf.get('action', '')}")
        else:
            st.success("✅ No red flags detected.")
    except Exception as e:
        st.warning(f"Could not check red flags: {e}")

    # Grounding check
    st.subheader("🔗 Data Grounding")
    # check_grounding expects the full twin dict (it reads twin["labs"] and
    # twin["provenance"] itself), not the provenance list.
    try:
        grounding = check_grounding(twin)
        st.write(f"**Grounded labs:** {len(grounding.get('grounded', []))}")
        st.write(f"**Ungrounded labs:** {len(grounding.get('ungrounded', []))}")
        st.write(f"**Grounding score:** {grounding.get('score', 0.0):.0%}")
    except Exception as e:
        st.warning(f"Could not check grounding: {e}")


# ======================================================================
# SECTION 10: CLINICAL DOCUMENTATION
# ======================================================================
if "10. Clinical Documentation" in selected_sections:
    st.markdown("---")
    st.header("🔟 Clinical Documentation")

    if pipeline and pipeline.get("agent_outputs", {}).get("documentation"):
        doc_output = pipeline["agent_outputs"]["documentation"]
        if isinstance(doc_output, dict):
            # Progress note
            progress_note = doc_output.get("data", {}).get("progress_note") or doc_output.get("progress_note")
            if progress_note:
                st.subheader("📝 Progress Note")
                if isinstance(progress_note, dict):
                    for section, content in progress_note.items():
                        st.markdown(f"**{section.replace('_', ' ').title()}**")
                        if isinstance(content, list):
                            for item in content:
                                st.write(f"  - {item}")
                        else:
                            st.write(str(content))
                else:
                    st.write(str(progress_note))

            # Clinical summary
            clinical_summary = doc_output.get("data", {}).get("clinical_summary") or doc_output.get("clinical_summary")
            if clinical_summary:
                st.subheader("📋 Clinical Summary")
                if isinstance(clinical_summary, dict):
                    for section, content in clinical_summary.items():
                        st.markdown(f"**{section.replace('_', ' ').title()}**")
                        st.write(str(content))
                else:
                    st.write(str(clinical_summary))

            # Full documentation output
            with st.expander("🔍 Full Documentation Agent Output"):
                st.json(doc_output)
        else:
            st.write(str(doc_output))
    else:
        st.info("No documentation output available. Run the full pipeline first.")

    # Manual documentation note
    st.subheader("📝 Add Clinical Note")
    note_text = st.text_area(
        "Enter clinical note:",
        placeholder="Document clinical observations, decisions, or follow-up plans...",
        height=150,
    )
    if note_text:
        st.info(
            "In a production system, this note would be saved to the patient record. "
            "Current implementation is display-only."
        )


# ======================================================================
# CLINICIAN SIGN-OFF (human-in-the-loop; saved to Supabase)
# ======================================================================
if "10. Clinical Documentation" in selected_sections:
    st.subheader("✍️ Clinician Sign-off")
    st.caption(
        "Human review of this patient's digital twin and AI outputs. Saved to the "
        "clinician_signoffs table when Supabase is configured."
    )
    with st.form("clinician_signoff_form", clear_on_submit=True):
        reviewer_name = st.text_input("Reviewer name")
        reviewer_role = st.text_input("Role / credentials (e.g. MBBS, Consultant Nephrologist)")
        decision = st.selectbox(
            "Decision",
            ["approved", "approved_with_changes", "needs_review", "rejected"],
        )
        comments = st.text_area("Comments", height=100)
        submitted = st.form_submit_button("Save sign-off")

    if submitted:
        if not reviewer_name.strip():
            st.error("Reviewer name is required.")
        else:
            client = SupabaseClient()
            if not client.available:
                st.warning("Supabase is not configured, so this sign-off was not saved.")
            else:
                payload = {
                    "patient_fhir_id": twin["meta"]["patient_fhir_id"],
                    "reviewer_name": reviewer_name.strip(),
                    "reviewer_role": reviewer_role.strip() or None,
                    "decision": decision,
                    "comments": comments.strip() or None,
                    "twin_snapshot_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                }
                try:
                    save_signoff(client, payload)
                    st.success("Sign-off saved.")
                except Exception as exc:
                    st.error(f"Could not save sign-off: {exc}")


# ======================================================================
# SECTION 11: BENCHMARK RESULTS
# ======================================================================
if "11. Benchmark Results" in selected_sections:
    st.markdown("---")
    st.header("1️⃣1️⃣ Benchmark & Evaluation Results")

    if benchmark is None:
        st.info("No benchmark report found. Run: `python -c \"...\"` (see benchmark_runner.py)")
    else:
        report = benchmark.get("benchmark_report", benchmark)

        # Overall score
        total = report.get("total_cases", 0)
        passed = report.get("passed", 0)
        failed = report.get("failed", 0)
        pass_rate = report.get("pass_rate", 0)

        col_b1, col_b2, col_b3, col_b4 = st.columns(4)
        col_b1.metric("Total Tests", total)
        col_b2.metric("Passed", passed)
        col_b3.metric("Failed", failed)
        pass_pct = f"{pass_rate:.0%}" if isinstance(pass_rate, float) else str(pass_rate)
        col_b4.metric("Pass Rate", pass_pct)

        # Pass rate indicator
        if pass_rate == 1.0:
            st.success("🏆 **100% Pass Rate** — All benchmark tests passing!")
        elif pass_rate >= 0.9:
            st.warning(f"⚠️ Pass rate: {pass_pct}")
        else:
            st.error(f"🔴 Pass rate: {pass_pct}")

        # Category breakdown
        categories = report.get("categories", {})
        if isinstance(categories, dict):
            st.subheader("Category Breakdown")
            cat_rows = []
            for cat_name, cat_data in categories.items():
                if isinstance(cat_data, dict):
                    cat_rows.append({
                        "Category": cat_name.replace("_", " ").title(),
                        "Total": cat_data.get("total", 0),
                        "Passed": cat_data.get("passed", 0),
                        "Failed": cat_data.get("failed", 0),
                        "Pass Rate": f"{cat_data.get('pass_rate', 0):.0%}",
                    })
            if cat_rows:
                st.dataframe(cat_rows, use_container_width=True, hide_index=True)

            # Detailed results per category
            for cat_name, cat_data in categories.items():
                if not isinstance(cat_data, dict):
                    continue
                cases = cat_data.get("cases", [])
                if cases:
                    with st.expander(f"📋 {cat_name.replace('_', ' ').title()} — Details"):
                        for case in cases:
                            status = "✅" if case.get("pass") else "❌"
                            st.write(
                                f"{status} **{case.get('id', '?')}** — "
                                f"{case.get('name', 'Unnamed')} "
                                f"({case.get('elapsed_ms', 0):.1f}ms)"
                            )

        # Detailed individual results
        detailed = benchmark.get("detailed_results", [])
        if detailed:
            with st.expander("🔍 All Detailed Test Results"):
                st.json(detailed)


# ======================================================================
# SECTION 12: SYSTEM ARCHITECTURE
# ======================================================================
if "12. System Architecture" in selected_sections:
    st.markdown("---")
    st.header("1️⃣2️⃣ System Architecture")

    st.subheader("Platform Overview")
    st.markdown("""
    **Trustworthy Healthcare Digital Twin & Multi-Agent Clinical Intelligence Platform**

    This platform combines digital twin technology with a multi-agent AI system
    for T2DM and CKD clinical decision support. All clinical reasoning is
    deterministic and rule-based, with optional LLM enhancement.
    """)

    # Architecture diagram (text-based)
    st.subheader("🏗️ System Architecture")
    st.code("""
    ┌─────────────────────────────────────────────────────────────────┐
    │                    CLINICIAN DASHBOARD (Streamlit)              │
    │  Patient Overview │ Lab Trends │ Alerts │ Scenarios │ Trust    │
    └────────────────────────────┬────────────────────────────────────┘
                                 │
    ┌────────────────────────────▼────────────────────────────────────┐
    │                    FastAPI REST SERVICE                         │
    │  /twin/{id}  │  /flags/{id}  │  /pipeline/{id}  │  /scenarios │
    └────────────────────────────┬────────────────────────────────────┘
                                 │
    ┌────────────────────────────▼────────────────────────────────────┐
    │               AGENT ORCHESTRATOR (5-Layer Pipeline)             │
    │                                                                 │
    │  Layer 1: Data Collection                                       │
    │    ├── Patient Data Agent                                       │
    │    └── Clinical Monitoring Agent                                │
    │                                                                 │
    │  Layer 2: Clinical Analysis                                     │
    │    ├── Medication Safety Agent                                   │
    │    ├── Clinical Reasoning Agent                                  │
    │    └── Evidence Agent                                            │
    │                                                                 │
    │  Layer 3: Simulation                                            │
    │    └── Digital Twin Simulation Agent                             │
    │                                                                 │
    │  Layer 4: Validation                                            │
    │    └── Trust & Safety Agent                                     │
    │                                                                 │
    │  Layer 5: Documentation                                         │
    │    └── Documentation Agent                                      │
    └────────────────────────────┬────────────────────────────────────┘
                                 │
    ┌────────────────────────────▼────────────────────────────────────┐
    │                CLINICAL RULES ENGINE                            │
    │  CKD Staging │ HbA1c │ Trends │ Alerts │ Medication Safety     │
    ├────────────────────────────────────────────────────────────────-─┤
    │                SAFETY GUARDRAILS                                │
    │  Confidence │ Grounding │ Completeness │ Red Flags │ Envelope  │
    └────────────────────────────┬────────────────────────────────────┘
                                 │
    ┌────────────────────────────▼────────────────────────────────────┐
    │               DIGITAL TWIN STATE BUILDER                        │
    │  FHIR R4 Resources → Structured Twin JSON → Snapshots          │
    └────────────────────────────┬────────────────────────────────────┘
                                 │
    ┌────────────────────────────▼────────────────────────────────────┐
    │                  DATA LAYER                                     │
    │  Supabase (PostgreSQL)  │  FHIR R4 Bundles  │  Synthea Data   │
    │  patients │ observations │ conditions │ medications             │
    └─────────────────────────────────────────────────────────────────┘
    """, language=None)

    # Component details
    st.subheader("📦 Component Summary")

    components = [
        {
            "Component": "Data Ingestion Pipeline",
            "File": "src/ingest.py",
            "Description": "FHIR R4 bundle parser and Supabase loader",
            "Status": "✅ Complete",
        },
        {
            "Component": "Digital Twin Builder",
            "File": "src/twin_builder.py",
            "Description": "Builds structured twin state from patient data",
            "Status": "✅ Complete",
        },
        {
            "Component": "Clinical Rules Engine",
            "File": "src/clinical_rules.py",
            "Description": "Deterministic CKD staging, HbA1c, trends, alerts, med safety",
            "Status": "✅ Complete",
        },
        {
            "Component": "Safety Guardrails",
            "File": "src/safety_guardrails.py",
            "Description": "Confidence scoring, grounding, red flags, safety envelope",
            "Status": "✅ Complete",
        },
        {
            "Component": "Agent Orchestrator",
            "File": "src/agents/orchestrator.py",
            "Description": "5-layer pipeline coordinating 8 specialized agents",
            "Status": "✅ Complete",
        },
        {
            "Component": "FastAPI Service",
            "File": "src/api.py",
            "Description": "REST API with 5 endpoints",
            "Status": "✅ Complete",
        },
        {
            "Component": "Scenario Library",
            "File": "src/scenarios/scenario_library.py",
            "Description": "22 clinical scenarios across 5 categories",
            "Status": "✅ Complete",
        },
        {
            "Component": "Benchmark Runner",
            "File": "src/evaluation/benchmark_runner.py",
            "Description": "42 golden test cases, 6 categories, 100% pass rate",
            "Status": "✅ Complete",
        },
        {
            "Component": "Clinician Dashboard",
            "File": "src/dashboard.py",
            "Description": "12-section Streamlit interactive dashboard",
            "Status": "✅ Complete",
        },
    ]
    st.dataframe(components, use_container_width=True, hide_index=True)

    # Technology stack
    st.subheader("🔧 Technology Stack")
    tech_cols = st.columns(3)
    with tech_cols[0]:
        st.markdown("**Backend**")
        st.write("- Python 3.11+")
        st.write("- FastAPI")
        st.write("- Supabase (PostgreSQL)")
    with tech_cols[1]:
        st.markdown("**Frontend**")
        st.write("- Streamlit")
        st.write("- Interactive widgets")
        st.write("- Real-time data display")
    with tech_cols[2]:
        st.markdown("**Clinical Standards**")
        st.write("- FHIR R4")
        st.write("- LOINC / SNOMED CT / RxNorm")
        st.write("- KDIGO 2024 / ADA 2024")

    # Data statistics
    st.subheader("📊 Data Statistics")
    data_stats = [
        {"Metric": "Patients in Database", "Value": "10"},
        {"Metric": "Total Observations", "Value": "16,865"},
        {"Metric": "Active Conditions", "Value": "182"},
        {"Metric": "Active Medications", "Value": "516"},
        {"Metric": "Clinical Scenarios", "Value": "22"},
        {"Metric": "Golden Test Cases", "Value": "42"},
        {"Metric": "Benchmark Pass Rate", "Value": "100%"},
        {"Metric": "AI Agents", "Value": "8"},
    ]
    st.dataframe(data_stats, use_container_width=True, hide_index=True)


# ======================================================================
# FOOTER
# ======================================================================
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #888; padding: 20px;">
    <p><b>Healthcare Digital Twin Platform</b> — T2DM + CKD Clinical Decision Support</p>
    <p>Trustworthy AI Multi-Agent System | FHIR R4 Compliant | KDIGO 2024 & ADA 2024 Guidelines</p>
    <p><i>⚕️ For clinician review only. Not a diagnostic or treatment tool.</i></p>
</div>
""", unsafe_allow_html=True)
