"""
SkillSetu - Visual Theme & Scoped Stylesheet

Design system:
- Canvas:      #F3F5F7 (river-mist stone)
- Surface:     #FFFFFF (crisp paper card)
- Ink:         #16212E (deep slate)
- Primary:     #173F5F (bridge indigo)
- Accent:      #C97A16 (marigold brass)
- Signal:      #1B7A5A (emerald forest)
- Display:     Bricolage Grotesque
- Body/UI:     Plus Jakarta Sans (with tabular numerals for metrics)
"""

from __future__ import annotations

SKILLSETU_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@500;600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

:root {
    --ss-bg-canvas: #F3F5F7;
    --ss-bg-surface: #FFFFFF;
    --ss-bg-tint: #EBF0F4;
    --ss-ink: #16212E;
    --ss-ink-muted: #526273;
    --ss-brand: #173F5F;
    --ss-brand-hover: #102D45;
    --ss-accent: #C97A16;
    --ss-accent-soft: #FDF5E8;
    --ss-forest: #1B7A5A;
    --ss-forest-soft: #E9F6F0;
    --ss-danger: #B43E3E;
    --ss-danger-soft: #FCEEEE;
    --ss-border: #DCE2E8;
    --ss-radius-lg: 14px;
    --ss-radius-md: 10px;
    --ss-radius-sm: 7px;
    --ss-font-display: 'Bricolage Grotesque', system-ui, -apple-system, sans-serif;
    --ss-font-body: 'Plus Jakarta Sans', system-ui, -apple-system, sans-serif;
}

html, body, [class*="st-"] {
    font-family: var(--ss-font-body);
    color: var(--ss-ink);
}

.stApp {
    background-color: var(--ss-bg-canvas);
}

.block-container {
    max-width: 1160px;
    padding-top: 2rem;
    padding-bottom: 3.5rem;
}

h1, h2, h3, h4, .ss-display {
    font-family: var(--ss-font-display) !important;
    color: var(--ss-ink);
    letter-spacing: -0.02em;
}

/* Sidebar refinement */
section[data-testid="stSidebar"] {
    background-color: #FFFFFF;
    border-right: 1px solid var(--ss-border);
}

section[data-testid="stSidebar"] .block-container {
    padding-top: 1.5rem;
}

/* Tabs */
div[data-baseweb="tab-list"] {
    gap: 0.35rem;
    border-bottom: 1px solid var(--ss-border);
    padding-bottom: 0;
    margin-bottom: 1.25rem;
}

button[data-baseweb="tab"] {
    font-family: var(--ss-font-body) !important;
    font-weight: 600 !important;
    font-size: 0.94rem !important;
    color: var(--ss-ink-muted) !important;
    padding: 0.65rem 1rem !important;
    border-radius: 8px 8px 0 0 !important;
    background: transparent !important;
}

button[data-baseweb="tab"][aria-selected="true"] {
    color: var(--ss-brand) !important;
    border-bottom: 2.5px solid var(--ss-brand) !important;
}

button[data-baseweb="tab"]:focus-visible,
.stButton > button:focus-visible,
.stLinkButton > a:focus-visible {
    outline: 2.5px solid var(--ss-accent) !important;
    outline-offset: 2px !important;
}

/* Primary & secondary buttons */
.stButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"],
.stFormSubmitButton > button {
    background-color: var(--ss-brand) !important;
    color: #FFFFFF !important;
    border: 1px solid var(--ss-brand) !important;
    border-radius: var(--ss-radius-sm) !important;
    font-weight: 600 !important;
    padding: 0.5rem 1.15rem !important;
}

.stButton > button[kind="primary"]:hover,
.stFormSubmitButton > button:hover {
    background-color: var(--ss-brand-hover) !important;
    border-color: var(--ss-brand-hover) !important;
}

.stButton > button[kind="secondary"] {
    background-color: #FFFFFF !important;
    color: var(--ss-brand) !important;
    border: 1px solid var(--ss-border) !important;
    border-radius: var(--ss-radius-sm) !important;
    font-weight: 600 !important;
}

.stButton > button[kind="secondary"]:hover {
    border-color: var(--ss-brand) !important;
    background-color: var(--ss-bg-tint) !important;
}

/* Hero Bridge Header */
.ss-hero {
    background: var(--ss-bg-surface);
    border: 1px solid var(--ss-border);
    border-radius: var(--ss-radius-lg);
    padding: 1.6rem 1.85rem 1.45rem;
    margin-bottom: 1.4rem;
    position: relative;
    overflow: hidden;
}

.ss-hero::before {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 4px;
    background: linear-gradient(90deg, var(--ss-brand) 0%, var(--ss-brand) 68%, var(--ss-accent) 100%);
}

