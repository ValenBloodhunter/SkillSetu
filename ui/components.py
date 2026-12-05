"""
SkillSetu - Safe, Reusable UI Component Builders

All dynamic user or external strings are escaped via html.escape before
rendering so live job/scheme HTML can never inject markup.
"""

from __future__ import annotations

import html
from typing import Any, Dict, Iterable, List, Tuple


def _esc(value: Any) -> str:
    return html.escape(str(value or ""), quote=True)


def bridge_logo_svg(size: int = 28) -> str:
    """Minimal geometric arch-bridge mark representing SkillSetu ('Setu' = bridge)."""
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 32 32" fill="none" '
        'xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
        '<rect width="32" height="32" rx="8" fill="#173F5F"/>'
        '<path d="M5 22H27" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round"/>'
        '<path d="M7 22C7 14.5 11.2 10 16 10C20.8 10 25 14.5 25 22" '
        'stroke="#E5A24B" stroke-width="2.2" stroke-linecap="round"/>'
        '<path d="M12 22V14.2M16 22V10.5M20 22V14.2" '
        'stroke="#FFFFFF" stroke-width="1.6" stroke-linecap="round"/>'
        "</svg>"
    )


def build_hero_html(
    title: str,
    subtitle: str,
    persona_label: str,
    steps: List[Tuple[str, str]],
) -> str:
    """
    Build the architectural hero banner with the Setu Bridge Progress Stepper.
    Each step is a tuple of (label, status) where status is 'done', 'active', or 'pending'.
    """
    nodes_html = []
    for idx, (label, status) in enumerate(steps, start=1):
        css_cls = status if status in {"done", "active"} else "pending"
        marker = "&#10003;" if css_cls == "done" else str(idx)
        nodes_html.append(
            f'<div class="ss-step-node {css_cls}">'
            f'<span class="ss-step-dot">{marker}</span>'
            f"<span>{_esc(label)}</span>"
            "</div>"
        )

    return (
        '<div class="ss-hero">'
        '<div class="ss-hero-top">'
        "<div>"
        f'<h1 class="ss-hero-title">{_esc(title)}</h1>'
        f'<p class="ss-hero-sub">{_esc(subtitle)}</p>'
        "</div>"
        f'<div class="ss-persona-chip">{bridge_logo_svg(18)}<span>{_esc(persona_label)}</span></div>'
        "</div>"
        '<div class="ss-bridge-wrap">'
        f'<div class="ss-bridge-rail">{"".join(nodes_html)}</div>'
        "</div>"
        "</div>"
    )


def build_metric_grid_html(metrics: List[Tuple[str, Any, str]]) -> str:
    """Render a responsive strip of clean metric tiles: (label, value, optional_note)."""
    tiles = []
    for label, value, note in metrics:
        note_html = f'<div class="ss-metric-note">{_esc(note)}</div>' if note else ""
        tiles.append(
            '<div class="ss-metric-tile">'
            f'<div class="ss-metric-label">{_esc(label)}</div>'
            f'<div class="ss-metric-value">{_esc(value)}</div>'
            f"{note_html}"
            "</div>"
        )
    return f'<div class="ss-metric-grid">{"".join(tiles)}</div>'


def build_skill_bar_html(
    skill_name: str,
    score_0_to_1: float,
    level_label: str,
    tone: str = "brand",
) -> str:
    pct = max(0, min(100, round(float(score_0_to_1) * 100)))
    fill_cls = "strong" if tone == "strong" else ("accent" if tone == "accent" else "")
    return (
        '<div class="ss-bar-row">'
        '<div class="ss-bar-head">'
        f"<strong>{_esc(skill_name)}</strong>"
        f'<span style="color:#526273;font-variant-numeric:tabular-nums;">{_esc(level_label)} ({pct}%)</span>'
        "</div>"
        '<div class="ss-bar-track">'
        f'<div class="ss-bar-fill {fill_cls}" style="width:{pct}%;"></div>'
        "</div>"
        "</div>"
    )


def build_chips_html(items: Iterable[str], variant: str = "neutral") -> str:
    cls_map = {
        "match": "ss-chip ss-chip-match",
        "gap": "ss-chip ss-chip-gap",
        "neutral": "ss-chip",
    }
    css = cls_map.get(variant, "ss-chip")
    chips = [f'<span class="{css}">{_esc(item)}</span>' for item in items if str(item).strip()]
    if not chips:
        return ""
    return f'<div class="ss-chip-row">{"".join(chips)}</div>'


