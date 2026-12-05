"""
SkillSetu - Shared Profile Model

Normalizes and validates Student and Livelihood profiles into one common
structure used by the matching engine, roadmap engine, and feature wrappers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, List


VALID_PERSONAS = {"student", "livelihood"}


@dataclass
class Profile:
    persona: str
    name: str = ""
    location: str = ""
    language: str = ""
    education: str = ""
    skills: List[str] = field(default_factory=list)
    target_role: str = ""
    experience: str = ""
    work_preference: str = ""


def _read(obj: Any, key: str, default: Any = "") -> Any:
    if obj is None:
        return default
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def normalize_profile(profile: Any) -> Profile:
    """
    Convert a dict, Profile, or LivelihoodProfile into the shared Profile format.
    """
    if isinstance(profile, Profile):
        raw_skills = profile.skills
        return Profile(
            persona=str(profile.persona).strip().lower(),
            name=str(profile.name).strip(),
            location=str(profile.location).strip(),
            language=str(profile.language).strip(),
            education=str(profile.education).strip(),
            skills=sorted({str(s).strip().lower() for s in raw_skills if str(s).strip()}),
            target_role=str(profile.target_role).strip(),
            experience=str(profile.experience).strip(),
            work_preference=str(profile.work_preference).strip(),
        )

    persona = str(_read(profile, "persona", "")).strip().lower()
    if not persona and hasattr(profile, "is_bpl"):
        persona = "livelihood"

    raw_skills = _read(profile, "skills", []) or []
    if isinstance(raw_skills, str):
        raw_skills = [s.strip() for s in raw_skills.split(",")]

    return Profile(
        persona=persona,
        name=str(_read(profile, "name", "")).strip(),
        location=str(_read(profile, "location", "")).strip(),
        language=str(_read(profile, "language", "")).strip(),
        education=str(_read(profile, "education", "")).strip(),
        skills=sorted({str(skill).strip().lower() for skill in raw_skills if str(skill).strip()}),
        target_role=str(_read(profile, "target_role", "")).strip(),
        experience=str(_read(profile, "experience", "")).strip(),
        work_preference=str(_read(profile, "work_preference", "")).strip(),
    )


def validate_profile(profile: Any) -> bool:
    """Validate that a profile has a supported persona."""
    normalized = normalize_profile(profile)
    return normalized.persona in VALID_PERSONAS