.ss-hero-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 1.25rem;
    flex-wrap: wrap;
}

.ss-hero-title {
    font-family: var(--ss-font-display);
    font-size: 1.85rem;
    font-weight: 700;
    line-height: 1.18;
    color: var(--ss-ink);
    margin: 0 0 0.35rem 0;
}

.ss-hero-sub {
    color: var(--ss-ink-muted);
    font-size: 0.96rem;
    line-height: 1.5;
    max-width: 64ch;
    margin: 0;
}

.ss-persona-chip {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    background: var(--ss-bg-tint);
    color: var(--ss-brand);
    border: 1px solid var(--ss-border);
    border-radius: 999px;
    padding: 0.32rem 0.85rem;
    font-size: 0.82rem;
    font-weight: 600;
    white-space: nowrap;
}

/* Signature Setu Bridge Stepper */
.ss-bridge-wrap {
    margin-top: 1.25rem;
    padding-top: 1.05rem;
    border-top: 1px solid var(--ss-border);
}

.ss-bridge-rail {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
    gap: 0.65rem;
    align-items: center;
}

.ss-step-node {
    display: flex;
    align-items: center;
    gap: 0.55rem;
    padding: 0.48rem 0.72rem;
    border-radius: var(--ss-radius-sm);
    border: 1px solid var(--ss-border);
    background: var(--ss-bg-canvas);
    font-size: 0.84rem;
    font-weight: 500;
    color: var(--ss-ink-muted);
}

.ss-step-node.done {
    background: var(--ss-forest-soft);
    border-color: #B7E1D1;
    color: var(--ss-forest);
    font-weight: 600;
}

.ss-step-node.active {
    background: var(--ss-accent-soft);
    border-color: #EBC896;
    color: #8A500B;
    font-weight: 600;
}

.ss-step-dot {
    width: 20px;
    height: 20px;
    border-radius: 999px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 0.72rem;
    font-weight: 700;
    flex-shrink: 0;
    background: #FFFFFF;
    border: 1.5px solid var(--ss-border);
    color: var(--ss-ink-muted);
}

.ss-step-node.done .ss-step-dot {
    background: var(--ss-forest);
    border-color: var(--ss-forest);
    color: #FFFFFF;
}

.ss-step-node.active .ss-step-dot {
    background: var(--ss-accent);
    border-color: var(--ss-accent);
    color: #FFFFFF;
}

/* Metric Tiles */
.ss-metric-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
    gap: 0.85rem;
    margin: 0.75rem 0 1.2rem;
}

.ss-metric-tile {
    background: var(--ss-bg-surface);
    border: 1px solid var(--ss-border);
    border-radius: var(--ss-radius-md);
    padding: 0.95rem 1.1rem;
}

.ss-metric-label {
    font-size: 0.82rem;
    font-weight: 500;
    color: var(--ss-ink-muted);
    margin-bottom: 0.25rem;
}

.ss-metric-value {
    font-family: var(--ss-font-display);
    font-size: 1.6rem;
    font-weight: 700;
    color: var(--ss-ink);
    font-variant-numeric: tabular-nums;
    line-height: 1.15;
}

.ss-metric-note {
    font-size: 0.78rem;
    color: var(--ss-ink-muted);
    margin-top: 0.2rem;
}

/* Content Cards */
.ss-card {
    background: var(--ss-bg-surface);
    border: 1px solid var(--ss-border);
    border-radius: var(--ss-radius-md);
    padding: 1.15rem 1.3rem;
    margin-bottom: 0.9rem;
}

.ss-card-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 1rem;
    flex-wrap: wrap;
    margin-bottom: 0.5rem;
}

.ss-card-title {
    font-family: var(--ss-font-display);
    font-size: 1.14rem;
    font-weight: 600;
    color: var(--ss-ink);
    margin: 0;
}

.ss-card-meta {
    font-size: 0.86rem;
    color: var(--ss-ink-muted);
    margin-top: 0.15rem;
}

.ss-score-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.28rem 0.72rem;
    border-radius: 999px;
    font-size: 0.84rem;
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
}

.ss-badge-strong {
    background: var(--ss-forest-soft);
    color: var(--ss-forest);
    border: 1px solid #B7E1D1;
}

.ss-badge-medium {
    background: var(--ss-accent-soft);
    color: #8A500B;
    border: 1px solid #EBC896;
}

.ss-badge-muted {
    background: var(--ss-bg-tint);
    color: var(--ss-ink-muted);
    border: 1px solid var(--ss-border);
}

.ss-badge-danger {
    background: var(--ss-danger-soft);
    color: var(--ss-danger);
    border: 1px solid #EBC4C4;
}

/* Skill & Tag Chips */
.ss-chip-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.4rem;
    margin-top: 0.55rem;
}

