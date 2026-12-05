"""
SkillSetu - Gemini LLM Service Layer

Provides AI-enhanced capabilities with clean deterministic fallbacks:
- Interview question generation
- Structured interview feedback
- Natural-language roadmap coaching
- Grounded job-match explanations
- Multilingual career & livelihood assistance

Reads GEMINI_API_KEY and optional GEMINI_MODEL from Streamlit secrets
or environment variables. Never crashes if google-genai is absent.
"""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "gemini-2.5-flash"


def _read_config(key: str, default: str = "") -> str:
    """Read a secret/config value from Streamlit secrets first, then os.environ."""
    try:
        import streamlit as st

        value = st.secrets.get(key)
        if value:
            return str(value).strip()
    except Exception:
        pass

    return os.getenv(key, default).strip()


def _get_model_name() -> str:
    return _read_config("GEMINI_MODEL", DEFAULT_MODEL) or DEFAULT_MODEL


def is_llm_available() -> bool:
    """Return True if google-genai is importable and GEMINI_API_KEY is configured."""
    if not _read_config("GEMINI_API_KEY"):
        return False
    try:
        from google import genai  # noqa: F401
        return True
    except Exception:
        return False


def _get_client() -> Optional[Any]:
    """Create a Gemini client using GEMINI_API_KEY from secrets or environment."""
    api_key = _read_config("GEMINI_API_KEY")
    if not api_key:
        return None

    try:
        from google import genai

        return genai.Client(api_key=api_key)
    except Exception as exc:
        logger.debug("Gemini client initialization unavailable: %s", exc)
        return None


def _generate(
    prompt: str,
    model_name: Optional[str] = None,
    expect_json: bool = False,
) -> Optional[str]:
    """Generate text via Gemini, returning None if unavailable or on error."""
    client = _get_client()
    if client is None:
        return None

    model = model_name or _get_model_name()
    try:
        kwargs: Dict[str, Any] = {
            "model": model,
            "contents": prompt,
        }
        if expect_json:
            try:
                from google.genai import types

                kwargs["config"] = types.GenerateContentConfig(
                    response_mime_type="application/json"
                )
            except Exception:
                pass

        response = client.models.generate_content(**kwargs)
        text = getattr(response, "text", None)
        if text:
            return text.strip()
    except Exception as exc:
        logger.warning("Gemini generation failed (%s): %s", model, exc)
        return None

    return None


def _extract_json_object(text: str) -> Optional[Dict[str, Any]]:
    """Robustly extract a JSON object from raw LLM output."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        cleaned = cleaned.strip()

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except (json.JSONDecodeError, TypeError, ValueError):
        pass

    match = re.search(r"\{.*\}", cleaned, flags=re.DOTALL)
    if match:
        try:
            parsed = json.loads(match.group(0))
            if isinstance(parsed, dict):
                return parsed
        except (json.JSONDecodeError, TypeError, ValueError):
            pass

    return None


def generate_interview_question(
    role: str,
    difficulty: str = "beginner",
    avoid_questions: Optional[list[str]] = None,
) -> Optional[str]:
    """
    Generate one role-specific interview question using Gemini.

    Returns None when Gemini is unavailable so callers can cleanly use
    their role-specific deterministic question bank.
    """
    avoid_block = ""
    if avoid_questions:
        listed = "\n".join(f"- {q}" for q in avoid_questions[-5:])
        avoid_block = f"\nDo NOT repeat or closely paraphrase these previous questions:\n{listed}\n"

    prompt = f"""
You are a technical interviewer for a career guidance platform.

Target role: {role}
Difficulty: {difficulty}
{avoid_block}
Generate exactly ONE practical interview question.

Requirements:
- Specific to the target role and difficulty level.
- Do not include the answer, preamble, or numbering.
- Keep it concise (1-2 sentences).
"""
    return _generate(prompt)


def evaluate_interview(
    question: str,
    answer: str,
    role: str,
) -> Dict[str, Any]:
    """Evaluate a mock interview answer using Gemini with deterministic fallback."""
    prompt = f"""
You are evaluating a mock interview answer for a career guidance app.

Target role: {role}

Question:
{question}

