"""
SkillSetu - Student Experience

Handles:
- Student profile creation
- Dynamic role-based skill assessment (aligned 1:1 with core/roles.py & roadmap_engine)
- Skill-level calculation & readable proficiency bands
- Assessment summaries
"""

from __future__ import annotations

from typing import Any, Dict, List

from core.roles import (
    ROLE_REQUIREMENTS,
    canonical_skill,
    get_skill_question,
    normalize_text,
    resolve_role_key,
)


SKILL_SCALE_LABELS: Dict[int, str] = {
    1: "1 - Unfamiliar",
    2: "2 - Beginner",
    3: "3 - Intermediate",
    4: "4 - Proficient",
    5: "5 - Strong",
}


def create_student_profile(
    name: str,
    location: str,
    education: str,
    skills: List[str],
    target_role: str,
    experience: str = "Fresher",
    work_preference: str = "Any",
    language: str = "English",
) -> Dict[str, Any]:
    """Create a normalized student profile dictionary."""
    normalized_skills = sorted(
        {
            normalize_text(canonical_skill(skill))
            for skill in (skills or [])
            if normalize_text(skill)
        }
    )

    return {
        "persona": "student",
        "name": str(name).strip(),
        "location": str(location).strip(),
        "language": str(language).strip() or "English",
        "education": str(education).strip(),
        "skills": normalized_skills,
        "target_role": str(target_role).strip(),
        "experience": str(experience).strip() or "Fresher",
        "work_preference": str(work_preference).strip() or "Any",
    }


def _safe_id(skill: str) -> str:
    value = normalize_text(skill)
    return value.replace("/", "_").replace(" ", "_").replace("-", "_")


def _find_role_skills(target_role: str) -> List[str]:
    """
    Return the ordered required skills for the resolved role so that every
    skill evaluated in the roadmap is assessed directly.
    """
    role_key = resolve_role_key(target_role)
    requirements = ROLE_REQUIREMENTS.get(role_key, ROLE_REQUIREMENTS["general"])
    ordered = sorted(
        requirements.items(),
        key=lambda kv: (-float(kv[1]["importance"]), kv[0].lower()),
    )
    return [normalize_text(skill_name) for skill_name, _ in ordered]


def get_skill_assessment_questions(profile: Any = None) -> List[Dict[str, str]]:
    """
    Build assessment questions dynamically.

    Priority:
    1. Required skills for the target role (directly aligned with roadmap_engine)
    2. Additional skills declared by the student
    Maximum: 8 questions.
    """
    if not profile:
        fallback_skills = ["python", "excel", "sql", "communication"]
        return [
            {
                "id": _safe_id(skill),
                "skill": skill,
                "display_skill": canonical_skill(skill),
                "question": get_skill_question(skill),
            }
            for skill in fallback_skills
        ]

    if isinstance(profile, dict):
        target_role = profile.get("target_role", "")
        current_skills = profile.get("skills", [])
    else:
        target_role = getattr(profile, "target_role", "")
        current_skills = getattr(profile, "skills", [])

    role_skills = _find_role_skills(target_role)
    selected_skills: List[str] = []

    for skill in role_skills:
        norm = normalize_text(canonical_skill(skill))
        if norm and norm not in selected_skills:
            selected_skills.append(norm)

    for skill in current_skills or []:
        norm = normalize_text(canonical_skill(skill))
        if norm and norm not in selected_skills:
            selected_skills.append(norm)

    if not selected_skills:
        selected_skills = ["communication", "problem solving", "digital literacy"]

    selected_skills = selected_skills[:8]

    return [
        {
            "id": _safe_id(skill),
            "skill": skill,
            "display_skill": canonical_skill(skill),
            "question": get_skill_question(skill),
        }
        for skill in selected_skills
    ]


def calculate_skill_level(score: int) -> float:
    """Convert a 1-5 confidence rating into a normalized 0.20-1.00 score."""
    try:
        numeric = int(score)
    except (TypeError, ValueError):
        numeric = 1
    numeric = max(1, min(5, numeric))
    return round(numeric / 5.0, 2)


def skill_level_label(value: float) -> str:
    """Human-readable proficiency label for a 0.0-1.0 assessment score."""
    if value <= 0.0:
        return "None"
    if value <= 0.40:
        return "Beginner"
    if value <= 0.70:
        return "Intermediate"
    if value <= 0.90:
        return "Advanced"
    return "Expert"


def assess_skills(responses: Dict[str, int]) -> Dict[str, float]:
    """Convert raw 1-5 question responses into a canonical skill_state dict."""
    skill_state: Dict[str, float] = {}
    for skill, score in responses.items():
        norm_skill = normalize_text(canonical_skill(skill))
        if not norm_skill:
            continue
        skill_state[norm_skill] = calculate_skill_level(score)
    return skill_state


def build_student_state(
    profile: Dict[str, Any],
    assessment_responses: Dict[str, int],
) -> Dict[str, Any]:
    return {
        "profile": profile,
        "skill_state": assess_skills(assessment_responses),
    }


def get_assessment_summary(skill_state: Dict[str, float]) -> Dict[str, Any]:
    if not skill_state:
        return {
            "skills_assessed": 0,
            "average_level": 0.0,
            "strongest_skill": "",
            "focus_skill": "",
            "skills": {},
        }

    avg = sum(skill_state.values()) / len(skill_state)
    strongest = max(skill_state.items(), key=lambda kv: kv[1])[0]
    weakest = min(skill_state.items(), key=lambda kv: kv[1])[0]

    return {
        "skills_assessed": len(skill_state),
        "average_level": round(avg, 2),
        "strongest_skill": canonical_skill(strongest),
        "focus_skill": canonical_skill(weakest),
        "skills": dict(skill_state),
    }
