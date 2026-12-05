"""
SkillSetu - Shared Opportunity Matching Engine

Evaluates live opportunities against either a Student or Livelihood profile.
Accepts Profile dataclasses, LivelihoodProfile dataclasses, or raw dicts.
"""

from __future__ import annotations

from typing import Any, Dict, List, Set, Tuple

from core.profile import Profile, normalize_profile
from core.roles import (
    canonical_skill,
    contains_word_phrase,
    extract_skills_from_text,
    normalize_text,
    title_matches_role,
)


def _normalize_skills(skills: Any) -> Set[str]:
    """Convert raw skills into a set of normalized canonical skill keys."""
    if not skills:
        return set()
    if isinstance(skills, str):
        skills = [s.strip() for s in skills.split(",")]

    result: Set[str] = set()
    for skill in skills:
        canon = normalize_text(canonical_skill(skill))
        if canon:
            result.add(canon)
    return result


def _opportunity_skills(opportunity: Dict[str, Any]) -> Set[str]:
    """
    Collect opportunity skills from explicit tags plus recognizable
    skills extracted from title/description when tags are sparse/generic.
    """
    generic_tags = {
        "remote", "full-time", "full time", "part-time", "part time",
        "contract", "freelance", "internship", "intern", "hybrid", "onsite",
        "on-site", "permanent", "temporary", "entry-level", "senior", "junior",
    }

    tag_skills = {
        skill
        for skill in _normalize_skills(opportunity.get("tags", []))
        if skill not in generic_tags
    }

    extracted = _normalize_skills(
        extract_skills_from_text(
            f"{opportunity.get('title', '')} {opportunity.get('description', '')}"
        )
    )

    return tag_skills | extracted


def _skill_match(profile_skills: Any, opportunity: Dict[str, Any]) -> Tuple[float, List[str], List[str]]:
    """Calculate skill match between 0.0 and 1.0."""
    user_skills = _normalize_skills(profile_skills)
    opp_skills = _opportunity_skills(opportunity)

    # Also check direct whole-word mentions of any custom user skill in title/tags/description
    searchable = f"{opportunity.get('title', '')} {' '.join(opportunity.get('tags', []) or [])} {opportunity.get('description', '')}"
    direct_hits = {
        skill
        for skill in user_skills
        if skill not in opp_skills and contains_word_phrase(searchable, skill)
    }
    combined_opp_skills = opp_skills | direct_hits

    if not combined_opp_skills:
        return 0.0, [], []

    matched = sorted(user_skills & combined_opp_skills)
    missing = sorted(combined_opp_skills - user_skills)

    # Blend coverage of opportunity requirements with coverage of user skills
    # so large job descriptions with 10 tags don't unfairly zero-out a 3-skill match.
    opp_coverage = len(matched) / len(combined_opp_skills)
    user_coverage = len(matched) / len(user_skills) if user_skills else 0.0
    score = min(1.0, 0.70 * opp_coverage + 0.30 * user_coverage)

    return score, matched, missing


def _role_match(profile: Profile, opportunity: Dict[str, Any]) -> float:
    """Calculate target-role title alignment between 0.0 and 1.0."""
    target_role = normalize_text(profile.target_role)
    if not target_role:
        return 0.5  # Neutral when user has not specified a target role

    title = str(opportunity.get("title", ""))
    if title_matches_role(title, target_role):
        return 1.0

    # Partial credit if target role words appear in tags or description
    tags_text = " ".join(opportunity.get("tags", []) or [])
    if contains_word_phrase(tags_text, target_role):
        return 0.5

    return 0.0


def _location_match(profile: Profile, opportunity: Dict[str, Any]) -> float:
    """Calculate location compatibility between 0.0 and 1.0."""
    profile_location = normalize_text(profile.location)
    opportunity_location = normalize_text(opportunity.get("location", ""))
    remote = bool(opportunity.get("remote", False))
    preference = normalize_text(profile.work_preference)

    if remote and preference in {"remote", "any", ""}:
        return 1.0

    if not profile_location or not opportunity_location:
        return 0.0

    if profile_location in opportunity_location or opportunity_location in profile_location:
        return 1.0

    return 0.0


def _infer_opportunity_experience(opportunity: Dict[str, Any]) -> str:
    """Return explicit experience or infer a level from title/tags."""
    explicit = normalize_text(opportunity.get("experience", ""))
    if explicit:
        return explicit

    text = normalize_text(
        f"{opportunity.get('title', '')} {' '.join(opportunity.get('tags', []) or [])}"
    )
    if any(contains_word_phrase(text, w) for w in ("intern", "internship", "trainee", "graduate", "junior", "entry-level", "entry level", "fresher")):
        return "junior"
    if any(contains_word_phrase(text, w) for w in ("senior", "sr.", "lead", "principal", "staff", "head of", "director", "architect")):
        return "senior"
    return ""


