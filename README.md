# 🌉 SkillSetu

**AI Career & Livelihood Guidance Platform — From where you are to where you can go.**

SkillSetu unifies two real-world career journeys — **Students** and **Livelihood Workers** — on top of one shared profile, matching, skill-gap, retrieval, and AI guidance architecture.

---

## What SkillSetu Does

### 1. Student Career Studio
- **Editable Profile & 1-Click Demo:** Set target role, skills, education, experience, and work preference (or load the built-in Priya demo profile in one click).
- **Dynamic Skill Check:** Automatically builds a role-specific 1–5 confidence check aligned 1:1 with the roadmap engine's required skills.
- **Live Job Opportunities:** Fetches live openings from the Arbeitnow API, ranks them via the shared matching engine (combining skill extraction, target-role title fit, location, experience inference, and work preference), separates direct target-role matches from broader listings, and offers on-demand match breakdowns.
- **Adaptive Learning Roadmap:** Computes a weighted readiness percentage, ordered skill gaps with High / Medium / Low priority badges, realistic weekly estimates, concrete hands-on milestones, an AI/local coaching summary, and an interactive **Before vs. After Skill Simulator** (with Apply/Discard).
- **Mock Interview Studio:** Generates non-repeating role- and difficulty-specific interview questions (via Gemini or a curated 15-role local bank), evaluates responses with structured strengths/issues/missing points/improved framing, and tracks session history.

### 2. Livelihood & Schemes Hub
- **Comprehensive Profile:** Supports all 28 Indian States & 8 Union Territories, demographic & scheme attributes, skills, occupation, and preferred language (Telugu, Hindi, English), plus a 1-click Ravi demo profile.
- **Live Work Opportunities:** Uses the same shared `core/matching_engine.py` with strict job-title validation so unrelated roles are never mislabeled as direct target-role recommendations.
- **Live Government Scheme Discovery (`myScheme` + ChromaDB RAG):** Queries the official myScheme portal live using Playwright, parses structured Overview / Benefits / Eligibility / Application sections, evaluates transparent profile-fit relevance (with verification warnings — never claiming guaranteed legal eligibility), indexes chunks in ChromaDB, and blends profile fit with scoped semantic retrieval.
- **Multilingual Voice & Chat Assistant:** Powered by Sarvam AI (Saaras STT, Translation, Bulbul TTS) for Telugu, Hindi, and English audio — plus an instant text chat mode grounded in your saved profile, fetched jobs, and scheme results when no microphone or Sarvam API key is configured.

---

## Architecture Overview

```text
                         ┌──────────────────────────────┐
                         │      Streamlit Frontend      │
                         │  app.py + ui/ + livelihood_ui│
                         └──────────────┬───────────────┘
                                        │
                    ┌───────────────────┴───────────────────┐
                    ▼                                       ▼
          Student Experience                      Livelihood Experience
    (student, student_jobs,                     (livelihood, livelihood_ui,
     student_roadmap, interview)                           voice)
                    │                                       │
                    └───────────────────┬───────────────────┘
                                        ▼
                       ┌────────────────────────────────┐
                       │      Shared SkillSetu Core     │
                       │  profile · roles · matching    │
                       │  roadmap · retrieval · llm     │
                       └───────┬────────────────┬───────┘
                               ▼                ▼
                      data/jobs.py       data/schemes.py
                   (Arbeitnow Live)    (Live myScheme Portal)
```

For full module contracts, scoring formulas, and fallback guarantees, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## Project Structure

