"""
SkillSetu - Student Roadmap Experience

Handles:
- Converting 0-1 student assessment scores into roadmap-engine levels
- Generating personalized roadmaps via core.roadmap_engine
- Simulating skill improvement on ANY assessed or required skill
- Comparing before/after skill states, readiness %, and resolved gaps
- Generating natural-language coaching summaries via core.llm
"""

from __future__ import annotations

from typing import Any, Dict, List

from core.llm import explain_roadmap
from core.profile import normalize_profile
from core.roadmap_engine import roadmap_engine
from core.roles import canonical_skill, normalize_text


def assessment_to_roadmap_state(skill_state: Dict[str, float]) -> Dict[str, str]:
    """
    Convert 0.0-1.0 assessment values into textual skill levels:
        0.00        -> none
        0.01 - 0.40 -> beginner
        0.41 - 0.70 -> intermediate
        0.71 - 0.90 -> advanced
        0.91 - 1.00 -> expert
    """
    roadmap_state: Dict[str, str] = {}

    for skill, raw_value in (skill_state or {}).items():
        try:
            value = float(raw_value)
        except (TypeError, ValueError):
            value = 0.0

        value = max(0.0, min(1.0, value))

        if value == 0.0:
            level = "none"
        elif value <= 0.40:
            level = "beginner"
        elif value <= 0.70:
            level = "intermediate"
        elif value <= 0.90:
            level = "advanced"
        else:
            level = "expert"

        norm_skill = normalize_text(canonical_skill(skill))
        if norm_skill:
            roadmap_state[norm_skill] = level

    return roadmap_state


def generate_student_roadmap(
    profile: Dict[str, Any],
    skill_state: Dict[str, float],
) -> Dict[str, Any]:
    """Generate a deterministic roadmap for a student profile and skill state."""
    try:
        normalized_profile = normalize_profile(profile)
        roadmap_state = assessment_to_roadmap_state(skill_state)
        return roadmap_engine(normalized_profile, roadmap_state)
    except Exception as exc:
        target = profile.get("target_role", "") if isinstance(profile, dict) else getattr(profile, "target_role", "")
        return {
            "target_role": target,
            "matched_role": target,
            "readiness_percentage": 0,
            "estimated_total_weeks": 0,
            "skills": [],
            "roadmap": [],
            "error": str(exc),
        }


def simulate_skill_update(
    skill_state: Dict[str, float],
    skill: str,
    improvement: float = 0.20,
) -> Dict[str, float]:
    """Return a copy of skill_state with `skill` improved by `improvement` (capped at 1.0)."""
    updated_state = {normalize_text(canonical_skill(k)): float(v) for k, v in (skill_state or {}).items()}
    normalized_skill = normalize_text(canonical_skill(skill))

    if not normalized_skill:
        return updated_state

    try:
        current_value = float(updated_state.get(normalized_skill, 0.0))
        delta = float(improvement)
    except (TypeError, ValueError):
        return updated_state

    current_value = max(0.0, min(1.0, current_value))
    delta = max(0.0, delta)
    updated_state[normalized_skill] = round(min(1.0, current_value + delta), 2)
    return updated_state


def compare_roadmaps(
    before: Dict[str, Any],
    after: Dict[str, Any],
    before_skill_state: Dict[str, float] | None = None,
    after_skill_state: Dict[str, float] | None = None,
) -> Dict[str, Any]:
    """Compare before/after roadmaps, readiness scores, and resolved gaps."""
    before_skill_state = before_skill_state or {}
    after_skill_state = after_skill_state or {}

    changes: List[Dict[str, Any]] = []
    all_skills = sorted(set(before_skill_state) | set(after_skill_state))

    for skill in all_skills:
        try:
            old_val = float(before_skill_state.get(skill, 0.0))
        except (TypeError, ValueError):
            old_val = 0.0
        try:
            new_val = float(after_skill_state.get(skill, 0.0))
        except (TypeError, ValueError):
            new_val = 0.0

        if old_val != new_val:
            changes.append(
                {
                    "skill": skill,
                    "display_skill": canonical_skill(skill),
                    "before_value": round(old_val, 2),
                    "after_value": round(new_val, 2),
                    "improvement": round(new_val - old_val, 2),
                }
            )

    before_gap_skills = {item["skill"] for item in before.get("roadmap", [])}
    after_gap_skills = {item["skill"] for item in after.get("roadmap", [])}
    resolved_skills = sorted(before_gap_skills - after_gap_skills)

    readiness_before = int(before.get("readiness_percentage", 0))
    readiness_after = int(after.get("readiness_percentage", 0))

    return {
        "changes": changes,
        "changed_skills": len(changes),
        "resolved_skills": resolved_skills,
        "readiness_before": readiness_before,
        "readiness_after": readiness_after,
        "readiness_delta": readiness_after - readiness_before,
    }


def simulate_roadmap_progress(
    profile: Dict[str, Any],
    skill_state: Dict[str, float],
    skill: str,
    improvement: float = 0.20,
) -> Dict[str, Any]:
    """Run a complete before/after skill improvement simulation."""
    normalized_original = {
        normalize_text(canonical_skill(k)): float(v)
        for k, v in (skill_state or {}).items()
    }
    before_roadmap = generate_student_roadmap(profile, normalized_original)
    updated_state = simulate_skill_update(normalized_original, skill, improvement)
    after_roadmap = generate_student_roadmap(profile, updated_state)
    comparison = compare_roadmaps(
        before_roadmap,
        after_roadmap,
        before_skill_state=normalized_original,
        after_skill_state=updated_state,
    )

    return {
        "original_skill_state": normalized_original,
        "updated_skill_state": updated_state,
        "before_roadmap": before_roadmap,
        "after_roadmap": after_roadmap,
        "comparison": comparison,
    }


def get_roadmap_explanation(profile: Dict[str, Any], roadmap: Dict[str, Any]) -> str:
    """Return a concise coaching explanation for the student's roadmap."""
    role = (
        profile.get("target_role", "your target role")
        if isinstance(profile, dict)
        else getattr(profile, "target_role", "your target role")
    )
    return explain_roadmap(role or "your target role", roadmap)
