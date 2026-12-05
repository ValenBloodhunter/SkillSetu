"""
SkillSetu - Student Career Experience UI

Clean, unified workspace for:
1. Profile (pre-filled editable form + summary)
2. Dynamic Skill Assessment (labeled 1-5 scale + visual progress bars)
3. Live Job Opportunities (Target-role vs Other split, filters, AI Match Explanation)
4. Adaptive Roadmap (Readiness score, milestones, AI Coach, Before/After Simulator)
5. Mock Interview (non-repeating questions, bank picker, feedback cards, session log)
"""

from __future__ import annotations

import html
from typing import Any, Dict, List

import streamlit as st

from core.llm import explain_job, is_llm_available
from core.roles import canonical_skill, get_supported_roles
from features.interview import (
    evaluate_student_answer,
    get_interview_question,
    get_role_question_bank,
)
from features.student import (
    SKILL_SCALE_LABELS,
    assess_skills,
    create_student_profile,
    get_assessment_summary,
    get_skill_assessment_questions,
    skill_level_label,
)
from features.student_jobs import (
    filter_student_jobs,
    get_student_job_results,
    split_target_role_jobs,
)
from features.student_roadmap import (
    generate_student_roadmap,
    get_roadmap_explanation,
    simulate_roadmap_progress,
)
from ui.components import (
    build_chips_html,
    build_coach_box_html,
    build_job_header_html,
    build_roadmap_step_html,
    build_skill_bar_html,
    render_empty_state,
    render_hero,
    render_metric_grid,
    score_badge_class,
)