def _experience_bucket(exp_text: str) -> str:
    exp = normalize_text(exp_text)
    if not exp:
        return ""
    if exp in {"beginner", "entry", "entry-level", "fresher", "junior", "0-1 years", "intern", "graduate"}:
        return "entry"
    if exp in {"1-3 years", "mid", "mid-level", "intermediate"}:
        return "mid"
    if exp in {"3+ years", "3-5 years", "5+ years", "senior", "lead"}:
        return "senior"
    return exp


def _experience_match(profile: Profile, opportunity: Dict[str, Any]) -> Tuple[float, bool]:
    """
    Calculate experience compatibility between 0.0 and 1.0.
    Returns (score, known) so missing feed metadata doesn't distort weights.
    """
    profile_bucket = _experience_bucket(profile.experience)
    opp_bucket = _experience_bucket(_infer_opportunity_experience(opportunity))

    if not profile_bucket or not opp_bucket:
        return 0.0, False

    if profile_bucket == opp_bucket:
        return 1.0, True

    # Mid-level candidates can stretch into entry or senior partially
    if {profile_bucket, opp_bucket} in ({"entry", "mid"}, {"mid", "senior"}):
        return 0.5, True

    return 0.0, True


def _preference_match(profile: Profile, opportunity: Dict[str, Any]) -> float:
    """Calculate work-preference compatibility between 0.0 and 1.0."""
    preference = normalize_text(profile.work_preference)
    if not preference or preference == "any":
        return 1.0

    remote = bool(opportunity.get("remote", False))
    opportunity_location = normalize_text(opportunity.get("location", ""))
    title_desc = normalize_text(
        f"{opportunity.get('title', '')} {opportunity_location} {' '.join(opportunity.get('tags', []) or [])}"
    )

    if preference == "remote":
        return 1.0 if remote else 0.0

    if preference == "hybrid":
        if "hybrid" in title_desc:
            return 1.0
        return 0.5 if remote else 0.3

    if preference in {"local", "onsite", "on-site"}:
        return 1.0 if not remote else 0.25

    if preference in opportunity_location:
        return 1.0

    return 0.0


def matching_engine(profile: Any, opportunities: List[Dict[str, Any]] | None) -> List[Dict[str, Any]]:
    """
    Rank opportunities against a profile (dict, Profile, or LivelihoodProfile).

    Weighted scoring (re-normalized cleanly when experience metadata is absent):
        0.40 * skill_match
        0.25 * role_match
        0.15 * location_match
        0.10 * experience_match (when known)
        0.10 * preference_match
    """
    normalized_profile = normalize_profile(profile)
    results: List[Dict[str, Any]] = []

    for opportunity in opportunities or []:
        if not isinstance(opportunity, dict):
            continue

        skill_score, matched_skills, missing_skills = _skill_match(
            normalized_profile.skills,
            opportunity,
        )
        role_score = _role_match(normalized_profile, opportunity)
        location_score = _location_match(normalized_profile, opportunity)
        experience_score, experience_known = _experience_match(normalized_profile, opportunity)
        preference_score = _preference_match(normalized_profile, opportunity)

        weight_total = 0.40 + 0.25 + 0.15 + 0.10 + (0.10 if experience_known else 0.0)
        raw_total = (
            0.40 * skill_score
            + 0.25 * role_score
            + 0.15 * location_score
            + 0.10 * preference_score
            + (0.10 * experience_score if experience_known else 0.0)
        )
        total_score = raw_total / weight_total if weight_total > 0 else 0.0

        reasons: List[str] = []
        if role_score == 1.0 and normalized_profile.target_role:
            reasons.append(f"Title aligns with target role ({normalized_profile.target_role})")
        if matched_skills:
            reasons.append(f"Matched skills: {', '.join(matched_skills)}")
        if missing_skills:
            preview = ", ".join(missing_skills[:6])
            reasons.append(f"Skills to build: {preview}")
        if location_score == 1.0:
            reasons.append(
                "Remote-friendly role"
                if opportunity.get("remote")
                else f"Location matches {normalized_profile.location}"
            )
        if experience_known and experience_score >= 0.5:
            reasons.append("Experience level is compatible")
        if preference_score == 1.0:
            reasons.append("Work preference matches")

        results.append(
            {
                "opportunity": opportunity,
                "score": round(total_score * 100),
                "role_match": role_score == 1.0,
                "matched_skills": matched_skills,
                "missing_skills": missing_skills,
                "reasons": reasons,
            }
        )

    results.sort(
        key=lambda item: (
            item["score"],
            len(item["matched_skills"]),
            1 if item["role_match"] else 0,
        ),
        reverse=True,
    )

    return results
