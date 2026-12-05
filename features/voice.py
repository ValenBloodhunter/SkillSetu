"""
SkillSetu - Multilingual Voice & Text Assistant

Sarvam AI pipeline (lazy-imported so missing SDK/keys never break app startup):
    Audio -> Sarvam Speech-to-Text (Saaras)
    Text  -> SkillSetu Grounded Guidance (Gemini + deterministic fallback)
    Text  -> Sarvam Translation (Telugu / Hindi / English)
    Text  -> Sarvam Text-to-Speech (Bulbul)

Also supports a seamless text-only mode when no microphone or Sarvam API key
is configured.
"""

from __future__ import annotations

import base64
import logging
import os
import tempfile
from typing import Any, Dict, List, Optional

from core.llm import generate_assistance

logger = logging.getLogger(__name__)

LANGUAGE_CODES: Dict[str, str] = {
    "Telugu": "te-IN",
    "English": "en-IN",
    "Hindi": "hi-IN",
}

DEFAULT_STT_MODEL = "saaras:v3"
DEFAULT_TTS_MODEL = "bulbul:v3"


def _read_config(key: str, default: str = "") -> str:
    try:
        import streamlit as st

        val = st.secrets.get(key)
        if val:
            return str(val).strip()
    except Exception:
        pass
    return os.getenv(key, default).strip()


def _get_api_key() -> str:
    return _read_config("SARVAM_API_KEY", "")


def is_voice_available() -> bool:
    """Return True if sarvamai is installed and SARVAM_API_KEY is configured."""
    if not _get_api_key():
        return False
    try:
        from sarvamai import SarvamAI  # noqa: F401
        return True
    except Exception:
        return False


def _client() -> Any:
    api_key = _get_api_key()
    if not api_key:
        raise RuntimeError(
            "SARVAM_API_KEY is missing. Add it to .streamlit/secrets.toml or environment variables."
        )
    try:
        from sarvamai import SarvamAI
    except ImportError as exc:
        raise RuntimeError(
            "The 'sarvamai' package is not installed. Run: pip install sarvamai"
        ) from exc

    return SarvamAI(api_subscription_key=api_key)


def language_code(language: str = "Telugu") -> str:
    return LANGUAGE_CODES.get(language, "te-IN")


# ============================================================
# SPEECH TO TEXT
# ============================================================

def speech_to_text(audio_bytes: bytes, suffix: str = ".wav") -> Dict[str, str]:
    """Convert recorded audio bytes into text via Sarvam Saaras."""
    if not audio_bytes:
        raise ValueError("No audio was provided.")

    client = _client()
    stt_model = _read_config("SARVAM_STT_MODEL", DEFAULT_STT_MODEL) or DEFAULT_STT_MODEL
    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as temp_file:
            temp_file.write(audio_bytes)
            temp_path = temp_file.name

        with open(temp_path, "rb") as audio_file:
            response = client.speech_to_text.transcribe(
                file=audio_file,
                model=stt_model,
                mode="transcribe",
            )

        return {
            "text": getattr(response, "transcript", "") or "",
            "language_code": getattr(response, "language_code", "") or "",
        }
    finally:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass


# ============================================================
# TRANSLATION
# ============================================================

def translate_text(text: str, target_language: str = "Telugu") -> str:
    """Translate text into Telugu, Hindi, or English via Sarvam AI."""
    clean = str(text or "").strip()
    if not clean:
        return ""

    target_code = language_code(target_language)
    if target_code == "en-IN":
        return clean

    client = _client()
    response = client.text.translate(
        input=clean,
        source_language_code="auto",
        target_language_code=target_code,
    )

    for attr in ("translated_text", "translation"):
        translated = getattr(response, attr, None)
        if translated:
            return str(translated).strip()

    return str(response)


# ============================================================
# TEXT TO SPEECH
# ============================================================