def _student_progress_steps() -> List[tuple[str, str]]:
    has_profile = bool(st.session_state.get("profile"))
    has_assessment = bool(st.session_state.get("assessment_done"))
    has_jobs = bool(st.session_state.get("job_results"))
    has_roadmap = bool(st.session_state.get("roadmap_data"))
    has_interview = bool(st.session_state.get("interview_history"))

    flags = [
        ("Profile", has_profile),
        ("Skill Check", has_assessment),
        ("Live Jobs", has_jobs),
        ("Roadmap", has_roadmap),
        ("Interview", has_interview),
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


def _render_job_card(job: Dict[str, Any], key_prefix: str, index: int, profile: Dict[str, Any]) -> None:
    with st.container(border=True):
        st.markdown(
            build_job_header_html(
                title=job.get("title", "Untitled Role"),
                company=job.get("company", "Company not specified"),
                location=job.get("location", "Location not specified"),
                remote=bool(job.get("remote", False)),
                score=job.get("match_percentage", 0),
                matched_skills=job.get("matched_skills", []),
                missing_skills=job.get("missing_skills", []),
            ),
            unsafe_allow_html=True,
        )

        reasons = job.get("reasons", [])
        if reasons:
            with st.expander("Why this score"):
                for reason in reasons:
                    st.write(f"- {reason}")

        description = job.get("description", "")
        if description:
            with st.expander("Role description"):
                st.write(description[:1800])

        action_col1, action_col2 = st.columns([1, 1])
        explain_key = f"explain_{key_prefix}_{index}"
        with action_col1:
            if st.button("Explain fit", key=explain_key):
                with st.spinner("Preparing match breakdown..."):
                    st.session_state[f"job_explanation_{key_prefix}_{index}"] = explain_job(job, profile)

        with action_col2:
            url = job.get("url")
            if url:
                st.link_button("Open listing", url, use_container_width=True)

        explanation = st.session_state.get(f"job_explanation_{key_prefix}_{index}")
        if explanation:
            st.markdown(
                build_coach_box_html("Match breakdown", explanation),
                unsafe_allow_html=True,
            )

        source = job.get("source", "Arbeitnow Live API")
        fetched_at = job.get("fetched_at", "")
        st.caption(f"Source: {source}" + (f" | Updated {fetched_at}" if fetched_at else ""))


def render_student_ui() -> None:
    profile = st.session_state.get("profile")
    subtitle = (
        f"Targeting {profile['target_role']} from {profile['location']}."
        if profile
        else "Map your current skills, discover matched live openings, close gaps with an adaptive plan, and rehearse interviews."
    )

    render_hero(
        title="Student Career Studio",
        subtitle=subtitle,
        persona_label="Student Journey",
        steps=_student_progress_steps(),
    )

    profile_tab, assessment_tab, jobs_tab, roadmap_tab, interview_tab = st.tabs(
        [
            "Profile",
            "Skill Check",
            "Live Jobs",
            "Adaptive Roadmap",
            "Mock Interview",
        ]
    )

    # ============================================================
    # TAB 1: PROFILE
    # ============================================================
    with profile_tab:
        existing = st.session_state.get("profile") or {}
        col_form, col_preview = st.columns([3, 2], gap="large")

        with col_form:
            st.subheader("Your career profile")
            st.caption("SkillSetu tailors assessments, job matching, roadmaps, and mock interviews to these details.")

            supported_roles = get_supported_roles()
            existing_role = existing.get("target_role", "")
            role_choices = supported_roles + ["Custom role..."]
            if existing_role and existing_role in supported_roles:
                role_idx = supported_roles.index(existing_role)
                custom_default = ""
            elif existing_role:
                role_idx = len(supported_roles)
                custom_default = existing_role
            else:
                role_idx = 0
                custom_default = ""

            with st.form("student_profile_form"):
                c1, c2 = st.columns(2)
                with c1:
                    name = st.text_input("Full name", value=existing.get("name", ""), placeholder="e.g. Priya Sharma")
                with c2:
                    location = st.text_input("City / Location", value=existing.get("location", ""), placeholder="e.g. Hyderabad")

                c3, c4 = st.columns(2)
                with c3:
                    education = st.text_input("Education", value=existing.get("education", ""), placeholder="e.g. B.Tech Computer Science")
                with c4:
                    role_pick = st.selectbox("Target role", role_choices, index=role_idx)

                custom_role = st.text_input(
                    "Custom target role (if selected above)",
                    value=custom_default,
                    placeholder="e.g. Product Analyst",
                )

                existing_skills_str = ", ".join(canonical_skill(s) for s in existing.get("skills", []))
                skills_text = st.text_input(
                    "Current skills (comma-separated)",
                    value=existing_skills_str,
                    placeholder="e.g. Python, Excel, SQL",
                )

                c5, c6, c7 = st.columns(3)
                exp_opts = ["Fresher", "0-1 years", "1-3 years", "3+ years"]
                exp_idx = exp_opts.index(existing.get("experience")) if existing.get("experience") in exp_opts else 0
                with c5:
                    experience = st.selectbox("Experience", exp_opts, index=exp_idx)

                pref_opts = ["Any", "Remote", "Hybrid", "On-site"]
                pref_idx = pref_opts.index(existing.get("work_preference")) if existing.get("work_preference") in pref_opts else 0
                with c6:
                    work_preference = st.selectbox("Work mode", pref_opts, index=pref_idx)

                lang_opts = ["English", "Telugu", "Hindi"]
                lang_idx = lang_opts.index(existing.get("language")) if existing.get("language") in lang_opts else 0
                with c7:
                    language = st.selectbox("Language", lang_opts, index=lang_idx)

                submitted = st.form_submit_button("Save student profile", type="primary")

            if submitted:
                final_role = custom_role.strip() if role_pick == "Custom role..." else role_pick
                if not name.strip():
                    st.error("Enter your name before saving.")
                elif not location.strip():
                    st.error("Enter your city or location.")
                elif not final_role:
                    st.error("Choose or enter a target role.")
                else:
                    skills = [s.strip() for s in skills_text.split(",") if s.strip()]
                    st.session_state.profile = create_student_profile(
                        name=name,
                        location=location,
                        education=education,
                        skills=skills,
                        target_role=final_role,
                        experience=experience,
                        work_preference=work_preference,
                        language=language,
                    )
                    # Reset downstream results cleanly on profile change
                    st.session_state.skill_state = {}
                    st.session_state.assessment_done = False
                    st.session_state.roadmap_data = None
                    st.session_state.updated_roadmap_data = None
                    st.session_state.job_results = None
                    st.session_state.interview_question = None
                    st.session_state.interview_feedback = None
                    st.session_state.interview_history = []
                    st.success("Profile saved. Continue to Skill Check or Live Jobs.")
                    st.rerun()

        with col_preview:
            st.subheader("Active snapshot")
            active_profile = st.session_state.get("profile")
            if active_profile:
                chips = build_chips_html(
                    [canonical_skill(s) for s in active_profile.get("skills", [])],
                    variant="match",
                )
                st.markdown(
                    '<div class="ss-card">'
                    f'<div class="ss-card-title">{html.escape(active_profile["name"])}</div>'
                    f'<div class="ss-card-meta">{html.escape(active_profile["target_role"])} &mdash; {html.escape(active_profile["location"])}</div>'
                    '<div style="margin-top:0.85rem;font-size:0.88rem;line-height:1.65;">'
                    f'<div><strong>Education:</strong> {html.escape(active_profile["education"] or "Not specified")}</div>'
                    f'<div><strong>Experience:</strong> {html.escape(active_profile["experience"])}</div>'
                    f'<div><strong>Work mode:</strong> {html.escape(active_profile["work_preference"])}</div>'
                    f'<div><strong>Language:</strong> {html.escape(active_profile["language"])}</div>'
                    "</div>"
                    f'{chips or "<p style=color:#526273;font-size:0.85rem;margin-top:0.6rem;>No skills listed yet.</p>"}'
                    "</div>",
                    unsafe_allow_html=True,
                )
            else:
                render_empty_state(
                    "No profile saved yet",
                    "Fill out the form or click Load Student Demo in the sidebar to explore the full student workflow right away.",
                )

    # ============================================================
    # TAB 2: SKILL ASSESSMENT
    # ============================================================
    with assessment_tab:
        st.subheader("Dynamic skill check")
        if not st.session_state.get("profile"):
            render_empty_state(
                "Create a student profile first",
                "SkillSetu generates assessment questions directly from your target role and declared skills.",
            )
        else:
            profile = st.session_state.profile
            questions = get_skill_assessment_questions(profile)
            st.write(
                f"Rate your hands-on confidence for **{profile['target_role']}** "
                "from 1 (Unfamiliar) to 5 (Strong). Every required roadmap skill is covered."
            )

            existing_state = st.session_state.get("skill_state", {})
            declared_skills = set(profile.get("skills", []))
            responses: Dict[str, int] = {}

            with st.form("skill_assessment_form"):
                for q in questions:
                    skill_key = q["skill"]
                    display = q.get("display_skill", canonical_skill(skill_key))

                    # Smart default: existing assessed rating, else 3 if declared, else 2
                    if skill_key in existing_state:
                        default_rating = max(1, min(5, round(existing_state[skill_key] * 5)))
                    elif skill_key in declared_skills:
                        default_rating = 3
                    else:
                        default_rating = 2

                    st.markdown(f"**{display}** — {q['question']}")
                    responses[skill_key] = st.select_slider(
                        f"Confidence in {display}",
                        options=[1, 2, 3, 4, 5],
                        value=default_rating,
                        format_func=lambda v: SKILL_SCALE_LABELS[v],
                        key=f"assessment_slider_{q['id']}",
                        label_visibility="collapsed",
                    )

                calc_clicked = st.form_submit_button("Calculate skill profile", type="primary")

            if calc_clicked:
                st.session_state.skill_state = assess_skills(responses)
                st.session_state.assessment_done = True
                st.session_state.roadmap_data = generate_student_roadmap(
                    profile,
                    st.session_state.skill_state,
                )
                st.session_state.updated_roadmap_data = None
                st.success("Skill profile calculated and roadmap updated.")
                st.rerun()

            if st.session_state.get("assessment_done") and st.session_state.get("skill_state"):
                summary = get_assessment_summary(st.session_state.skill_state)
                roadmap_preview = st.session_state.get("roadmap_data") or {}
                readiness = roadmap_preview.get("readiness_percentage", 0)

                render_metric_grid(
                    [
                        ("Role readiness", f"{readiness}%", profile["target_role"]),
                        ("Skills checked", summary["skills_assessed"], "Aligned with roadmap"),
                        ("Average confidence", f"{round(summary['average_level'] * 100)}%", f"Top: {summary['strongest_skill']}"),
                        ("Primary focus", summary["focus_skill"] or "None", "Highest growth room"),
                    ]
                )

                bars = []
                for skill_key, score in sorted(
                    st.session_state.skill_state.items(),
                    key=lambda kv: kv[1],
                    reverse=True,
                ):
                    tone = "strong" if score >= 0.75 else ("accent" if score <= 0.40 else "brand")
                    bars.append(
                        build_skill_bar_html(
                            canonical_skill(skill_key),
                            score,
                            skill_level_label(score),
                            tone=tone,
                        )
                    )
                st.markdown(f'<div class="ss-card">{"".join(bars)}</div>', unsafe_allow_html=True)

    # ============================================================
    # TAB 3: LIVE JOBS
    # ============================================================
    with jobs_tab:
        st.subheader("Live job opportunities")
        if not st.session_state.get("profile"):
            render_empty_state(
                "Create a student profile first",
                "Once your skills and target role are saved, SkillSetu ranks live listings with transparent skill-gap signals.",
            )
        else:
            profile = st.session_state.profile
            top_c1, top_c2 = st.columns([3, 1])
            with top_c1:
                st.caption(
                    f"Ranking live Arbeitnow listings for **{profile['target_role']}** "
                    f"using your skills ({', '.join(canonical_skill(s) for s in profile['skills']) or 'none listed'})."
                )
            with top_c2:
                fetch_clicked = st.button("Search live jobs", type="primary", use_container_width=True)

            if fetch_clicked:
                with st.spinner("Fetching and scoring live openings..."):
                    try:
                        st.session_state.job_results = get_student_job_results(profile)
                    except Exception as exc:
                        st.session_state.job_results = []
                        st.error(f"Could not fetch jobs: {exc}")

            results = st.session_state.get("job_results")
            if results is None:
                render_empty_state(
                    "Ready to search live openings",
                    "Select Search live jobs to pull current listings and rank them against your profile.",
                )
            elif not results:
                render_empty_state(
                    "No live jobs returned",
                    "The external job feed may be temporarily unreachable. Try again in a moment.",
                )
            else:
                f1, f2, f3 = st.columns([2, 1, 1])
                with f1:
                    kw = st.text_input("Filter by keyword", placeholder="e.g. python, analyst, remote", key="stu_job_kw")
                with f2:
                    min_score = st.slider("Minimum match %", 0, 100, 0, 5, key="stu_job_min")
                with f3:
                    work_mode = st.selectbox("Work mode", ["All", "Remote", "On-site"], key="stu_job_mode")

                filtered = filter_student_jobs(results, keyword=kw, minimum_score=min_score, work_mode=work_mode)
                target_jobs, other_jobs = split_target_role_jobs(filtered, profile["target_role"])

                render_metric_grid(
                    [
                        ("Live jobs fetched", len(results), "From Arbeitnow API"),
                        ("Direct role matches", len(target_jobs), profile["target_role"]),
                        ("Other matching roles", len(other_jobs), "For broader exploration"),
                    ]
                )

                st.markdown(f"#### Direct matches for {profile['target_role']}")
                if target_jobs:
                    for idx, job in enumerate(target_jobs[:15], start=1):
                        _render_job_card(job, "stu_target", idx, profile)
                else:
                    render_empty_state(
                        f"No direct '{profile['target_role']}' titles in this batch",
                        "SkillSetu keeps unrelated titles separate instead of mislabeling them. Check Other live openings below or relax filters.",
                    )

                if other_jobs:
                    with st.expander(f"Other live openings ({len(other_jobs)})"):
                        st.caption("Ranked by skill and preference overlap, outside your exact target-role title family.")
                        for idx, job in enumerate(other_jobs[:20], start=1):
                            _render_job_card(job, "stu_other", idx, profile)

                st.caption(
                    "Note: The current MVP job feed (Arbeitnow) is primarily European/remote. "
                    "The data-source layer supports swapping in an India-specific provider without changing ranking logic."
                )

    # ============================================================
    # TAB 4: ADAPTIVE ROADMAP
    # ============================================================
    with roadmap_tab:
        st.subheader("Adaptive learning roadmap")
        if not st.session_state.get("profile"):
            render_empty_state(
                "Create a student profile first",
                "Your roadmap compares your assessed skill levels against target-role expectations.",
            )
        elif not st.session_state.get("assessment_done"):
            render_empty_state(
                "Complete Skill Check to unlock your roadmap",
                "Open the Skill Check tab and rate your confidence so SkillSetu can prioritize your skill gaps.",
            )
        else:
            profile = st.session_state.profile
            if st.session_state.get("roadmap_data") is None:
                st.session_state.roadmap_data = generate_student_roadmap(
                    profile,
                    st.session_state.skill_state,
                )

            roadmap_data = st.session_state.roadmap_data
            steps = roadmap_data.get("roadmap", [])
            readiness = roadmap_data.get("readiness_percentage", 0)
            total_weeks = roadmap_data.get("estimated_total_weeks", 0)

            render_metric_grid(
                [
                    ("Target role", roadmap_data.get("target_role") or profile["target_role"], f"Track: {roadmap_data.get('matched_role', '').title()}"),
                    ("Current readiness", f"{readiness}%", "Weighted by role importance"),
                    ("Skills to build", len(steps), "Ordered by priority"),
                    ("Estimated effort", f"{total_weeks} weeks" if total_weeks else "Target met", "Focused hands-on practice"),
                ]
            )

            coach_text = get_roadmap_explanation(profile, roadmap_data)
            coach_label = "AI Coach Summary (Gemini)" if is_llm_available() else "Roadmap Strategy Summary"
            st.markdown(build_coach_box_html(coach_label, coach_text), unsafe_allow_html=True)

            if steps:
                for step in steps:
                    st.markdown(build_roadmap_step_html(step), unsafe_allow_html=True)
            else:
                st.success(
                    "All core skill targets for this role are currently met. "
                    "Move to Mock Interview to sharpen practical explanations."
                )

            # Interactive What-If Simulator
            st.markdown("#### Simulate skill progress")
            st.caption("Test how leveling up a skill raises your readiness score and reshapes your remaining priorities.")

            # Include both assessed skills and any roadmap skills
            sim_candidates = sorted(
                {canonical_skill(k) for k in st.session_state.skill_state.keys()}
                | {step["skill"] for step in steps}
            )

            if sim_candidates:
                sim_c1, sim_c2, sim_c3 = st.columns([2, 2, 1])
                with sim_c1:
                    chosen_skill = st.selectbox("Skill to level up", sim_candidates, key="sim_skill_pick")
                with sim_c2:
                    improvement = st.slider(
                        "Confidence gain",
                        min_value=0.10,
                        max_value=0.60,
                        value=0.20,
                        step=0.10,
                        key="sim_delta_slider",
                    )
                with sim_c3:
                    st.write("")
                    st.write("")
                    run_sim = st.button("Simulate", type="primary", use_container_width=True)

                if run_sim:
                    st.session_state.updated_roadmap_data = simulate_roadmap_progress(
                        profile=profile,
                        skill_state=st.session_state.skill_state,
                        skill=chosen_skill,
                        improvement=improvement,
                    )

            simulation = st.session_state.get("updated_roadmap_data")
            if simulation:
                comp = simulation.get("comparison", {})
                render_metric_grid(
                    [
                        ("Readiness before", f"{comp.get('readiness_before', 0)}%", "Current baseline"),
                        (
                            "Readiness after",
                            f"{comp.get('readiness_after', 0)}%",
                            f"+{comp.get('readiness_delta', 0)}% gain",
                        ),
                        (
                            "Gaps closed",
                            len(comp.get("resolved_skills", [])),
                            ", ".join(comp.get("resolved_skills", [])) or "Still in progress",
                        ),
                    ]
                )

                for change in comp.get("changes", []):
                    st.markdown(
                        build_skill_bar_html(
                            f"{change['display_skill']} (was {round(change['before_value'] * 100)}%)",
                            change["after_value"],
                            f"+{round(change['improvement'] * 100)}%",
                            tone="strong",
                        ),
                        unsafe_allow_html=True,
                    )

                apply_col, clear_col = st.columns([1, 1])
                with apply_col:
                    if st.button("Apply simulated progress to my profile", use_container_width=True):
                        st.session_state.skill_state = dict(simulation["updated_skill_state"])
                        st.session_state.roadmap_data = simulation["after_roadmap"]
                        st.session_state.updated_roadmap_data = None
                        st.success("Progress applied to your active skill state.")
                        st.rerun()
                with clear_col:
                    if st.button("Discard simulation", use_container_width=True):
                        st.session_state.updated_roadmap_data = None
                        st.rerun()

    # ============================================================
    # TAB 5: MOCK INTERVIEW
    # ============================================================
    with interview_tab:
        st.subheader("Role-specific mock interview")
        if not st.session_state.get("profile"):
            render_empty_state(
                "Create a student profile first",
                "SkillSetu generates interview questions tailored to your target role and difficulty level.",
            )
        else:
            profile = st.session_state.profile
            role = profile["target_role"]
            if "interview_history" not in st.session_state:
                st.session_state.interview_history = []
            if "interview_counter" not in st.session_state:
                st.session_state.interview_counter = 0

            c_diff, c_btn, c_bank = st.columns([1, 1, 2])
            with c_diff:
                difficulty = st.selectbox("Difficulty", ["beginner", "intermediate", "advanced"], key="int_diff")
            with c_btn:
                st.write("")
                st.write("")
                gen_clicked = st.button("New question", type="primary", use_container_width=True)
            with c_bank:
                bank = get_role_question_bank(role, difficulty=difficulty) or get_role_question_bank(role)
                bank_pick = st.selectbox(
                    "Or choose from curated bank",
                    ["-- Select a prompt --"] + bank,
                    key="int_bank_pick",
                )

            if gen_clicked:
                asked = [h["question"] for h in st.session_state.interview_history]
                if st.session_state.get("interview_question"):
                    asked.append(st.session_state.interview_question)
                st.session_state.interview_question = get_interview_question(
                    role=role,
                    difficulty=difficulty,
                    previous_questions=asked,
                )
                st.session_state.interview_feedback = None
                st.session_state.interview_counter += 1
            elif bank_pick != "-- Select a prompt --" and bank_pick != st.session_state.get("interview_question"):
                st.session_state.interview_question = bank_pick
                st.session_state.interview_feedback = None
                st.session_state.interview_counter += 1

            current_q = st.session_state.get("interview_question")
            if current_q:
                st.markdown(
                    f'<div class="ss-question-box">{html.escape(current_q)}</div>',
                    unsafe_allow_html=True,
                )

                answer = st.text_area(
                    "Your answer",
                    height=165,
                    placeholder="Structure your answer: Direct explanation, step-by-step reasoning, and one concrete example.",
                    key=f"interview_answer_box_{st.session_state.interview_counter}",
                )

                if st.button("Evaluate answer", type="primary"):
                    if not answer.strip():
                        st.warning("Write your answer before evaluating.")
                    else:
                        with st.spinner("Evaluating your response..."):
                            fb = evaluate_student_answer(question=current_q, answer=answer, role=role)
                            st.session_state.interview_feedback = fb
                            st.session_state.interview_history.insert(
                                0,
                                {"question": current_q, "answer": answer, "feedback": fb},
                            )

                fb = st.session_state.get("interview_feedback")
                if fb:
                    score = fb.get("score", 0)
                    badge_cls = score_badge_class(score)
                    mode_note = "Graded by Gemini AI" if fb.get("used_llm") else "Structured local heuristic evaluation"
                    st.markdown(
                        '<div class="ss-card">'
                        '<div class="ss-card-header">'
                        '<div><div class="ss-card-title">Evaluation summary</div>'
                        f'<div class="ss-card-meta">{html.escape(mode_note)}</div></div>'
                        f'<span class="ss-score-badge {badge_cls}">{score} / 100</span>'
                        "</div></div>",
                        unsafe_allow_html=True,
                    )

                    col_s, col_i = st.columns(2)
                    with col_s:
                        st.markdown("**Strengths**")
                        for item in fb.get("strengths", []):
                            st.write(f"- {item}")
                        st.markdown("**Missing points**")
                        for item in fb.get("missing_points", []):
                            st.write(f"- {item}")
                    with col_i:
                        st.markdown("**Areas to tighten**")
                        for item in fb.get("issues", []):
                            st.write(f"- {item}")
                        if fb.get("next_action"):
                            st.markdown("**Next practice step**")
                            st.info(fb["next_action"])

                    if fb.get("improved_answer"):
                        st.markdown(
                            build_coach_box_html("Example stronger framing", fb["improved_answer"]),
                            unsafe_allow_html=True,
                        )
            else:
                render_empty_state(
                    f"Ready to practice for {role}",
                    "Click New question or pick a prompt from the curated bank above.",
                )

            if st.session_state.interview_history:
                with st.expander(f"Session history ({len(st.session_state.interview_history)} attempts)"):
                    for i, turn in enumerate(st.session_state.interview_history, start=1):
                        st.markdown(f"**{i}. {turn['question']}** — Score: `{turn['feedback']['score']}/100`")
                        st.caption(turn["answer"][:260])
