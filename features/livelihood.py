"""
SkillSetu - Livelihood Backend

Shared opportunities pipeline:
    LivelihoodProfile -> Live Jobs -> Shared core.matching_engine()

Government schemes pipeline:
    LivelihoodProfile -> Live myScheme -> Profile-Fit Evaluation
                      -> ChromaDB RAG -> Combined Ranked Recommendations

IMPORTANT:
Scheme fit scores represent profile relevance only — never a guarantee
of official government eligibility.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import logging
from typing import Any, Dict, List, Optional

from core.matching_engine import matching_engine
from core.retrieval import index_schemes, retrieve_schemes
from core.roles import contains_word_phrase, normalize_text
from data.jobs import fetch_jobs
from data.schemes import INDIAN_STATES, fetch_schemes

logger = logging.getLogger(__name__)

INDIAN_STATES_AND_UTS: List[str] = list(INDIAN_STATES)


# ============================================================
# PROFILE
# ============================================================

@dataclass
class LivelihoodProfile:
    name: str
    location: str
    persona: str = "livelihood"

    skills: List[str] = field(default_factory=list)
    education: str = ""
    occupation: str = ""
    target_role: str = ""

    experience: str = "Fresher"
    work_preference: str = "local"
    language: str = "Telugu"

    age: int = 25
    gender: str = "Male"
    state: str = "Andhra Pradesh"
    residence: str = "Rural"
    caste: str = "General"

    disability: str = "No"
    minority: str = "No"
    is_student: bool = False

    employment_status: str = "Unemployed"
    marital_status: str = "Never Married"

    is_bpl: bool = False
    is_economic_distress: bool = False

    annual_family_income: int = 0
    annual_parent_income: int = 0


def create_livelihood_profile(
    name: str,
    location: str,
    skills: Any,
    education: str = "",
    occupation: str = "",
    target_role: str = "",
    experience: str = "Fresher",
    work_preference: str = "local",
    language: str = "Telugu",
    age: int = 25,
    gender: str = "Male",
    state: str = "Andhra Pradesh",
    residence: str = "Rural",
    caste: str = "General",
    disability: str = "No",
    minority: str = "No",
    is_student: bool = False,
    employment_status: str = "Unemployed",
    marital_status: str = "Never Married",
    is_bpl: bool = False,
    is_economic_distress: bool = False,
    annual_family_income: int = 0,
    annual_parent_income: int = 0,
) -> LivelihoodProfile:
    if isinstance(skills, str):
        raw_skills = [s.strip() for s in skills.split(",")]
    else:
        raw_skills = list(skills or [])

    clean_skills = [str(s).strip() for s in raw_skills if str(s).strip()]

    return LivelihoodProfile(
        persona="livelihood",
        name=str(name).strip(),
        location=str(location).strip(),
        skills=clean_skills,
        education=str(education).strip(),
        occupation=str(occupation).strip(),
        target_role=str(target_role).strip(),
        experience=str(experience).strip() or "Fresher",
        work_preference=str(work_preference).strip() or "local",
        language=str(language).strip() or "Telugu",
        age=max(14, min(100, int(age))),
        gender=str(gender).strip() or "Male",
        state=str(state).strip() or "Andhra Pradesh",
        residence=str(residence).strip() or "Rural",
        caste=str(caste).strip() or "General",
        disability=str(disability).strip() or "No",
        minority=str(minority).strip() or "No",
        is_student=bool(is_student),
        employment_status=str(employment_status).strip() or "Unemployed",
        marital_status=str(marital_status).strip() or "Never Married",
        is_bpl=bool(is_bpl),
        is_economic_distress=bool(is_economic_distress),
        annual_family_income=max(0, int(annual_family_income or 0)),
        annual_parent_income=max(0, int(annual_parent_income or 0)),
    )


# ============================================================
# LIVE OPPORTUNITIES
# ============================================================

def get_livelihood_opportunities(
    profile: Optional[LivelihoodProfile],
    limit: int = 30,
    opportunities: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """Fetch live opportunities and rank via the shared matching engine."""
    if profile is None:
        return []

    jobs = opportunities
    if jobs is None:
        try:
            jobs = fetch_jobs(profile)
        except Exception as exc:
            logger.warning("Live job retrieval failed: %s", exc)
            return []

    if not jobs:
        return []

    try:
        ranked = matching_engine(profile, jobs)
    except Exception as exc:
        logger.warning("Shared matching engine failed: %s", exc)
        return []

    return ranked[:limit]


# ============================================================
# MYSCHEME PROFILE ADAPTER
# ============================================================

def build_myscheme_profile(profile: Optional[LivelihoodProfile]) -> Dict[str, Any]:
    if profile is None:
        return {}

    data = asdict(profile)
    data["isStudent"] = profile.is_student
    data["employmentStatus"] = profile.employment_status
    data["maritalStatus"] = profile.marital_status
    data["isBpl"] = profile.is_bpl
    data["isEconomicDistress"] = profile.is_economic_distress
    data["annualFamilyIncome"] = profile.annual_family_income
    data["annualParentIncome"] = profile.annual_parent_income
    return data


# ============================================================
# SCHEME PROFILE-FIT ENGINE
# ============================================================

def _scheme_full_text(scheme: Dict[str, Any]) -> str:
    fields = (
        "scheme_name", "name", "description", "eligibility_signals",
        "benefits", "application_info", "category", "state",
    )
    return normalize_text(" ".join(str(scheme.get(f, "")) for f in fields if scheme.get(f)))


def evaluate_scheme_fit(
    scheme: Dict[str, Any],
    profile: LivelihoodProfile,
) -> Dict[str, Any]:
    """
    Score a live myScheme result against a livelihood profile for relevance.
    Explicitly reports relevance signals and verification warnings — never
    legal eligibility guarantees.
    """
    text = _scheme_full_text(scheme)
    score = 40
    reasons: List[str] = []
    warnings: List[str] = []

    # --- State / National scope ---
    profile_state = normalize_text(profile.state)
    scheme_state = normalize_text(scheme.get("state", ""))
    national_values = {"", "all india", "india", "central", "national", "central government"}

    if scheme_state in national_values:
        score += 6
        reasons.append("Applies broadly across India (no conflicting state restriction detected).")
    elif profile_state and (profile_state in scheme_state or scheme_state in profile_state):
        score += 15
        reasons.append(f"State scope aligns with {profile.state}.")
    else:
        score -= 25
        warnings.append(
            f"Scheme appears specific to {scheme.get('state')} rather than {profile.state}."
        )

    # --- Occupation & Livelihood Group ---
    occupation = normalize_text(profile.occupation)
    if occupation and contains_word_phrase(text, occupation):
        score += 15
        reasons.append(f"Mentions your occupation ({profile.occupation}).")

    occupation_groups = {
        "farmer": ["farmer", "farmers", "agriculture", "agricultural", "farming", "crop", "cultivation", "kisan"],
        "driver": ["driver", "driving", "transport", "vehicle", "commercial vehicle"],
        "artisan": ["artisan", "artisans", "handicraft", "handloom", "craft", "weaver", "craftsperson"],
        "fisher": ["fisher", "fisherman", "fisheries", "fishing"],
        "worker": ["worker", "labour", "labor", "wage worker", "unorganised worker", "unorganized worker", "shram"],
    }

    profile_terms = " ".join(
        [
            normalize_text(profile.occupation),
            normalize_text(profile.target_role),
            " ".join(normalize_text(s) for s in profile.skills),
        ]
    )

    occupation_group_match = False
    for group, terms in occupation_groups.items():
        if any(contains_word_phrase(profile_terms, t) for t in terms) and any(
            contains_word_phrase(text, t) for t in terms
        ):
            occupation_group_match = True
            score += 10
            reasons.append(f"Aligns with your {group}-related livelihood.")
            break

    # --- Skills ---
    matched_skills = [skill for skill in profile.skills if contains_word_phrase(text, skill)]
    if matched_skills:
        score += min(12, 4 * len(matched_skills))
        reasons.append(f"Matches profile skills: {', '.join(matched_skills)}.")

    # --- Rural residence ---
    if normalize_text(profile.residence) == "rural":
        rural_terms = ["rural", "village", "gram", "agriculture", "farmer", "panchayat"]
        if any(contains_word_phrase(text, t) for t in rural_terms):
            score += 8
            reasons.append("Includes rural livelihood support matching your residence.")

    # --- Employment status ---
    employment = normalize_text(profile.employment_status)
    if employment in {"unemployed", "daily wage worker"}:
        emp_terms = ["unemployed", "employment", "livelihood", "skill development", "training", "self employment", "self-employment", "rozgar"]
        if any(contains_word_phrase(text, t) for t in emp_terms):
            score += 8
            reasons.append("Supports employment, skill training, or self-employment.")
    elif "self" in employment:
        if any(contains_word_phrase(text, t) for t in ("entrepreneur", "micro enterprise", "mudra", "self-employment", "self employment", "msme", "business loan")):
            score += 10
            reasons.append("Includes micro-enterprise or self-employment support.")

    # --- Age signals ---
    senior_terms = ["senior citizen", "old age", "elderly", "above 60"]
    if any(contains_word_phrase(text, t) for t in senior_terms):
        if profile.age >= 60:
            score += 12
            reasons.append("Includes senior-citizen support matching your age.")
        else:
            score -= 18
            warnings.append("Scheme appears focused on senior citizens (60+).")

    # --- BPL / Low Income / Economic Distress ---
    bpl_terms = ["bpl", "below poverty line", "economically weaker", "low income", "poor families", "ews"]
    if (profile.is_bpl or (0 < profile.annual_family_income <= 250000)) and any(
        contains_word_phrase(text, t) for t in bpl_terms
    ):
        score += 12
        reasons.append("Contains low-income / BPL support signals matching your profile.")

    distress_terms = ["economic distress", "destitute", "penury", "extreme hardship", "financial assistance"]
    if profile.is_economic_distress and any(contains_word_phrase(text, t) for t in distress_terms):
        score += 10
        reasons.append("Contains financial-distress relief signals.")

    # --- Student-focused schemes ---
    student_terms = ["student", "students", "scholarship", "education scholarship"]
    if any(contains_word_phrase(text, t) for t in student_terms):
        if profile.is_student:
            score += 15
            reasons.append("Student / scholarship support matches your profile.")
        else:
            score -= 18
            warnings.append("Scheme appears student-focused while your profile marks you as not currently a student.")

    # --- Disability-focused schemes ---
    disability_terms = ["person with disability", "persons with disabilities", "disabled person", "disability", "divyang", "pwd"]
    if any(contains_word_phrase(text, t) for t in disability_terms):
        if normalize_text(profile.disability) == "yes":
            score += 15
            reasons.append("Disability-support signals match your profile.")
        else:
            score -= 25
            warnings.append("Scheme appears disability-focused; verify applicability.")

    # --- Minority-focused schemes ---
    minority_terms = ["minority", "minorities", "minority community"]
    if any(contains_word_phrase(text, t) for t in minority_terms):
        if normalize_text(profile.minority) == "yes":
            score += 12
            reasons.append("Minority-community support matches your profile.")
        else:
            score -= 20
            warnings.append("Scheme appears minority-community focused; verify applicability.")

    # --- Women-specific schemes ---
    female_terms = ["women only", "woman only", "for women", "female beneficiary", "women beneficiaries", "girl child"]
    if any(contains_word_phrase(text, t) for t in female_terms):
        gender = normalize_text(profile.gender)
        if gender == "female":
            score += 12
            reasons.append("Women-focused support aligns with your profile.")
        elif gender == "male":
            score -= 30
            warnings.append("Scheme appears women-specific while your profile gender is Male.")

    # --- Specialist occupation mismatch dampening ---
    artisan_terms = occupation_groups["artisan"]
    if any(contains_word_phrase(text, t) for t in artisan_terms) and not any(
        contains_word_phrase(profile_terms, t) for t in artisan_terms
    ):
        score -= 15
        warnings.append("Scheme appears artisan/handicraft focused, which is not listed in your profile.")

    farmer_terms = occupation_groups["farmer"]
    if any(contains_word_phrase(text, t) for t in farmer_terms) and not any(
        contains_word_phrase(profile_terms, t) for t in farmer_terms
    ):
        score -= 10
        warnings.append("Scheme appears agriculture/farmer focused, which is not listed in your profile.")

    score = max(0, min(100, score))
    if score >= 70:
        fit_label = "Strong fit"
    elif score >= 45:
        fit_label = "Possible fit"
    else:
        fit_label = "Weak fit"

    if not reasons:
        reasons.append("Returned by live myScheme for the submitted profile.")

    return {
        "fit_score": score,
        "fit_label": fit_label,
        "fit_reasons": reasons,
        "fit_warnings": warnings,
        "matched_skills": matched_skills,
        "occupation_group_match": occupation_group_match,
    }


def _scheme_to_retrieved_item(
    scheme: Dict[str, Any],
    profile: Optional[LivelihoodProfile] = None,
) -> Dict[str, Any]:
    scheme_name = scheme.get("scheme_name") or scheme.get("name") or "Government Scheme"
    description = scheme.get("description") or ""
    eligibility = scheme.get("eligibility_signals") or ""
    benefits = scheme.get("benefits") or ""
    application_info = scheme.get("application_info") or ""

    parts: List[str] = []
    if description:
        parts.append(description)
    if eligibility:
        parts.append(f"Eligibility: {eligibility}")
    if benefits:
        parts.append(f"Benefits: {benefits}")
    if application_info:
        parts.append(f"Application: {application_info}")

    text = "\n\n".join(parts) or "Live government scheme returned by the official myScheme portal."

    item: Dict[str, Any] = {
        "scheme_name": scheme_name,
        "text": text,
        "description": description,
        "eligibility_signals": eligibility,
        "benefits": benefits,
        "application_info": application_info,
        "source": scheme.get("source", "myScheme"),
        "url": scheme.get("url", ""),
        "state": scheme.get("state", ""),
        "category": scheme.get("category", ""),
        "fetched_at": scheme.get("fetched_at", ""),
        "ranking_method": "profile_fit",
    }

    if profile is not None:
        item.update(evaluate_scheme_fit(scheme, profile))

    return item


def _rank_live_schemes(
    schemes: List[Dict[str, Any]],
    profile: LivelihoodProfile,
) -> List[Dict[str, Any]]:
    ranked: List[Dict[str, Any]] = []
    seen = set()

    for scheme in schemes:
        url = str(scheme.get("url", "")).strip()
        name = str(scheme.get("scheme_name", scheme.get("name", ""))).strip()
        identity = url or name.lower()
        if not identity or identity in seen:
            continue
        seen.add(identity)
        ranked.append(_scheme_to_retrieved_item(scheme, profile=profile))

    ranked.sort(key=lambda item: item.get("fit_score", 0), reverse=True)
    return ranked


def _find_live_scheme(
    rag_item: Dict[str, Any],
    schemes: List[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    rag_url = normalize_text(rag_item.get("url", ""))
    rag_name = normalize_text(rag_item.get("scheme_name", ""))

    for scheme in schemes:
        live_url = normalize_text(scheme.get("url", ""))
        live_name = normalize_text(scheme.get("scheme_name", scheme.get("name", "")))
        if rag_url and live_url and rag_url == live_url:
            return scheme
        if rag_name and live_name and rag_name == live_name:
            return scheme
    return None


def get_livelihood_schemes(
    profile: Optional[LivelihoodProfile],
    limit: int = 5,
    schemes_override: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """
    Retrieve live myScheme results, evaluate profile fit, index into ChromaDB,
    and combine profile relevance with semantic RAG ranking.
    """
    result: Dict[str, Any] = {
        "schemes": [],
        "retrieved": [],
        "all_ranked": [],
        "indexed_chunks": 0,
        "error": "",
        "ranking_method": "",
    }

    if profile is None:
        result["error"] = "Create your livelihood profile first."
        return result

    try:
        myscheme_profile = build_myscheme_profile(profile)
    except Exception as exc:
        result["error"] = f"Could not prepare myScheme profile: {exc}"
        return result

    if schemes_override is not None:
        schemes = list(schemes_override)
    else:
        try:
            schemes = fetch_schemes(myscheme_profile)
        except Exception as exc:
            logger.warning("myScheme retrieval failed: %s", exc)
            result["error"] = f"Live myScheme retrieval failed: {exc}"
            return result

    result["schemes"] = schemes
    if not schemes:
        result["error"] = (
            "myScheme returned no live schemes right now. "
            "Check your network connection and Playwright Chromium installation, or try again shortly."
        )
        return result

    all_ranked = _rank_live_schemes(schemes, profile)
    result["all_ranked"] = all_ranked
    result["retrieved"] = all_ranked[:limit]
    result["ranking_method"] = "profile_fit"

    # Attempt RAG indexing & semantic re-ranking (falls back cleanly to profile_fit)
    try:
        result["indexed_chunks"] = index_schemes(schemes)
    except Exception as exc:
        logger.info("RAG indexing unavailable, using profile-fit ranking: %s", exc)
        return result

    query_parts = [
        profile.occupation,
        profile.target_role,
        " ".join(profile.skills),
        profile.education,
        profile.state,
        profile.residence,
        profile.employment_status,
        "BPL" if profile.is_bpl else "",
        "economic distress" if profile.is_economic_distress else "",
        "student scholarship" if profile.is_student else "",
        "government scheme livelihood employment skill development financial assistance",
    ]
    query = " ".join(str(p).strip() for p in query_parts if str(p).strip())
    live_urls = [s.get("url", "") for s in schemes if s.get("url")]

    try:
        rag_results = retrieve_schemes(
            query,
            top_k=max(10, limit * 2),
            allowed_urls=live_urls,
        )
    except Exception as exc:
        logger.info("RAG retrieval unavailable, using profile-fit ranking: %s", exc)
        return result

    if not rag_results:
        return result

    combined: List[Dict[str, Any]] = []
    seen = set()

    for rag_index, rag_item in enumerate(rag_results):
        live_scheme = _find_live_scheme(rag_item, schemes)
        if live_scheme is None:
            continue

        item = _scheme_to_retrieved_item(live_scheme, profile=profile)
        identity = item.get("url") or item.get("scheme_name", "").lower()
        if identity in seen:
            continue
        seen.add(identity)

        rag_bonus = max(0, 15 - (rag_index * 2))
        item["rag_bonus"] = rag_bonus
        item["combined_score"] = min(100, item.get("fit_score", 0) + rag_bonus)
        item["ranking_method"] = "profile_fit_plus_rag"
        combined.append(item)

    for item in all_ranked:
        identity = item.get("url") or item.get("scheme_name", "").lower()
        if identity in seen:
            continue
        seen.add(identity)
        copy_item = dict(item)
        copy_item["rag_bonus"] = 0
        copy_item["combined_score"] = copy_item.get("fit_score", 0)
        combined.append(copy_item)

    combined.sort(
        key=lambda item: item.get("combined_score", item.get("fit_score", 0)),
        reverse=True,
    )

    result["all_ranked"] = combined
    recommended = [
        item for item in combined if item.get("fit_label") in {"Strong fit", "Possible fit"}
    ] or combined

    result["retrieved"] = recommended[:limit]
    result["ranking_method"] = "profile_fit_plus_rag"
    result["error"] = ""
    return result


# ============================================================
# PROFILE SUMMARY
# ============================================================

def get_livelihood_summary(profile: Optional[LivelihoodProfile]) -> Dict[str, Any]:
    if profile is None:
        return {}

    return {
        "name": profile.name,
        "location": profile.location,
        "state": profile.state,
        "age": profile.age,
        "gender": profile.gender,
        "residence": profile.residence,
        "education": profile.education or "Not specified",
        "occupation": profile.occupation or "Not specified",
        "target_role": profile.target_role or "Open to opportunities",
        "skills": ", ".join(profile.skills) if profile.skills else "No skills entered",
        "experience": profile.experience,
        "work_preference": profile.work_preference,
        "language": profile.language,
        "caste": profile.caste,
        "disability": profile.disability,
        "minority": profile.minority,
        "employment_status": profile.employment_status,
        "marital_status": profile.marital_status,
        "is_bpl": profile.is_bpl,
        "is_economic_distress": profile.is_economic_distress,
        "annual_family_income": profile.annual_family_income,
    }
