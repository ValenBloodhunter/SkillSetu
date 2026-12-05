"""
SkillSetu - Livelihood Worker UI

Unified visual design with the Student Career Studio:
1. My Profile (all Indian states & UTs, validation, pre-filled editing)
2. Live Opportunities (shared matching engine, target-role separation, filters)
3. Government Schemes (live myScheme + Profile-Fit + ChromaDB RAG, structured details)
4. Voice & Text Assistant (Sarvam AI audio pipeline + instant multilingual text fallback)
"""

from __future__ import annotations

import html
from typing import Any, Dict, List

import streamlit as st

from core.roles import normalize_text, title_matches_role
from features.livelihood import (
    INDIAN_STATES_AND_UTS,
    create_livelihood_profile,
    get_livelihood_opportunities,
    get_livelihood_schemes,
    get_livelihood_summary,
)
from features.voice import (
    is_voice_available,
    process_text_turn,
    process_voice_turn,
)
from ui.components import (
    build_chips_html,
    build_coach_box_html,
    build_job_header_html,
    build_scheme_header_html,
    render_empty_state,
    render_hero,
    render_metric_grid,
)


def _split_skills(value: Any) -> List[str]:
    if not value:
        return []
    return [skill.strip() for skill in str(value).split(",") if skill.strip()]


def _get_profile_value(profile: Any, key: str, default: Any = "") -> Any:
    if profile is None:
        return default
    if isinstance(profile, dict):
        return profile.get(key, default)
    return getattr(profile, key, default)


def _get_score(item: Dict[str, Any]) -> float:
    try:
        return float(item.get("score", 0))
    except Exception:
        return 0.0


def _is_target_role_job(item: Dict[str, Any], target_role: str) -> bool:
    """Classify direct target-role jobs strictly by job title."""
    title = item.get("opportunity", {}).get("title", "")
    return title_matches_role(title, target_role)


def _filter_jobs(
    jobs: List[Dict[str, Any]],
    keyword: str = "",
    minimum_score: int = 0,
    work_mode: str = "All",
) -> List[Dict[str, Any]]:
    norm_kw = normalize_text(keyword)
    filtered: List[Dict[str, Any]] = []

    for item in jobs:
        opportunity = item.get("opportunity", {})
        if _get_score(item) < minimum_score:
            continue

        if work_mode == "Remote" and not opportunity.get("remote", False):
            continue
        if work_mode == "On-site" and opportunity.get("remote", False):
            continue

        if norm_kw:
            searchable = normalize_text(
                " ".join(
                    [
                        opportunity.get("title", ""),
                        opportunity.get("company", ""),
                        opportunity.get("location", ""),
                        " ".join(opportunity.get("tags", []) or []),
                    ]
                )
            )
            if norm_kw not in searchable:
                continue

        filtered.append(item)

    return filtered


def _livelihood_progress_steps() -> List[tuple[str, str]]:
    has_profile = bool(st.session_state.get("livelihood_profile"))
    has_jobs = bool(st.session_state.get("livelihood_jobs"))
    has_schemes = bool(st.session_state.get("livelihood_scheme_result"))
    has_voice = bool(st.session_state.get("livelihood_voice_result"))

    flags = [
        ("Profile", has_profile),
        ("Opportunities", has_jobs),
        ("Gov. Schemes", has_schemes),
        ("Voice / Chat", has_voice),
    ]
    steps: List[tuple[str, str]] = []
    marked_active = False
    for label, done in flags:
        if done:
            steps.append((label, "done"))
        elif not marked_active:
            steps.append((label, "active"))
            marked_active = True
        else:
            steps.append((label, "pending"))
    return steps


def _render_job_card(item: Dict[str, Any]) -> None:
    opportunity = item.get("opportunity", {})
    with st.container(border=True):
        st.markdown(
            build_job_header_html(
                title=opportunity.get("title", "Opportunity"),
                company=opportunity.get("company", "Company not specified"),
                location=opportunity.get("location", "Location not specified"),
                remote=bool(opportunity.get("remote", False)),
                score=_get_score(item),
                matched_skills=item.get("matched_skills", []),
                missing_skills=item.get("missing_skills", []),
            ),
            unsafe_allow_html=True,
        )

        reasons = item.get("reasons", [])
        if reasons:
            with st.expander("Why this score"):
                for reason in reasons:
                    st.write(f"- {reason}")

        description = opportunity.get("description", "")
        if description:
            with st.expander("Job description"):
                st.write(description[:1800])

        url = opportunity.get("url", "")
        if url:
            st.link_button("Open live listing", url)

        source = opportunity.get("source", "Live API")
        fetched_at = opportunity.get("fetched_at", "")
        st.caption(f"Source: {source}" + (f" | Updated {fetched_at}" if fetched_at else ""))