Candidate answer:
{answer}

Return ONLY valid JSON with exactly these fields:
{{
    "score": <integer from 0 to 100>,
    "strengths": [<specific strengths>],
    "issues": [<specific gaps or weaknesses>],
    "missing_points": [<concrete concepts/details missing>],
    "improved_answer": "<a concise, strong example answer>",
    "next_action": "<one concrete practice step>"
}}

Rules:
- Be specific to the question, candidate answer, and role.
- Never claim the candidate is certified or formally qualified.
"""
    result = _generate(prompt, expect_json=True)
    if result:
        parsed = _extract_json_object(result)
        required_fields = {
            "score",
            "strengths",
            "issues",
            "missing_points",
            "improved_answer",
            "next_action",
        }
        if parsed and required_fields.issubset(parsed.keys()):
            try:
                parsed["score"] = max(0, min(100, int(float(parsed["score"]))))
                parsed["used_llm"] = True
                return parsed
            except (TypeError, ValueError):
                pass

    return _fallback_interview_feedback(question, answer, role)


def _fallback_interview_feedback(
    question: str,
    answer: str,
    role: str,
) -> Dict[str, Any]:
    """
    Transparent heuristic fallback when Gemini is unavailable.
    Scores based on directness, topical overlap with the question,
    reasoning cues, concrete example cues, and depth.
    """
    answer_text = answer.strip()
    if not answer_text:
        return {
            "score": 0,
            "strengths": [],
            "issues": ["No answer was provided."],
            "missing_points": ["Provide a direct answer to the question."],
            "improved_answer": (
                f"For this {role} question, start with a clear direct answer, "
                "walk through your reasoning step by step, and close with one concrete example."
            ),
            "next_action": "Write 3-5 sentences answering the question with one specific example.",
            "used_llm": False,
        }

    words = re.findall(r"[a-zA-Z0-9+#/]+", answer_text.lower())
    word_count = len(words)

    stopwords = {
        "the", "and", "for", "with", "that", "this", "from", "would", "what",
        "how", "when", "your", "you", "are", "into", "about", "between", "have",
        "use", "used", "using", "can", "will", "should", "could", "explain",
    }
    question_terms = {
        w for w in re.findall(r"[a-zA-Z0-9+#/]+", question.lower())
        if len(w) > 2 and w not in stopwords
    }
    answer_terms = set(words)
    overlap = sorted(question_terms & answer_terms)

    has_reasoning = any(
        cue in answer_text.lower()
        for cue in ("because", "first", "then", "step", "therefore", "trade-off", "compare", "check", "verify")
    )
    has_example = any(
        cue in answer_text.lower()
        for cue in ("example", "instance", "project", "e.g.", "such as", "case", "scenario", "dataset")
    )

    score = 20
    strengths: list[str] = []
    issues: list[str] = []
    missing_points: list[str] = []

    if word_count >= 45:
        score += 25
        strengths.append("Provided a thorough, well-developed explanation.")
    elif word_count >= 20:
        score += 18
        strengths.append("Covered the core idea at a reasonable level of detail.")
    elif word_count >= 10:
        score += 10
        issues.append("The answer is brief; add a bit more technical depth.")
    else:
        issues.append("The answer is too short to demonstrate clear reasoning.")

    if overlap:
        overlap_ratio = len(overlap) / max(1, len(question_terms))
        score += min(25, round(overlap_ratio * 35))
        strengths.append(f"Directly addressed key concepts from the prompt ({', '.join(overlap[:4])}).")
    else:
        issues.append("The response does not clearly reference key terms from the question.")
        missing_points.append("Tie your explanation directly back to what the question asks.")

    if has_reasoning:
        score += 15
        strengths.append("Included structured reasoning or step-by-step logic.")
    else:
        missing_points.append("Walk through your step-by-step reasoning (first, next, why).")

    if has_example:
        score += 15
        strengths.append("Grounded the explanation with a concrete example or scenario.")
    else:
        missing_points.append("Include one specific real-world or project example.")

    score = max(10, min(90, score))

    if not strengths:
        strengths.append("Attempted to respond directly to the prompt.")
    if not issues:
        issues.append("Adding measurable outcomes or edge cases would elevate this answer further.")
    if not missing_points:
        missing_points.append("Mention one edge case or trade-off you would watch out for.")

    return {
        "score": score,
        "strengths": strengths,
        "issues": issues,
        "missing_points": missing_points,
        "improved_answer": (
            f"For a {role} role, open by directly answering the core question, "
            "explain your step-by-step approach (including trade-offs or validation checks), "
            "and close with a concrete example showing the outcome."
        ),
        "next_action": (
            "Refine your answer using the Direct Answer -> Steps -> Concrete Example pattern "
            "(configure GEMINI_API_KEY for full AI-graded feedback)."
        ),
        "used_llm": False,
    }


def explain_roadmap(role: str, roadmap: Dict[str, Any]) -> str:
    """Explain a deterministic roadmap in clear, motivating coaching language."""
    prompt = f"""
