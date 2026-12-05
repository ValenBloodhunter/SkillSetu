"""
SkillSetu - Adaptive Roadmap Engine

Deterministic skill-gap analysis and learning-plan generation for Student
and Livelihood personas. Uses the unified role catalog in core/roles.py so
skill assessments and roadmaps always stay 100% aligned.
"""

from __future__ import annotations

from typing import Any, Dict, List

from core.roles import (
    ROLE_REQUIREMENTS,
    SKILL_ALIASES,
    canonical_skill,
    get_skill_milestone,
    get_skill_weeks_per_level,
    normalize_text,
    resolve_role_key,
)


SKILL_LEVELS: Dict[str, int] = {
    "none": 0,
    "beginner": 1,
    "intermediate": 2,
    "advanced": 3,
    "expert": 4,
}


def _skill_level(value: Any) -> int:
    """
    Convert a textual level ('none'..'expert'), integer level (0..4),
    or normalized float assessment score (0.0..1.0) into 0..4.
    """
    if isinstance(value, bool):
        return 1 if value else 0

    if isinstance(value, float) and 0.0 <= value <= 1.0:
        if value == 0.0:
            return 0
        if value <= 0.40:
            return 1
        if value <= 0.70:
            return 2
        if value <= 0.90:
            return 3
        return 4

    if isinstance(value, (int, float)):
        return max(0, min(int(round(value)), 4))

    return SKILL_LEVELS.get(normalize_text(value), 0)


def _level_name(value: Any) -> str:
    """Return the normalized textual skill level ('none'..'expert')."""
    numeric = _skill_level(value)
    for name, number in SKILL_LEVELS.items():
        if number == numeric:
            return name
    return "none"


def _get_profile_value(profile: Any, field: str, default: Any = None) -> Any:
    if profile is None:
        return default
    if isinstance(profile, dict):
        return profile.get(field, default)
    return getattr(profile, field, default)


def _normalize_skill_state(skill_state: Any) -> Dict[str, str]:
    """Normalize user skill state to {'Canonical Skill': 'level_name'}."""
    if not isinstance(skill_state, dict):
        return {}

    normalized: Dict[str, str] = {}
    for skill, level in skill_state.items():
        canonical = canonical_skill(skill)
        if not canonical:
            continue
        level_name = _level_name(level)
        # Keep the higher level if two aliases map to the same canonical skill
        if canonical in normalized:
            if _skill_level(level_name) > _skill_level(normalized[canonical]):
                normalized[canonical] = level_name
        else:
            normalized[canonical] = level_name
    return normalized


def _calculate_priority(current_level: int, target_level: int, importance: float) -> float:
    """Calculate deterministic roadmap priority between 0.0 and 1.0."""
    if current_level >= target_level:
        return 0.0
    gap = target_level - current_level
    gap_ratio = gap / 4.0
    return round(max(0.0, min(gap_ratio * importance, 1.0)), 4)


def _priority_band(priority: float) -> str:
    if priority >= 0.45:
        return "High"
    if priority >= 0.22:
        return "Medium"
    if priority > 0:
        return "Low"
    return "Met"


def _priority_reason(
    skill: str,
    current_level: str,
    target_level: str,
) -> str:
    current = _skill_level(current_level)
    target = _skill_level(target_level)

    if current >= target:
        return f"{skill} already meets the target level ({target_level})."

    gap = target - current
    if gap >= 3:
        gap_desc = "major"
    elif gap == 2:
        gap_desc = "moderate"
    else:
        gap_desc = "focused"

    return (
        f"{skill} has a {gap_desc} gap ({current_level} to {target_level}) "
        f"for your target role."
    )


def roadmap_engine(profile: Any, skill_state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate an adaptive deterministic roadmap with skill gaps, priorities,
    readiness score, estimated effort, and actionable milestones.
    """
    target_role = _get_profile_value(profile, "target_role", "")
    role_key = resolve_role_key(target_role)
    requirements = ROLE_REQUIREMENTS.get(role_key, ROLE_REQUIREMENTS["general"])
    normalized_state = _normalize_skill_state(skill_state)

    skill_results: List[Dict[str, Any]] = []
    weighted_earned = 0.0
    weighted_target = 0.0

    for skill, requirement in requirements.items():
        current_level_name = normalized_state.get(skill, "none")
        current_level = _skill_level(current_level_name)
        target_level_name = requirement["target_level"]
        target_level = _skill_level(target_level_name)
        importance = float(requirement["importance"])

        gap = max(0, target_level - current_level)
        priority = _calculate_priority(current_level, target_level, importance)
        band = _priority_band(priority)
        reason = _priority_reason(skill, current_level_name, target_level_name)
        estimated_weeks = gap * get_skill_weeks_per_level(skill) if gap > 0 else 0
        milestone = get_skill_milestone(skill, target_level_name)

        weighted_target += target_level * importance
        weighted_earned += min(current_level, target_level) * importance

        skill_results.append(
            {
                "skill": skill,
                "current_level": current_level_name,
                "current_numeric": current_level,
                "target_level": target_level_name,
                "target_numeric": target_level,
                "gap": gap,
                "importance": round(importance, 4),
                "priority": priority,
                "priority_band": band,
                "estimated_weeks": estimated_weeks,
                "milestone": milestone,
                "reason": reason,
            }
        )

    skill_results.sort(
        key=lambda item: (
            -item["priority"],
            -item["importance"],
            item["skill"].lower(),
        )
    )

    roadmap_items = [
        {
            "step": index,
            "skill": item["skill"],
            "priority": item["priority"],
            "priority_band": item["priority_band"],
            "current_level": item["current_level"],
            "target_level": item["target_level"],
            "gap": item["gap"],
            "estimated_weeks": item["estimated_weeks"],
            "milestone": item["milestone"],
            "reason": item["reason"],
        }
        for index, item in enumerate(
            [item for item in skill_results if item["gap"] > 0],
            start=1,
        )
    ]

    readiness_percentage = (
        round((weighted_earned / weighted_target) * 100)
        if weighted_target > 0
        else 100
    )
    total_weeks = sum(item["estimated_weeks"] for item in roadmap_items)

    return {
        "target_role": target_role or None,
        "matched_role": role_key,
        "readiness_percentage": readiness_percentage,
        "estimated_total_weeks": total_weeks,
        "skills": skill_results,
        "roadmap": roadmap_items,
    }


def get_required_skills(target_role: str) -> Dict[str, Dict[str, Any]]:
    """Return the deterministic skill requirements for a target role."""
    role_key = resolve_role_key(target_role)
    return dict(ROLE_REQUIREMENTS.get(role_key, ROLE_REQUIREMENTS["general"]))


def get_skill_level_value(level: Any) -> int:
    """Public helper for converting a skill level to 0-4."""
    return _skill_level(level)


# Preserve backwards-compatible private alias exports if any caller imports them
_find_role = resolve_role_key
_canonical_skill = canonical_skill
__all__ = [
    "SKILL_LEVELS",
    "ROLE_REQUIREMENTS",
    "SKILL_ALIASES",
    "roadmap_engine",
    "get_required_skills",
    "get_skill_level_value",
]