def _render_scheme_card(item: Dict[str, Any], index: int, detailed: bool = True) -> None:
    with st.container(border=True):
        st.markdown(
            build_scheme_header_html(
                index=index,
                name=item.get("scheme_name", "Government Scheme"),
                fit_score=int(item.get("fit_score", 0)),
                fit_label=item.get("fit_label", "Possible fit"),
                combined_score=int(item.get("combined_score", item.get("fit_score", 0))),
                state=item.get("state", ""),
            ),
            unsafe_allow_html=True,
        )

        description = item.get("description") or item.get("text", "")
        if description:
            st.write(description[:950] if detailed else description[:420])

        if detailed:
            benefits = item.get("benefits", "")
            eligibility = item.get("eligibility_signals", "")
            application = item.get("application_info", "")

            if benefits or eligibility or application:
                with st.expander("Scheme details (benefits, eligibility, how to apply)"):
                    if benefits:
                        st.markdown("**Benefits**")
                        st.write(benefits)
                    if eligibility:
                        st.markdown("**Eligibility signals**")
                        st.write(eligibility)
                    if application:
                        st.markdown("**Application process**")
                        st.write(application)

            reasons = item.get("fit_reasons", [])
            if reasons:
                st.markdown("**Why this may fit your profile**")
                for reason in reasons:
                    st.write(f"- {reason}")

            warnings = item.get("fit_warnings", [])
            if warnings:
                with st.expander("Items to verify before applying"):
                    for warning in warnings:
                        st.write(f"- {warning}")

        url = item.get("url", "")
        if url:
            st.link_button("Verify on official myScheme page", url)

        source = item.get("source", "myScheme")
        fetched_at = item.get("fetched_at", "")
        st.caption(f"Source: {source}" + (f" | Fetched {fetched_at}" if fetched_at else ""))