Explain this career learning roadmap to a student targeting: {role}

Roadmap JSON:
{json.dumps(roadmap, indent=2)}

Cover concisely:
1. Which 1-2 skills to tackle first and why.
2. How the milestones connect into a realistic study sequence.
3. One immediate action they can take this week.

Rules:
- Do not change the priorities or invent requirements not in the JSON.
- Keep it practical and under 180 words.
"""
    result = _generate(prompt)
    if result:
        return result

    items = roadmap.get("roadmap", [])
    readiness = roadmap.get("readiness_percentage", 0)
    if not items:
        return (
            f"Your assessed skills already meet all defined targets for {role} "
            f"({readiness}% readiness). Focus on portfolio projects and mock interviews."
        )

    first = items[0]
    second_note = (
        f" Once comfortable, move on to {items[1]['skill']} ({items[1]['current_level']} to {items[1]['target_level']})."
        if len(items) > 1
        else ""
    )
    return (
        f"You are currently at {readiness}% readiness for {role}. "
        f"Start with {first['skill']} ({first['current_level']} -> {first['target_level']}, "
        f"{first.get('priority_band', 'High')} priority): {first.get('milestone', 'start with focused hands-on practice')}."
        f"{second_note}"
    )


def explain_job(job: Dict[str, Any], profile: Any) -> str:
    """Explain an opportunity using only supplied job and profile data."""
    profile_data = profile if isinstance(profile, dict) else vars(profile)
    prompt = f"""
Explain this job opportunity to a candidate using ONLY the supplied facts.

Candidate:
{json.dumps(profile_data, indent=2, default=str)}

Job:
{json.dumps(job, indent=2, default=str)}

Give a concise 3-bullet summary:
- Why this role fits (or partially fits)
- Strongest matching skills
- Biggest skill gap to prepare before applying

Do not invent facts absent from the supplied JSON.
"""
    result = _generate(prompt)
    if result:
        return result

    title = job.get("title", "this role")
    matched = job.get("matched_skills", [])
    missing = job.get("missing_skills", [])
    score = job.get("match_percentage", job.get("score", 0))

    matched_txt = ", ".join(matched) if matched else "none explicitly listed"
    missing_txt = ", ".join(missing[:5]) if missing else "no major listed gaps"
    return (
        f"**{title}** scores **{score}%** against your profile. "
        f"Matching skills: {matched_txt}. "
        f"Skills to strengthen before applying: {missing_txt}."
    )


def generate_assistance(
    message: str,
    language: str = "English",
    context: Optional[Dict[str, Any]] = None,
) -> Optional[str]:
    """Provide grounded multilingual career/livelihood assistance via Gemini."""
    context_block = ""
    if context:
        context_block = f"\nGrounded user context (use ONLY these facts when referring to user profile/jobs/schemes):\n{json.dumps(context, indent=2, default=str)}\n"

    prompt = f"""
You are SkillSetu, a helpful career and livelihood guidance assistant in India.

Respond in {language}.
{context_block}
User message:
{message}

Guidelines:
- Give a concise, practical, respectful response (under 120 words).
- Never invent government scheme eligibility guarantees or fake job openings.
- If referring to government schemes, remind the user to verify official eligibility on myScheme.
"""
    return _generate(prompt)