```text
SkillSetu/
├── app.py                        # Main Streamlit entrypoint, sidebar rail & persona router
├── requirements.txt              # Python dependencies
├── .streamlit/
│   ├── config.toml               # Native Streamlit theme configuration
│   └── secrets.toml.example      # Template for Gemini & Sarvam API keys
├── core/
│   ├── roles.py                  # Single source of truth: roles, canonical skills, milestones, families
│   ├── profile.py                # Shared Profile dataclass, normalization & validation
│   ├── matching_engine.py        # Shared weighted opportunity ranker (Student & Livelihood)
│   ├── roadmap_engine.py         # Deterministic skill-gap, readiness %, priority & milestone engine
│   ├── retrieval.py              # ChromaDB + Sentence Transformers RAG index & scoped retrieval
│   └── llm.py                    # Gemini service layer (st.secrets/env) + structured fallbacks
├── data/
│   ├── jobs.py                   # Arbeitnow live job API client & HTML sanitizer
│   └── schemes.py                # Live myScheme Playwright automation & structured HTML parser
├── features/
│   ├── student.py                # Student profile & dynamic skill assessment
│   ├── student_jobs.py           # Student job wrapper, filters & target-role splitting
│   ├── student_roadmap.py        # Roadmap adapter, what-if simulator & coaching helper
│   ├── interview.py              # Mock interview generator (non-repeating bank + Gemini) & evaluator
│   ├── livelihood.py             # Livelihood profile, scheme-fit engine & RAG ranking pipeline
│   ├── livelihood_ui.py          # Livelihood Hub Streamlit UI
│   └── voice.py                  # Sarvam AI STT/Translate/TTS + grounded multilingual text mode
├── ui/
│   ├── theme.py                  # Scoped CSS design system & typography
│   ├── components.py             # XSS-safe HTML builders (Bridge Stepper, cards, metrics, bars)
│   └── student_ui.py             # Student Career Studio Streamlit UI
├── docs/
│   └── ARCHITECTURE.md           # Detailed engineering & scoring reference
└── tests/
    ├── test_core_engines.py      # Unit tests for profile, roles, matching, roadmap & LLM helpers
    ├── test_features_and_data.py # Unit tests for data parsers, student, interview, livelihood & voice
    ├── test_retrieval.py         # Unit tests for RAG chunking & metadata contracts
    └── test_integration_contract.py # End-to-end Student/Livelihood contracts, XSS & compile checks
```

---

## Local Setup

### 1. Clone and create a virtual environment

```bash
git clone git@github.com:ValenBloodhunter/SkillSetu.git
cd SkillSetu
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
```

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt
```

If you want live `myScheme` portal automation via Playwright, install Chromium once:

```bash
playwright install chromium
```

### 3. Configure API secrets (optional — app runs cleanly with local fallbacks without keys)

Copy the example file:

```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

Add your keys to `.streamlit/secrets.toml` (or export them as environment variables):

```toml
GEMINI_API_KEY = "your-gemini-api-key"
SARVAM_API_KEY = "your-sarvam-api-key"

# Optional model overrides:
# GEMINI_MODEL = "gemini-2.5-flash"
# SARVAM_STT_MODEL = "saaras:v3"
# SARVAM_TTS_MODEL = "bulbul:v3"
```

Never commit `.streamlit/secrets.toml` — it is ignored by `.gitignore`.

### 4. Run the application

```bash
streamlit run app.py
```

---

## Running Tests

The test suite works with Python's built-in `unittest` (no extra plugins required) and with `pytest`:

```bash
python3 -m unittest discover -s tests -v
# or
pytest -v
```

---

## Honest Scope & Known Limitations

- **Job Feed Geography:** The current free live job feed (`Arbeitnow`) is primarily European/remote. SkillSetu explicitly discloses this in the UI and isolates the provider inside `data/jobs.py` so an India-focused provider (e.g., NCS, Adzuna India, or partner APIs) can be plugged in without changing ranking logic.
- **Scheme Eligibility Disclaimer:** Profile-fit scores and RAG rankings indicate **relevance**, not official government eligibility. Every scheme card links directly to its verified `myscheme.gov.in` page for official confirmation.
- **Graceful Degradation:** Without `GEMINI_API_KEY`, `SARVAM_API_KEY`, or Playwright Chromium, SkillSetu remains functional using deterministic interview banks, structured heuristic scoring, local coaching summaries, and multilingual text mode.
