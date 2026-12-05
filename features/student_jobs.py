"""
SkillSetu - Student Jobs Experience

Student-facing wrapper around the shared live job fetcher and matching engine.
Properly normalizes dict or dataclass profiles, avoids the 1%-to-100% score
conversion bug, and provides shared target-role & UI filtering helpers.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Tuple

from core.matching_engine import matching_engine
from core.profile import normalize_profile
from core.roles import normalize_text, title_matches_role
from data.jobs import fetch_jobs

logger = logging.getLogger(__name__)


def get_student_jobs(profile: Any) -> List[Dict[str, Any]]:
    """Fetch live jobs from the data source; returns [] on provider failure."""
    try:
        jobs = fetch_jobs(profile)
        return jobs if isinstance(jobs, list) else []
    except Exception as exc:
        logger.warning("Failed to fetch student jobs: %s", exc)
        return []


def match_student_jobs(
    profile: Any,
    opportunities: List[Dict[str, Any]] | None = None,
) -> List[Dict[str, Any]]:
    """Rank opportunities against a student profile using core.matching_engine."""
    if opportunities is None:
        opportunities = get_student_jobs(profile)
    if not opportunities:
        return []

    try:
        normalized = normalize_profile(profile)
        results = matching_engine(normalized, opportunities)
        return results if isinstance(results, list) else []
    except Exception as exc:
        logger.warning("Student job matching failed: %s", exc)
        return []


def format_job_result(result: Dict[str, Any]) -> Dict[str, Any]:
    """Convert a shared matching result into a clean student-facing structure."""
    opportunity = result.get("opportunity", {})
    score = result.get("score", 0)

    # Only treat float values strictly in (0, 1) as decimal ratios; integers 0..100 are percentages.
    if isinstance(score, float) and 0.0 < score < 1.0:
        match_percentage = round(score * 100)
    elif isinstance(score, (int, float)):
        match_percentage = max(0, min(100, round(score)))
    else:
        match_percentage = 0

    return {
        "title": opportunity.get("title", ""),
        "company": opportunity.get("company", ""),
        "location": opportunity.get("location", ""),
        "remote": bool(opportunity.get("remote", False)),
        "description": opportunity.get("description", ""),
        "tags": opportunity.get("tags", []),
        "match_percentage": match_percentage,
        "role_match": bool(result.get("role_match", False)),
        "matched_skills": result.get("matched_skills", []),
        "missing_skills": result.get("missing_skills", []),
        "reasons": result.get("reasons", []),
        "source": opportunity.get("source", ""),
        "fetched_at": opportunity.get("fetched_at", ""),
        "url": opportunity.get("url", ""),
    }


def get_student_job_results(
    profile: Any,
    opportunities: List[Dict[str, Any]] | None = None,
) -> List[Dict[str, Any]]:
    """Run the complete student job discovery and matching flow."""
    matched_results = match_student_jobs(profile, opportunities=opportunities)
    return [
        format_job_result(result)
        for result in matched_results
        if isinstance(result, dict)
    ]


def filter_student_jobs(
    jobs: List[Dict[str, Any]],
    keyword: str = "",
    minimum_score: int = 0,
    work_mode: str = "All",
) -> List[Dict[str, Any]]:
    """Filter formatted student job results by keyword, minimum score, and work mode."""
    norm_kw = normalize_text(keyword)
    filtered: List[Dict[str, Any]] = []

    for job in jobs or []:
        if job.get("match_percentage", 0) < minimum_score:
            continue

        if work_mode == "Remote" and not job.get("remote", False):
            continue
        if work_mode == "On-site" and job.get("remote", False):
            continue

        if norm_kw:
            searchable = normalize_text(
                " ".join(
                    [
                        job.get("title", ""),
                        job.get("company", ""),
                        job.get("location", ""),
                        " ".join(job.get("tags", []) or []),
                        " ".join(job.get("matched_skills", []) or []),
                    ]
                )
            )
            if norm_kw not in searchable:
                continue

        filtered.append(job)

    return filtered


def split_target_role_jobs(
    jobs: List[Dict[str, Any]],
    target_role: str,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Separate direct target-role title matches from exploratory live listings."""
    target_jobs: List[Dict[str, Any]] = []
    other_jobs: List[Dict[str, Any]] = []

    for job in jobs or []:
        if title_matches_role(job.get("title", ""), target_role):
            target_jobs.append(job)
        else:
            other_jobs.append(job)

    return target_jobs, other_jobs
