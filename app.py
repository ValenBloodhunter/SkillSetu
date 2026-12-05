"""
SkillSetu - Main Streamlit Application Entrypoint

Unified AI Career & Livelihood Guidance Platform connecting:
- Student Career Studio (Profile, Skill Check, Live Jobs, Adaptive Roadmap, Mock Interview)
- Livelihood & Schemes Hub (Profile, Live Opportunities, Live myScheme + RAG, Multilingual Voice)
"""

from __future__ import annotations

import streamlit as st

from core.llm import is_llm_available
from features.livelihood import create_livelihood_profile
from features.livelihood_ui import render_livelihood_ui
from features.student import create_student_profile
from features.voice import is_voice_available
from ui.components import bridge_logo_svg
from ui.student_ui import render_student_ui
from ui.theme import inject_theme


# ============================================================
# PAGE CONFIG & THEME
# ============================================================

st.set_page_config(
    page_title="SkillSetu — Career & Livelihood Guidance",
    page_icon="🌉",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_theme()


# ============================================================
# SESSION STATE DEFAULTS
# ============================================================

DEFAULTS = {
    "persona": "Student",
    "profile": None,
    "skill_state": {},
    "assessment_done": False,
    "roadmap_data": None,
    "updated_roadmap_data": None,
    "job_results": None,
    "interview_question": None,
    "interview_feedback": None,
    "interview_history": [],
    "interview_counter": 0,
}

for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value


def _load_student_demo() -> None:
    st.session_state.persona = "Student"
    st.session_state.profile = create_student_profile(
        name="Priya Reddy",
        location="Hyderabad",
        education="B.Tech Computer Science",
        skills=["Python", "Excel"],
        target_role="Data Analyst",
        experience="Fresher",
        work_preference="Any",
        language="English",
    )
    st.session_state.skill_state = {}
    st.session_state.assessment_done = False
    st.session_state.roadmap_data = None
    st.session_state.updated_roadmap_data = None
    st.session_state.job_results = None
    st.session_state.interview_question = None
    st.session_state.interview_feedback = None
    st.session_state.interview_history = []


def _load_livelihood_demo() -> None:
    st.session_state.persona = "Livelihood Worker"
    st.session_state["livelihood_profile"] = create_livelihood_profile(
        name="Ravi Kumar",
        location="Guntur",
        skills=["Driving", "Farming", "Smartphone"],
        education="12th Pass",
        occupation="Farmer",
        target_role="Driver",
        experience="1-3 years",
        work_preference="local",
        language="Telugu",
        age=28,
        gender="Male",
        state="Andhra Pradesh",
        residence="Rural",
        caste="OBC",
        disability="No",
        minority="No",
        is_student=False,
        employment_status="Self-Employed/ Entrepreneur",
        marital_status="Married",
        is_bpl=True,
        is_economic_distress=False,
        annual_family_income=120000,
    )
    st.session_state.pop("livelihood_jobs", None)
    st.session_state.pop("livelihood_scheme_result", None)
    st.session_state.pop("livelihood_voice_result", None)


# ============================================================
# UNIFIED SIDEBAR RAIL
# ============================================================

with st.sidebar:
    st.markdown(
        '<div class="ss-sidebar-brand">'
        f"{bridge_logo_svg(30)}"
        '<div class="ss-sidebar-title">SkillSetu</div>'
        "</div>"
        '<p class="ss-sidebar-tagline">From where you are to where you can go.</p>',
        unsafe_allow_html=True,
    )

    persona_options = ["Student", "Livelihood Worker"]
    current_idx = persona_options.index(st.session_state.persona) if st.session_state.persona in persona_options else 0
    selected_persona = st.radio(
        "Choose experience",
        persona_options,
        index=current_idx,
    )
    if selected_persona != st.session_state.persona:
        st.session_state.persona = selected_persona
        st.rerun()

    st.divider()

    st.markdown("**Quick demo profiles**")
    st.caption("Try the full experience in one click.")
    d1, d2 = st.columns(2)
    with d1:
        if st.button("Student demo", use_container_width=True):
            _load_student_demo()
            st.rerun()
    with d2:
        if st.button("Worker demo", use_container_width=True):
            _load_livelihood_demo()
            st.rerun()

    st.divider()

    llm_ok = is_llm_available()
    voice_ok = is_voice_available()

    st.markdown("**System status**")
    st.markdown(
        '<div class="ss-status-item"><span>Gemini AI</span>'
        f'<span class="ss-status-pill {"ss-pill-ok" if llm_ok else "ss-pill-local"}">'
        f'{"Connected" if llm_ok else "Local fallback"}</span></div>'
        '<div class="ss-status-item"><span>Sarvam Voice</span>'
        f'<span class="ss-status-pill {"ss-pill-ok" if voice_ok else "ss-pill-local"}">'
        f'{"Connected" if voice_ok else "Text mode"}</span></div>'
        '<div class="ss-status-item"><span>Matching & Roadmap</span>'
        '<span class="ss-status-pill ss-pill-ok">Active</span></div>',
        unsafe_allow_html=True,
    )


# ============================================================
# MAIN VIEW ROUTING
# ============================================================

if st.session_state.persona == "Livelihood Worker":
    render_livelihood_ui()
else:
    render_student_ui()
