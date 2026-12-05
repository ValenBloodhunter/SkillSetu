# SkillSetu Architecture & Engineering Reference

## Design Principles

1. **One Shared Core, Two Distinct Journeys:** Both Student and Livelihood experiences share `core/profile.py`, `core/roles.py`, `core/matching_engine.py`, `core/roadmap_engine.py`, `core/retrieval.py`, and `core/llm.py`.
2. **Single Source of Truth for Roles & Skills (`core/roles.py`):** Assessment questions, roadmap target levels, learning milestones, skill aliases, and job-title role families all read from the same catalog so assessments and roadmaps never drift out of sync.
3. **Deterministic Core + Optional AI Enhancement:** Core matching scores, skill gaps, readiness scores, and scheme-fit heuristics are deterministic and reproducible. Gemini (`core/llm.py`) and Sarvam AI (`features/voice.py`) enrich coaching, interview evaluation, translation, and speech while degrading cleanly when offline or unconfigured.
4. **Source Transparency & Safety:** Live jobs and myScheme links always cite their source and fetch timestamp, scheme relevance is never labeled as guaranteed legal eligibility, and all UI HTML builders escape untrusted strings via `html.escape`.

---

## Module Contracts

### `core/profile.py`
- `Profile` dataclass shared across personas (`"student"` | `"livelihood"`).
- `normalize_profile(profile)` safely accepts a `dict`, `Profile`, or `LivelihoodProfile` and returns a clean `Profile` instance with lowercased deduplicated skills.
- `validate_profile(profile)` enforces valid persona values.

### `core/matching_engine.py`
Ranks opportunities against any normalized profile using weighted scoring:

| Signal | Weight | Details |
|---|---:|---|
| Skill Match | 0.40 | Matches user skills against opportunity tags plus whole-word skills extracted from title/description (blends 70% opportunity coverage + 30% user-skill coverage). |
| Target Role Fit | 0.25 | Checks job title against `core/roles.py` role families (neutral `0.5` if no target role specified). |
| Location Compatibility | 0.15 | Matches city/region substring or remote compatibility. |
| Experience Compatibility | 0.10 | Compares experience buckets (`entry` / `mid` / `senior`), inferring hints from titles when feed metadata is blank; weight re-normalizes cleanly when unknown. |
| Work Preference | 0.10 | Handles `Any` (`1.0`), `Remote`, `Hybrid`, and `Local`/`On-site`. |

### `core/roadmap_engine.py`
- Accepts skill states expressed as text (`"none"`..`"expert"`), integer levels (`0`..`4`), or normalized floats (`0.0`..`1.0`).
- Calculates `priority = (gap / 4.0) * importance`, maps to `High` / `Medium` / `Low` bands, estimates learning weeks, attaches hands-on milestones, and computes weighted `readiness_percentage`.

### `data/schemes.py` & `core/retrieval.py`
- `data/schemes.py` validates that every link resolves to an official `https://*.myscheme.gov.in/schemes/...` URL.
- `_parse_scheme_html()` strips navigation/header/footer noise and extracts Overview, Benefits, Eligibility, Application Process, and State/All-India scope.
- `core/retrieval.py` chunks and upserts scheme documents into ChromaDB (`.skillsetu_chroma/`, gitignored), caps `n_results` to `collection.count()`, and scopes retrieval with `allowed_urls` so stale entries from previous profiles never pollute current results.

### `core/llm.py`
- Reads `GEMINI_API_KEY` and optional `GEMINI_MODEL` (default `gemini-2.5-flash`) from `st.secrets` first, then `os.environ`.
- Lazily imports `google-genai` so missing packages never crash imports.
- Uses JSON response mode + robust object extraction for `evaluate_interview()`.

### `ui/theme.py` & `ui/components.py`
- Implements the **SkillSetu** visual identity: river-mist stone canvas (`#F3F5F7`), bridge indigo (`#173F5F`), marigold brass (`#C97A16`), forest emerald (`#1B7A5A`), `Bricolage Grotesque` display typography, `Plus Jakarta Sans` UI copy with tabular numerals, and the signature **Setu Bridge Progress Stepper**.
