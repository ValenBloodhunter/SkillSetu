"""
SkillSetu - Live Job Data Source

Fetches live jobs from the Arbeitnow public API and normalizes them into
the shared SkillSetu opportunity format. Ranking and profile relevance
remain strictly inside core/matching_engine.py.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
import re
from typing import Any, Dict, List

import requests

logger = logging.getLogger(__name__)

ARBEITNOW_API = "https://www.arbeitnow.com/api/job-board-api"


def _clean_html(value: Any) -> str:
    """Convert HTML job descriptions into clean plain text."""
    if not value:
        return ""

    raw = str(value)
    try:
        from bs4 import BeautifulSoup

        return BeautifulSoup(raw, "html.parser").get_text(" ", strip=True)
    except Exception:
        # Lightweight regex fallback when BeautifulSoup is unavailable
        stripped = re.sub(r"<[^>]+>", " ", raw)
        return " ".join(stripped.split()).strip()


def _normalize_tags(tags: Any) -> List[str]:
    """Normalize job tags into a clean list of strings."""
    if not tags:
        return []
    if isinstance(tags, list):
        return [str(tag).strip() for tag in tags if str(tag).strip()]
    cleaned = str(tags).strip()
    return [cleaned] if cleaned else []


def _normalize_job(job: Dict[str, Any]) -> Dict[str, Any]:
    """Convert an Arbeitnow payload item into the SkillSetu opportunity contract."""
    return {
        "id": job.get("slug") or job.get("id") or "",
        "slug": job.get("slug") or "",
        "title": job.get("title") or "Untitled Opportunity",
        "company": job.get("company_name") or job.get("company") or "Not specified",
        "location": job.get("location") or "Not specified",
        "remote": bool(job.get("remote", False)),
        "description": _clean_html(job.get("description", "")),
        "tags": _normalize_tags(job.get("tags", [])),
        "url": job.get("url") or "",
        "source": "Arbeitnow Live API",
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "experience": "",
    }


def fetch_jobs(profile: Any = None, timeout: int = 10) -> List[Dict[str, Any]]:
    """
    Fetch live jobs from Arbeitnow without premature profile filtering.

    Profile relevance is evaluated by core.matching_engine.matching_engine().
    """
    del profile  # Intentionally unused here; ranking happens in core/matching_engine.py

    try:
        response = requests.get(
            ARBEITNOW_API,
            timeout=timeout,
            headers={"User-Agent": "SkillSetu/2.0"},
        )
        response.raise_for_status()
        payload = response.json()
        raw_jobs = payload.get("data", [])

        normalized_jobs: List[Dict[str, Any]] = []
        for job in raw_jobs:
            if not isinstance(job, dict):
                continue
            try:
                normalized = _normalize_job(job)
                if normalized.get("title"):
                    normalized_jobs.append(normalized)
            except Exception:
                continue

        return normalized_jobs

    except Exception as exc:
        logger.warning("Live job fetch failed: %s", exc)
        return []