def render_livelihood_ui() -> None:
    profile = st.session_state.get("livelihood_profile")
    subtitle = (
        f"Supporting {profile.name} in {profile.location}, {profile.state} ({profile.language})."
        if profile
        else "Discover matched work opportunities, live myScheme government schemes, and Telugu, Hindi, or English voice guidance."
    )

    render_hero(
        title="Livelihood & Schemes Hub",
        subtitle=subtitle,
        persona_label="Livelihood Journey",
        steps=_livelihood_progress_steps(),
    )

    tab_profile, tab_jobs, tab_schemes, tab_voice = st.tabs(
        [
            "My Profile",
            "Opportunities",
            "Government Schemes",
            "Voice & Assistant",
        ]
    )

    # ============================================================
    # TAB 1: PROFILE
    # ============================================================
    with tab_profile:
        existing = st.session_state.get("livelihood_profile")
        col_form, col_preview = st.columns([3, 2], gap="large")

        with col_form:
            st.subheader("Build your livelihood profile")
            st.caption("Used across live opportunity ranking, myScheme discovery, and regional-language guidance.")

            with st.form("livelihood_profile_form"):
                c1, c2 = st.columns(2)
                with c1:
                    name = st.text_input("Full name", value=_get_profile_value(existing, "name", ""), placeholder="e.g. Ravi Kumar")
                with c2:
                    location = st.text_input("City / District", value=_get_profile_value(existing, "location", ""), placeholder="e.g. Guntur")

                c3, c4, c5 = st.columns(3)
                existing_state = _get_profile_value(existing, "state", "Andhra Pradesh")
                state_idx = INDIAN_STATES_AND_UTS.index(existing_state) if existing_state in INDIAN_STATES_AND_UTS else 0
                with c3:
                    state = st.selectbox("State / UT", INDIAN_STATES_AND_UTS, index=state_idx)
                with c4:
                    age = st.number_input("Age", min_value=14, max_value=100, value=int(_get_profile_value(existing, "age", 25)))
                gender_opts = ["Male", "Female", "Transgender"]
                ex_gender = _get_profile_value(existing, "gender", "Male")
                gender_idx = gender_opts.index(ex_gender) if ex_gender in gender_opts else 0
                with c5:
                    gender = st.selectbox("Gender", gender_opts, index=gender_idx)

                c6, c7, c8 = st.columns(3)
                res_opts = ["Rural", "Urban"]
                ex_res = _get_profile_value(existing, "residence", "Rural")
                with c6:
                    residence = st.selectbox("Residence", res_opts, index=res_opts.index(ex_res) if ex_res in res_opts else 0)
                with c7:
                    education = st.text_input("Education", value=_get_profile_value(existing, "education", ""), placeholder="e.g. 12th Pass")
                lang_opts = ["Telugu", "English", "Hindi"]
                ex_lang = _get_profile_value(existing, "language", "Telugu")
                with c8:
                    language = st.selectbox("Preferred language", lang_opts, index=lang_opts.index(ex_lang) if ex_lang in lang_opts else 0)

                c9, c10 = st.columns(2)
                with c9:
                    occupation = st.text_input("Current occupation", value=_get_profile_value(existing, "occupation", ""), placeholder="e.g. Farmer")
                with c10:
                    target_role = st.text_input("Target work / role", value=_get_profile_value(existing, "target_role", ""), placeholder="e.g. Driver")

                skills_val = ", ".join(_get_profile_value(existing, "skills", []) or [])
                skills_text = st.text_input(
                    "Skills (comma-separated)",
                    value=skills_val,
                    placeholder="e.g. Driving, Farming, Smartphone",
                )

                c11, c12 = st.columns(2)
                exp_opts = ["Fresher", "0-1 years", "1-3 years", "3-5 years", "5+ years"]
                ex_exp = _get_profile_value(existing, "experience", "Fresher")
                with c11:
                    experience = st.selectbox("Experience", exp_opts, index=exp_opts.index(ex_exp) if ex_exp in exp_opts else 0)
                pref_opts = ["local", "remote", "any"]
                ex_pref = normalize_text(_get_profile_value(existing, "work_preference", "local"))
                with c12:
                    work_preference = st.selectbox("Work preference", pref_opts, index=pref_opts.index(ex_pref) if ex_pref in pref_opts else 0)

                st.markdown("##### Government scheme profile (myScheme)")
                g1, g2 = st.columns(2)
                with g1:
                    caste_opts = ["General", "OBC", "SC", "ST", "PVTG", "DNT"]
                    ex_caste = _get_profile_value(existing, "caste", "General")
                    caste = st.selectbox("Social category", caste_opts, index=caste_opts.index(ex_caste) if ex_caste in caste_opts else 0)
                    disability = st.selectbox("Person with disability?", ["No", "Yes"], index=1 if _get_profile_value(existing, "disability", "No") == "Yes" else 0)
                    minority = st.selectbox("Minority community?", ["No", "Yes"], index=1 if _get_profile_value(existing, "minority", "No") == "Yes" else 0)

                with g2:
                    emp_opts = ["Unemployed", "Employed", "Self-Employed/ Entrepreneur", "Daily Wage Worker"]
                    ex_emp = _get_profile_value(existing, "employment_status", "Unemployed")
                    employment_status = st.selectbox("Employment status", emp_opts, index=emp_opts.index(ex_emp) if ex_emp in emp_opts else 0)
                    mar_opts = ["Never Married", "Married", "Widowed", "Divorced", "Separated"]
                    ex_mar = _get_profile_value(existing, "marital_status", "Never Married")
                    marital_status = st.selectbox("Marital status", mar_opts, index=mar_opts.index(ex_mar) if ex_mar in mar_opts else 0)
                    is_student = st.checkbox("Currently a student", value=bool(_get_profile_value(existing, "is_student", False)))

                b1, b2 = st.columns(2)
                with b1:
                    is_bpl = st.checkbox("BPL / Below Poverty Line", value=bool(_get_profile_value(existing, "is_bpl", False)))
                with b2:
                    is_economic_distress = st.checkbox("Economic distress", value=bool(_get_profile_value(existing, "is_economic_distress", False)))

                inc1, inc2 = st.columns(2)
                with inc1:
                    annual_family_income = st.number_input(
                        "Annual family income (INR)",
                        min_value=0,
                        value=int(_get_profile_value(existing, "annual_family_income", 0)),
                        step=10000,
                    )
                with inc2:
                    annual_parent_income = st.number_input(
                        "Annual parent income (INR)",
                        min_value=0,
                        value=int(_get_profile_value(existing, "annual_parent_income", 0)),
                        step=10000,
                    )

                save_profile = st.form_submit_button("Save livelihood profile", type="primary")

            if save_profile:
                if not name.strip():
                    st.error("Enter your name before saving.")
                elif not location.strip():
                    st.error("Enter your city or district.")
                else:
                    st.session_state["livelihood_profile"] = create_livelihood_profile(
                        name=name,
                        location=location,
                        skills=_split_skills(skills_text),
                        education=education,
                        occupation=occupation,
                        target_role=target_role,
                        experience=experience,
                        work_preference=work_preference,
                        language=language,
                        age=int(age),
                        gender=gender,
                        state=state,
                        residence=residence,
                        caste=caste,
                        disability=disability,
                        minority=minority,
                        is_student=is_student,
                        employment_status=employment_status,
                        marital_status=marital_status,
                        is_bpl=is_bpl,
                        is_economic_distress=is_economic_distress,
                        annual_family_income=int(annual_family_income),
                        annual_parent_income=int(annual_parent_income),
                    )
                    st.session_state.pop("livelihood_jobs", None)
                    st.session_state.pop("livelihood_scheme_result", None)
                    st.success("Livelihood profile saved.")
                    st.rerun()

        with col_preview:
            st.subheader("Active snapshot")
            saved = st.session_state.get("livelihood_profile")
            if saved:
                summary = get_livelihood_summary(saved)
                chips = build_chips_html(saved.skills, variant="match")
                st.markdown(
                    '<div class="ss-card">'
                    f'<div class="ss-card-title">{html.escape(summary["name"])}</div>'
                    f'<div class="ss-card-meta">{html.escape(summary["location"])}, {html.escape(summary["state"])} ({html.escape(summary["residence"])})</div>'
                    '<div style="margin-top:0.85rem;font-size:0.88rem;line-height:1.65;">'
                    f'<div><strong>Occupation:</strong> {html.escape(summary["occupation"])}</div>'
                    f'<div><strong>Target role:</strong> {html.escape(summary["target_role"])}</div>'
                    f'<div><strong>Employment:</strong> {html.escape(summary["employment_status"])}</div>'
                    f'<div><strong>Language:</strong> {html.escape(summary["language"])}</div>'
                    f'<div><strong>Category / BPL:</strong> {html.escape(summary["caste"])} / {"BPL" if summary["is_bpl"] else "Non-BPL"}</div>'
                    "</div>"
                    f"{chips}"
                    "</div>",
                    unsafe_allow_html=True,
                )
            else:
                render_empty_state(
                    "No livelihood profile saved yet",
                    "Save your details or click Load Worker Demo in the sidebar to test opportunities, schemes, and voice guidance.",
                )

    # ============================================================
    # TAB 2: OPPORTUNITIES
    # ============================================================
    with tab_jobs:
        st.subheader("Live work opportunities")
        profile = st.session_state.get("livelihood_profile")
        if not profile:
            render_empty_state(
                "Save your livelihood profile first",
                "SkillSetu ranks live opportunities using your skills, target role, and work preference.",
            )
        else:
            target_role = profile.target_role
            h1, h2 = st.columns([3, 1])
            with h1:
                st.caption(
                    f"Target work: **{target_role or 'Open to opportunities'}** | "
                    "Ranked via SkillSetu's shared matching engine with strict title validation."
                )
            with h2:
                if st.button("Search live opportunities", type="primary", use_container_width=True):
                    with st.spinner("Fetching live opportunities..."):
                        st.session_state["livelihood_jobs"] = get_livelihood_opportunities(profile, limit=30)

            jobs = st.session_state.get("livelihood_jobs")
            if jobs is None:
                render_empty_state(
                    "Ready to search live opportunities",
                    "Click Search live opportunities to pull the latest live feed.",
                )
            elif not jobs:
                render_empty_state(
                    "No live opportunities returned",
                    "The external feed did not return listings right now. Try again shortly.",
                )
            else:
                target_jobs = [item for item in jobs if _is_target_role_job(item, target_role)]
                other_jobs = [item for item in jobs if not _is_target_role_job(item, target_role)]

                f1, f2, f3 = st.columns([2, 1, 1])
                with f1:
                    job_kw = st.text_input("Filter by keyword", key="liv_job_kw", placeholder="driver, python, technician...")
                with f2:
                    min_score = st.slider("Minimum match %", 0, 100, 0, 5, key="liv_job_min")
                with f3:
                    work_mode = st.selectbox("Work mode", ["All", "Remote", "On-site"], key="liv_job_mode")

                filtered_target = _filter_jobs(target_jobs, keyword=job_kw, minimum_score=min_score, work_mode=work_mode)
                filtered_other = _filter_jobs(other_jobs, keyword=job_kw, minimum_score=min_score, work_mode=work_mode)

                render_metric_grid(
                    [
                        ("Live jobs processed", len(jobs), "Arbeitnow feed"),
                        ("Target-role matches", len(filtered_target), target_role or "All roles"),
                        ("Other live jobs", len(filtered_other), "Exploratory"),
                    ]
                )

                st.markdown("#### Recommended for your target role")
                if filtered_target:
                    for item in filtered_target:
                        _render_job_card(item)
                else:
                    render_empty_state(
                        f"No direct '{target_role}' titles found in this batch",
                        "SkillSetu refuses to mislabel unrelated roles as direct target matches. Expand Other live opportunities below to explore.",
                    )

                if filtered_other:
                    with st.expander(f"Other live opportunities ({len(filtered_other)})"):
                        for item in filtered_other[:20]:
                            _render_job_card(item)

                loc_label = profile.location or profile.state or "local Indian"
                st.caption(
                    f"Note: The current MVP job feed is primarily European/remote and does not represent local {loc_label} vacancies. "
                    "An India-focused provider can be plugged into data/jobs.py."
                )

    # ============================================================
    # TAB 3: GOVERNMENT SCHEMES
    # ============================================================
    with tab_schemes:
        st.subheader("Live government scheme discovery")
        profile = st.session_state.get("livelihood_profile")
        if not profile:
            render_empty_state(
                "Save your livelihood profile first",
                "SkillSetu uses your demographic and livelihood profile to query myScheme live and rank relevant schemes with ChromaDB RAG.",
            )
        else:
            s1, s2 = st.columns([3, 1])
            with s1:
                st.caption("Queries official myScheme live, evaluates profile fit, and blends semantic ChromaDB RAG ranking.")
            with s2:
                if st.button("Find government schemes", type="primary", use_container_width=True):
                    with st.spinner("Searching live myScheme portal..."):
                        st.session_state["livelihood_scheme_result"] = get_livelihood_schemes(profile, limit=5)

            result = st.session_state.get("livelihood_scheme_result")
            if not result:
                render_empty_state(
                    "Ready to search official myScheme",
                    "Click Find government schemes to fetch live schemes tailored to your saved profile.",
                )
            else:
                error = result.get("error", "")
                live_schemes = result.get("schemes", [])
                recommended = result.get("retrieved", [])
                all_ranked = result.get("all_ranked", [])
                indexed_chunks = result.get("indexed_chunks", 0)
                method = result.get("ranking_method", "").replace("_plus_", " + ").replace("_", " ").title()

                if error:
                    st.warning(error)

                render_metric_grid(
                    [
                        ("Live schemes fetched", len(live_schemes), "From myScheme"),
                        ("Top recommended", len(recommended), method or "Profile fit"),
                        ("RAG chunks indexed", indexed_chunks, "ChromaDB index"),
                    ]
                )

                st.info(
                    "Profile fit scores indicate relevance only — never guaranteed legal eligibility. "
                    "Always verify final criteria and apply via the official myScheme link."
                )

                scheme_kw = normalize_text(
                    st.text_input("Filter schemes", key="liv_scheme_kw", placeholder="farmer, training, financial assistance...")
                )

                def _matches_kw(item: Dict[str, Any]) -> bool:
                    if not scheme_kw:
                        return True
                    hay = normalize_text(f"{item.get('scheme_name', '')} {item.get('text', '')} {item.get('category', '')}")
                    return scheme_kw in hay

                rec_display = [item for item in recommended if _matches_kw(item)]
                all_display = [item for item in all_ranked if _matches_kw(item)]

                if rec_display:
                    st.markdown("#### Recommended for your profile")
                    for idx, item in enumerate(rec_display, start=1):
                        _render_scheme_card(item, idx, detailed=True)
                elif recommended:
                    st.info("No recommended schemes match your filter text.")

                if all_ranked:
                    with st.expander(f"View all live schemes ({len(all_display)})"):
                        for idx, item in enumerate(all_display, start=1):
                            _render_scheme_card(item, idx, detailed=False)

    # ============================================================
    # TAB 4: VOICE & TEXT ASSISTANT
    # ============================================================
    with tab_voice:
        st.subheader("Multilingual voice and chat assistant")
        profile = st.session_state.get("livelihood_profile")
        if not profile:
            render_empty_state(
                "Save your livelihood profile first",
                "The assistant answers questions grounded in your saved profile, fetched jobs, and scheme results.",
            )
        else:
            preferred_language = profile.language or "Telugu"
            voice_ready = is_voice_available()

            st.caption(
                f"Preferred response language: **{preferred_language}** | "
                + (
                    "Sarvam AI voice pipeline active (STT, Translation, TTS)."
                    if voice_ready
                    else "SARVAM_API_KEY not configured — text chat mode is active below."
                )
            )

            col_audio, col_text = st.columns(2, gap="large")

            with col_audio:
                st.markdown("##### Speak your question")
                audio_value = st.audio_input("Record in Telugu, Hindi, or English")
                if audio_value is not None:
                    if st.button("Process voice question", type="primary"):
                        try:
                            with st.spinner("Transcribing and generating voice reply..."):
                                st.session_state["livelihood_voice_result"] = process_voice_turn(
                                    audio_value.getvalue(),
                                    profile=profile,
                                    preferred_language=preferred_language,
                                    jobs=st.session_state.get("livelihood_jobs"),
                                    scheme_result=st.session_state.get("livelihood_scheme_result"),
                                )
                        except Exception as exc:
                            st.error(f"Voice processing failed: {exc}")

            with col_text:
                st.markdown("##### Or type a question")
                with st.form("livelihood_text_chat_form"):
                    typed_q = st.text_input(
                        "Ask about jobs, skills, or government schemes",
                        placeholder="e.g. Which government schemes fit my profile?",
                    )
                    ask_btn = st.form_submit_button("Ask SkillSetu", type="primary")

                if ask_btn and typed_q.strip():
                    with st.spinner("Preparing guidance..."):
                        st.session_state["livelihood_voice_result"] = process_text_turn(
                            typed_q.strip(),
                            profile=profile,
                            preferred_language=preferred_language,
                            jobs=st.session_state.get("livelihood_jobs"),
                            scheme_result=st.session_state.get("livelihood_scheme_result"),
                            synthesize_audio=voice_ready,
                        )

            voice_result = st.session_state.get("livelihood_voice_result")
            if voice_result:
                transcript = voice_result.get("transcript", "")
                response_text = voice_result.get("response_text", "")
                audio_response = voice_result.get("audio_bytes")

                if transcript:
                    st.markdown(f"**You asked:** {transcript}")
                if response_text:
                    st.markdown(
                        build_coach_box_html(f"SkillSetu ({preferred_language})", response_text),
                        unsafe_allow_html=True,
                    )
                if audio_response:
                    st.audio(audio_response, format="audio/wav")

    with st.expander("How SkillSetu works under the hood"):
        st.markdown(
            """
**One shared guidance core across Student and Livelihood experiences**

- **Opportunities:** `Profile -> Live Job API -> Shared Matching Engine -> Target-Role Validation`
- **Government Schemes:** `Livelihood Profile -> Live myScheme -> Profile-Fit Scoring -> ChromaDB RAG`
- **Multilingual Assistant:** `Audio/Text -> Sarvam STT -> Grounded Guidance (Gemini + Local Fallback) -> Translation -> Sarvam TTS`

SkillSetu keeps live sources visible and distinguishes profile relevance from verified official eligibility.
"""
        )