.ss-chip {
    display: inline-block;
    padding: 0.2rem 0.6rem;
    border-radius: 6px;
    font-size: 0.79rem;
    font-weight: 500;
    background: var(--ss-bg-tint);
    color: var(--ss-ink);
    border: 1px solid var(--ss-border);
}

.ss-chip-match {
    background: var(--ss-forest-soft);
    color: var(--ss-forest);
    border-color: #B7E1D1;
}

.ss-chip-gap {
    background: var(--ss-accent-soft);
    color: #8A500B;
    border-color: #EBC896;
}

/* Clean Horizontal Progress Bars */
.ss-bar-row {
    margin-bottom: 0.8rem;
}

.ss-bar-head {
    display: flex;
    justify-content: space-between;
    font-size: 0.88rem;
    margin-bottom: 0.28rem;
}

.ss-bar-track {
    width: 100%;
    height: 8px;
    background: var(--ss-bg-tint);
    border-radius: 999px;
    overflow: hidden;
}

.ss-bar-fill {
    height: 100%;
    border-radius: 999px;
    background: var(--ss-brand);
}

.ss-bar-fill.strong {
    background: var(--ss-forest);
}

.ss-bar-fill.accent {
    background: var(--ss-accent);
}

/* Empty / Guidance Callouts */
.ss-empty {
    background: var(--ss-bg-surface);
    border: 1px dashed #B9C5D0;
    border-radius: var(--ss-radius-md);
    padding: 1.5rem 1.6rem;
    margin: 0.75rem 0;
}

.ss-empty-title {
    font-family: var(--ss-font-display);
    font-size: 1.08rem;
    font-weight: 600;
    margin: 0 0 0.3rem 0;
    color: var(--ss-ink);
}

.ss-empty-body {
    color: var(--ss-ink-muted);
    font-size: 0.92rem;
    margin: 0;
    max-width: 62ch;
}

/* Coach / Highlight Panel */
.ss-coach-box {
    background: #F6FAFD;
    border: 1px solid #C9DCEA;
    border-left: 4px solid var(--ss-brand);
    border-radius: var(--ss-radius-md);
    padding: 1rem 1.2rem;
    margin: 0.85rem 0 1.1rem;
    font-size: 0.93rem;
    line-height: 1.55;
}

/* Sidebar Brand & Status */
.ss-sidebar-brand {
    display: flex;
    align-items: center;
    gap: 0.6rem;
    margin-bottom: 0.25rem;
}

.ss-sidebar-title {
    font-family: var(--ss-font-display);
    font-size: 1.35rem;
    font-weight: 700;
    color: var(--ss-brand);
    margin: 0;
}

.ss-sidebar-tagline {
    font-size: 0.82rem;
    color: var(--ss-ink-muted);
    margin: 0 0 1rem 0;
}

.ss-status-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 0.82rem;
    padding: 0.32rem 0;
    border-bottom: 1px solid #EEF2F5;
    color: var(--ss-ink-muted);
}

.ss-status-pill {
    font-size: 0.74rem;
    font-weight: 600;
    padding: 0.12rem 0.5rem;
    border-radius: 999px;
}

.ss-pill-ok {
    background: var(--ss-forest-soft);
    color: var(--ss-forest);
}

.ss-pill-local {
    background: var(--ss-bg-tint);
    color: var(--ss-ink-muted);
}

/* Interview prompt card */
.ss-question-box {
    background: var(--ss-bg-surface);
    border: 1px solid var(--ss-border);
    border-left: 4px solid var(--ss-accent);
    border-radius: var(--ss-radius-md);
    padding: 1.15rem 1.35rem;
    margin: 0.75rem 0 1rem;
    font-size: 1.05rem;
    line-height: 1.55;
    font-weight: 500;
    color: var(--ss-ink);
}

/* Form container polish */
div[data-testid="stForm"] {
    background: var(--ss-bg-surface);
    border: 1px solid var(--ss-border);
    border-radius: var(--ss-radius-md);
    padding: 1.25rem 1.35rem;
}

@media (max-width: 768px) {
    .block-container {
        padding-top: 1.1rem;
        padding-left: 1rem;
        padding-right: 1rem;
    }
    .ss-hero {
        padding: 1.2rem 1.15rem;
    }
    .ss-hero-title {
        font-size: 1.45rem;
    }
}

@media (prefers-reduced-motion: reduce) {
    * {
        animation-duration: 0.01ms !important;
        transition-duration: 0.01ms !important;
    }
}
</style>
"""


def inject_theme() -> None:
    """Inject the SkillSetu visual stylesheet into the Streamlit page."""
    import streamlit as st

    st.markdown(SKILLSETU_CSS, unsafe_allow_html=True)