def text_to_speech(text: str, language: str = "Telugu") -> bytes:
    """Generate playable WAV bytes using Sarvam Bulbul."""
    clean = str(text or "").strip()
    if not clean:
        raise ValueError("Cannot generate speech from empty text.")

    tts_model = _read_config("SARVAM_TTS_MODEL", DEFAULT_TTS_MODEL) or DEFAULT_TTS_MODEL
    client = _client()
    response = client.text_to_speech.convert(
        text=clean[:2200],
        language_code=language_code(language),
        model=tts_model,
        speaker="shubh",
        output_audio_codec="wav",
    )

    audios = getattr(response, "audios", None)
    if not audios:
        raise RuntimeError("Sarvam returned no audio.")

    return base64.b64decode(audios[0])


# ============================================================
# GROUNDED LIVELIHOOD RESPONSE
# ============================================================

def _profile_attr(profile: Any, key: str, default: Any = "") -> Any:
    if profile is None:
        return default
    if isinstance(profile, dict):
        return profile.get(key, default)
    return getattr(profile, key, default)


def _build_context_snapshot(
    profile: Any = None,
    jobs: Optional[List[Dict[str, Any]]] = None,
    scheme_result: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    ctx: Dict[str, Any] = {}
    if profile is not None:
        ctx["profile"] = {
            "name": _profile_attr(profile, "name", ""),
            "location": _profile_attr(profile, "location", ""),
            "state": _profile_attr(profile, "state", ""),
            "occupation": _profile_attr(profile, "occupation", ""),
            "target_role": _profile_attr(profile, "target_role", ""),
            "skills": _profile_attr(profile, "skills", []),
        }
    if jobs:
        ctx["loaded_jobs_count"] = len(jobs)
        ctx["top_jobs"] = [
            {
                "title": j.get("opportunity", {}).get("title", j.get("title", "")),
                "score": j.get("score", j.get("match_percentage", 0)),
            }
            for j in jobs[:3]
        ]
    if scheme_result and scheme_result.get("retrieved"):
        ctx["recommended_schemes"] = [
            {
                "name": s.get("scheme_name", ""),
                "fit_label": s.get("fit_label", ""),
                "fit_score": s.get("fit_score", 0),
            }
            for s in scheme_result["retrieved"][:3]
        ]
    return ctx


def build_livelihood_voice_response(
    user_text: str,
    profile: Any = None,
    jobs: Optional[List[Dict[str, Any]]] = None,
    scheme_result: Optional[Dict[str, Any]] = None,
    language: str = "English",
    use_llm: bool = True,
) -> str:
    """
    Build a grounded livelihood guidance response.

    Uses Gemini with the user's actual profile, loaded jobs, and schemes when
    available; otherwise uses a fast, deterministic multilingual keyword responder.
    """
    question = str(user_text or "").strip()
    if not question:
        return "Please ask me about jobs, your skills, or government schemes."

    if profile is None:
        return (
            "Please save your SkillSetu profile first. "
            "Then I can guide you about matching jobs, skills, and government schemes."
        )

    if use_llm:
        context = _build_context_snapshot(profile=profile, jobs=jobs, scheme_result=scheme_result)
        llm_reply = generate_assistance(question, language=language, context=context)
        if llm_reply:
            return llm_reply

    question_lower = question.lower()
    name = _profile_attr(profile, "name", "there") or "there"
    target_role = _profile_attr(profile, "target_role", "")
    location = _profile_attr(profile, "location", "") or _profile_attr(profile, "state", "your area")
    skills = _profile_attr(profile, "skills", []) or []

    # Scheme intent (English + Telugu + Hindi)
    if any(
        word in question_lower
        for word in (
            "scheme", "government", "yojana", "benefit", "subsidy", "bpl", "loan",
            "పథకం", "పథకాలు", "ప్రభుత్వ",
            "योजना", "सरकारी", "लाभ", "सहायता",
        )
    ):
        recommended = (scheme_result or {}).get("retrieved", [])
        if recommended:
            top = recommended[0]
            return (
                f"{name}, SkillSetu found {len(recommended)} relevant schemes for your profile in {location}. "
                f"The top match is {top.get('scheme_name', 'a government scheme')} "
                f"({top.get('fit_label', 'Possible fit')}, {top.get('fit_score', 0)}% profile fit). "
                "Open the Government Schemes tab to review details and verify official eligibility on myScheme."
            )
        return (
            f"{name}, open the Government Schemes tab and select Find Government Schemes "
            f"to search live myScheme recommendations for your profile in {location}. "
            "Always verify final eligibility on the official myScheme link."
        )

    # Job / work intent (English + Telugu + Hindi)
    if any(
        word in question_lower
        for word in (
            "job", "work", "opportunity", "salary", "vacancy", "hiring",
            "ఉద్యోగ", "పని",
            "नौकरी", "काम", "रोजगार",
        )
    ):
        role_text = target_role or "your preferred role"
        if jobs:
            top_title = jobs[0].get("opportunity", {}).get("title", jobs[0].get("title", "live listings"))
            return (
                f"{name}, SkillSetu has already ranked {len(jobs)} live opportunities for {role_text}. "
                f"The highest-ranked listing is {top_title}. "
                "Open the Opportunities tab to filter by keyword, work mode, or minimum match score."
            )
        return (
            f"{name}, SkillSetu can search live opportunities for {role_text} and rank them "
            f"using your skills and location ({location}). Open the Opportunities tab to search."
        )

    # Skill intent (English + Telugu + Hindi)
    if any(
        word in question_lower
        for word in (
            "skill", "skills", "learn", "training", "course",
            "నైపుణ్యం", "నైపుణ్యాలు", "నేర్చు",
            "कौशल", "सीखना", "प्रशिक्षण",
        )
    ):
        skill_text = ", ".join(skills) if skills else "no skills entered yet"
        return (
            f"{name}, your saved skills are: {skill_text}. "
            f"Your target role is {target_role or 'not set yet'}. "
            "You can update your skills in the My Profile tab to refine job and scheme recommendations."
        )

    return (
        f"Hello {name}. I am your SkillSetu assistant. "
        "Ask me about live jobs, your skills, or government schemes available for your profile."
    )


# ============================================================
# COMPLETE VOICE & TEXT TURNS
# ============================================================

def process_voice_turn(
    audio_bytes: bytes,
    profile: Any = None,
    preferred_language: str = "Telugu",
    suffix: str = ".wav",
    jobs: Optional[List[Dict[str, Any]]] = None,
    scheme_result: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Full audio pipeline: STT -> Guidance -> Translation -> TTS."""
    stt = speech_to_text(audio_bytes, suffix=suffix)
    user_text = stt["text"]

    # If Gemini is available, generate directly in preferred_language; otherwise translate deterministic English
    raw_response = build_livelihood_voice_response(
        user_text,
        profile=profile,
        jobs=jobs,
        scheme_result=scheme_result,
        language=preferred_language,
    )

    try:
        localized_response = translate_text(raw_response, target_language=preferred_language)
    except Exception:
        localized_response = raw_response

    audio_response = text_to_speech(localized_response, language=preferred_language)

    return {
        "transcript": user_text,
        "detected_language": stt.get("language_code", ""),
        "response_text": localized_response,
        "audio_bytes": audio_response,
    }


def process_text_turn(
    user_text: str,
    profile: Any = None,
    preferred_language: str = "Telugu",
    jobs: Optional[List[Dict[str, Any]]] = None,
    scheme_result: Optional[Dict[str, Any]] = None,
    synthesize_audio: bool = True,
) -> Dict[str, Any]:
    """
    Text-input fallback pipeline so users without a microphone (or without
    SARVAM_API_KEY) can still converse with SkillSetu cleanly.
    """
    response_text = build_livelihood_voice_response(
        user_text,
        profile=profile,
        jobs=jobs,
        scheme_result=scheme_result,
        language=preferred_language,
    )

    audio_bytes: Optional[bytes] = None
    if is_voice_available():
        try:
            response_text = translate_text(response_text, target_language=preferred_language)
        except Exception as exc:
            logger.debug("Sarvam translation skipped: %s", exc)

        if synthesize_audio:
            try:
                audio_bytes = text_to_speech(response_text, language=preferred_language)
            except Exception as exc:
                logger.debug("Sarvam TTS skipped: %s", exc)

    return {
        "transcript": str(user_text or "").strip(),
        "detected_language": language_code(preferred_language),
        "response_text": response_text,
        "audio_bytes": audio_bytes,
    }