def build_empty_state_html(title: str, body: str) -> str:
    return (
        '<div class="ss-empty">'
        f'<p class="ss-empty-title">{_esc(title)}</p>'
        f'<p class="ss-empty-body">{_esc(body)}</p>'
        "</div>"
    )


def build_coach_box_html(heading: str, message: str) -> str:
    return (
        '<div class="ss-coach-box">'
        f'<div style="font-weight:700;color:#173F5F;margin-bottom:0.35rem;">{_esc(heading)}</div>'
        f"<div>{_esc(message)}</div>"
        "</div>"
    )


def score_badge_class(score: float) -> str:
    if score >= 70:
        return "ss-badge-strong"
    if score >= 45:
        return "ss-badge-medium"
    return "ss-badge-muted"


def build_job_header_html(
    title: str,
    company: str,
    location: str,
    remote: bool,
    score: float,
    matched_skills: List[str],
    missing_skills: List[str],
) -> str:
    badge_cls = score_badge_class(score)
    mode_text = "Remote" if remote else "On-site / Location-based"
    chips_html = ""
    if matched_skills:
        chips_html += build_chips_html(matched_skills[:8], variant="match")
    if missing_skills:
        chips_html += build_chips_html([f"Build: {s}" for s in missing_skills[:6]], variant="gap")

    return (
        '<div class="ss-card-header">'
        "<div>"
        f'<div class="ss-card-title">{_esc(title)}</div>'
        f'<div class="ss-card-meta">{_esc(company)} &mdash; {_esc(location)} ({_esc(mode_text)})</div>'
        "</div>"
        f'<span class="ss-score-badge {badge_cls}">{round(score)}% match</span>'
        "</div>"
        f"{chips_html}"
    )


def build_roadmap_step_html(step: Dict[str, Any]) -> str:
    band = step.get("priority_band", "Medium")
    badge_cls = (
        "ss-badge-danger"
        if band == "High"
        else ("ss-badge-medium" if band == "Medium" else "ss-badge-muted")
    )
    weeks = step.get("estimated_weeks", 0)
    weeks_label = f"Est. {weeks} wk{'s' if weeks != 1 else ''}" if weeks else "Ongoing"

    return (
        '<div class="ss-card">'
        '<div class="ss-card-header">'
        "<div>"
        f'<div class="ss-card-title">{int(step.get("step", 1))}. {_esc(step.get("skill", ""))}</div>'
        f'<div class="ss-card-meta">Current: {_esc(str(step.get("current_level", "none")).title())} '
        f'to Target: {_esc(str(step.get("target_level", "intermediate")).title())} ({_esc(weeks_label)})</div>'
        "</div>"
        f'<span class="ss-score-badge {badge_cls}">{_esc(band)} priority</span>'
        "</div>"
        f'<p style="margin:0.4rem 0 0.55rem;color:#526273;font-size:0.9rem;">{_esc(step.get("reason", ""))}</p>'
        '<div style="background:#F3F5F7;border-radius:8px;padding:0.65rem 0.85rem;font-size:0.87rem;">'
        f'<strong>Practice milestone:</strong> {_esc(step.get("milestone", ""))}'
        "</div>"
        "</div>"
    )


def build_scheme_header_html(
    index: int,
    name: str,
    fit_score: int,
    fit_label: str,
    combined_score: int,
    state: str,
) -> str:
    badge_cls = (
        "ss-badge-strong"
        if fit_label == "Strong fit"
        else ("ss-badge-medium" if fit_label == "Possible fit" else "ss-badge-muted")
    )
    state_line = f"Scope: {state}" if state else "Scope: Official myScheme listing"
    rag_note = f" (RAG blended: {combined_score})" if combined_score != fit_score else ""

    return (
        '<div class="ss-card-header">'
        "<div>"
        f'<div class="ss-card-title">{index}. {_esc(name)}</div>'
        f'<div class="ss-card-meta">{_esc(state_line)}{_esc(rag_note)}</div>'
        "</div>"
        f'<span class="ss-score-badge {badge_cls}">{_esc(fit_label)} ({int(fit_score)}%)</span>'
        "</div>"
    )


def render_hero(title: str, subtitle: str, persona_label: str, steps: List[Tuple[str, str]]) -> None:
    import streamlit as st

    st.markdown(build_hero_html(title, subtitle, persona_label, steps), unsafe_allow_html=True)


def render_metric_grid(metrics: List[Tuple[str, Any, str]]) -> None:
    import streamlit as st

    st.markdown(build_metric_grid_html(metrics), unsafe_allow_html=True)


def render_empty_state(title: str, body: str) -> None:
    import streamlit as st

    st.markdown(build_empty_state_html(title, body), unsafe_allow_html=True)
