"""
SkillSetu - Student Mock Interview Agent

Handles role-specific interview question generation (Gemini + rich local
fallback bank with difficulty levels and non-repeating rotation) and
structured answer evaluation.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from core.llm import evaluate_interview, generate_interview_question
from core.roles import normalize_text, resolve_role_key


# Difficulty-graded role question bank used whenever Gemini is unavailable
# or when the student picks directly from the curated practice bank.
INTERVIEW_QUESTIONS: Dict[str, Dict[str, List[str]]] = {
    "data analyst": {
        "beginner": [
            "What is the difference between INNER JOIN and LEFT JOIN in SQL, and when would you use each?",
            "How would you handle missing or duplicate values in a sales dataset?",
            "What is the difference between a metric and a dimension in reporting?",
            "How would you use Excel PivotTables to summarize monthly revenue by region?",
        ],
        "intermediate": [
            "A dashboard shows conversion dropped 18% week-over-week. How do you investigate the root cause?",
            "Explain how window functions like ROW_NUMBER() and RANK() differ from GROUP BY in SQL.",
            "How do you explain a statistically insignificant A/B test result to a non-technical stakeholder?",
        ],
        "advanced": [
            "Design a KPI framework and Power BI star-schema data model for a subscription marketplace.",
            "How would you detect and account for seasonality and selection bias in cohort retention analysis?",
        ],
    },
    "data scientist": {
        "beginner": [
            "Explain the bias-variance trade-off in machine learning with a practical example.",
            "When would you choose median over mean when summarizing a skewed dataset?",
            "Why do we split data into training, validation, and test sets?",
        ],
        "intermediate": [
            "Your binary classifier has 96% accuracy on a fraud dataset with 1% fraud. Why is that misleading and what metrics would you use?",
            "How do you prevent data leakage during feature engineering and cross-validation?",
        ],
        "advanced": [
            "Walk through how you would design, evaluate, and monitor a churn-prediction model in production.",
            "How would you diagnose and mitigate concept drift after deploying a model?",
        ],
    },
    "machine learning engineer": {
        "beginner": [
            "What is overfitting and what practical techniques can reduce it?",
            "Explain the difference between feature scaling via standardization vs. min-max normalization.",
        ],
        "intermediate": [
            "How do you package and serve a trained model reproducibly so training and inference features match?",
            "How would you optimize an ML inference endpoint that is exceeding its latency budget?",
        ],
        "advanced": [
            "Design an end-to-end automated retraining and canary deployment pipeline for a recommendation model.",
        ],
    },
    "ai engineer": {
        "beginner": [
            "What is Retrieval-Augmented Generation (RAG) and why is it useful for grounded AI applications?",
            "What factors affect prompt reliability and token cost when calling an LLM API?",
        ],
        "intermediate": [
            "How would you evaluate a RAG pipeline for faithfulness and retrieval recall?",
            "How do you handle structured JSON outputs and API fallbacks safely in an LLM-backed app?",
        ],
        "advanced": [
            "Design a guardrailed multi-step AI assistant that stays grounded in verified external sources.",
        ],
    },
    "software engineer": {
        "beginner": [
            "What is the difference between a list, a tuple, and a dictionary in Python, and when should you use each?",
            "How do you systematically debug a program that produces unexpected output?",
            "Explain what a REST API is and what HTTP status codes 200, 400, 404, and 500 mean.",
            "Why is Git branching important when collaborating on a codebase?",
        ],
        "intermediate": [
            "Compare hash tables and balanced trees for lookup performance and ordering requirements.",
            "How would you design unit and integration tests for a service that calls an external API?",
        ],
        "advanced": [
            "Design a rate-limited API service that remains resilient when a downstream dependency slows down.",
        ],
    },
    "web developer": {
        "beginner": [
            "What are the distinct responsibilities of HTML, CSS, and JavaScript in a web application?",
            "What happens step-by-step after a user enters a URL in a browser and presses Enter?",
            "How do CSS Flexbox and CSS Grid differ, and when do you reach for each?",
        ],
        "intermediate": [
            "How do you make a web application responsive and keyboard-accessible across screen sizes?",
            "How do you diagnose and fix a CORS error when fetching data from a backend API?",
        ],
        "advanced": [
            "How would you profile and optimize a slow React page suffering from unnecessary re-renders and large bundle size?",
        ],
    },
    "frontend developer": {
        "beginner": [
            "Explain the CSS box model and how box-sizing: border-box changes layout sizing.",
            "What is the difference between state and props in React?",
        ],
        "intermediate": [
            "How do you manage loading, empty, and error states cleanly when fetching remote API data in React?",
            "What accessibility checks do you perform before shipping a new form or modal component?",
        ],
        "advanced": [
            "Design a scalable component token system supporting theming, responsive breakpoints, and keyboard navigation.",
        ],
    },
    "backend developer": {
        "beginner": [
            "What is the difference between PUT and PATCH in REST APIs?",
            "Why do databases use primary keys, foreign keys, and indexes?",
        ],
        "intermediate": [
            "How would you diagnose and optimize a slow SQL query in a high-traffic API endpoint?",
            "Explain how you would implement pagination, input validation, and structured error responses.",
        ],
        "advanced": [
            "How would you design an idempotent webhook processor backed by a message queue?",
        ],
    },
    "full stack developer": {
        "beginner": [
            "Trace how a form submission travels from a browser UI through an API endpoint into a database and back.",
            "Why must input validation happen on both the client and the server?",
        ],
        "intermediate": [
            "How do you design an API contract so frontend and backend work can move in parallel safely?",
        ],
        "advanced": [
            "How would you architect authentication, session security, and zero-downtime schema migrations for a web app?",
        ],
    },
    "business analyst": {
        "beginner": [
            "How do you gather clear requirements from stakeholders who have vague initial goals?",
            "What is the difference between functional and non-functional requirements?",
        ],
        "intermediate": [
            "Two senior stakeholders disagree on feature scope before a deadline. How do you facilitate a decision?",
            "How would you measure whether a newly launched workflow actually solved the business problem?",
        ],
        "advanced": [
            "Walk through building a cost-benefit business case and KPI rollout plan for automating a manual operation.",
        ],
    },
    "cybersecurity analyst": {
        "beginner": [
            "Explain the CIA triad (Confidentiality, Integrity, Availability) with a real-world example.",
            "What is SQL injection and how do parameterized queries prevent it?",
        ],
        "intermediate": [
            "You see a spike in failed SSH logins followed by one successful login from an unfamiliar IP. What are your first steps?",
        ],
        "advanced": [
            "Design a defense-in-depth monitoring and incident-response plan for a public cloud web application.",
        ],
    },
    "cloud engineer": {
        "beginner": [
            "What is the difference between IaaS, PaaS, and SaaS? Give one example of each.",
            "Why is the principle of least privilege essential in cloud IAM?",
        ],
        "intermediate": [
            "How do you design a highly available web tier across multiple availability zones?",
        ],
        "advanced": [
            "How would you audit and reduce an unexpected 40% spike in monthly cloud compute and egress costs?",
        ],
    },
    "devops engineer": {
        "beginner": [
            "What problem do Docker containers solve compared to running apps directly on a host OS?",
            "What stages belong in a reliable CI/CD pipeline?",
        ],
        "intermediate": [
            "Explain blue-green vs. canary deployments and when you would choose each.",
        ],
        "advanced": [
            "How would you design observability (metrics, logs, traces) and rollback automation for microservices?",
        ],
    },
    "database administrator": {
        "beginner": [
            "What is database normalization, and when might you intentionally denormalize?",
            "What is the difference between a full backup and an incremental backup?",
        ],
        "intermediate": [
            "How do you use EXPLAIN / query plans to diagnose a full table scan?",
        ],
        "advanced": [
            "Design a disaster-recovery plan with clear RPO and RTO targets for a transactional PostgreSQL database.",
        ],
    },
    "marketing analyst": {
        "beginner": [
            "What is conversion rate and how does it relate to customer acquisition cost (CAC)?",
            "Which metrics would you track to evaluate an email or social campaign?",
        ],
        "intermediate": [
            "Campaign clicks rose 25% but signups dropped 15%. How would you investigate?",
        ],
        "advanced": [
            "Compare last-touch attribution with multi-touch attribution and explain their trade-offs.",
        ],
    },
}


def _resolve_bank_key(role: str) -> str:
    norm = normalize_text(role)
    if norm in INTERVIEW_QUESTIONS:
        return norm
    resolved = resolve_role_key(norm)
    if resolved in INTERVIEW_QUESTIONS:
        return resolved
    return ""


def get_role_question_bank(
    role: str,
    difficulty: Optional[str] = None,
) -> List[str]:
    """Return the curated question bank for a role (optionally filtered by difficulty)."""
    bank_key = _resolve_bank_key(role)
    if not bank_key:
        return []

    role_map = INTERVIEW_QUESTIONS[bank_key]
    if difficulty:
        diff = normalize_text(difficulty)
        if diff in role_map:
            return list(role_map[diff])

    combined: List[str] = []
    for level in ("beginner", "intermediate", "advanced"):
        combined.extend(role_map.get(level, []))
    return combined


def _fallback_question(
    role: str,
    difficulty: str = "beginner",
    previous_questions: Optional[List[str]] = None,
) -> str:
    """Return a non-repeating deterministic question matching role and difficulty."""
    seen = {q.strip().lower() for q in (previous_questions or []) if q}

    # Try exact difficulty first, then broaden to all difficulties for the role
    candidates = get_role_question_bank(role, difficulty=difficulty)
    for q in candidates:
        if q.strip().lower() not in seen:
            return q

    all_role_qs = get_role_question_bank(role)
    for q in all_role_qs:
        if q.strip().lower() not in seen:
            return q

    if candidates:
        return candidates[len(seen) % len(candidates)]
    if all_role_qs:
        return all_role_qs[len(seen) % len(all_role_qs)]

    display_role = role.strip() or "professional"
    generic_bank = [
        f"Walk through a practical problem you would expect to solve as a {display_role}, and explain your approach.",
        f"Describe a key skill required for a {display_role} role and how you would apply it to a real scenario.",
        f"How do you prioritize tasks and verify the quality of your work as a {display_role}?",
    ]
    return generic_bank[len(seen) % len(generic_bank)]


def get_interview_question(
    role: str,
    difficulty: str = "beginner",
    previous_questions: Optional[List[str]] = None,
) -> str:
    """
    Generate a role- and difficulty-specific interview question.
    Uses Gemini when available; cleanly falls back to the curated question bank.
    """
    clean_role = str(role or "").strip() or "General Professional"
    clean_diff = normalize_text(difficulty) or "beginner"

    try:
        question = generate_interview_question(
            role=clean_role,
            difficulty=clean_diff,
            avoid_questions=previous_questions,
        )
        if question and isinstance(question, str) and question.strip():
            return question.strip()
    except Exception:
        pass

    return _fallback_question(
        clean_role,
        difficulty=clean_diff,
        previous_questions=previous_questions,
    )


def _normalize_feedback(feedback: Dict[str, Any]) -> Dict[str, Any]:
    """Ensure evaluation feedback strictly matches the UI contract."""
    score = feedback.get("score", 0)
    try:
        score = int(float(score))
    except (TypeError, ValueError):
        score = 0
    score = max(0, min(100, score))

    def _as_list(val: Any) -> List[str]:
        if isinstance(val, str):
            return [val.strip()] if val.strip() else []
        if isinstance(val, list):
            return [str(x).strip() for x in val if str(x).strip()]
        return []

    return {
        "score": score,
        "strengths": _as_list(feedback.get("strengths", [])),
        "issues": _as_list(feedback.get("issues", [])),
        "missing_points": _as_list(feedback.get("missing_points", [])),
        "improved_answer": str(feedback.get("improved_answer", "")).strip(),
        "next_action": str(feedback.get("next_action", "")).strip(),
        "used_llm": bool(feedback.get("used_llm", False)),
    }


def evaluate_student_answer(
    question: str,
    answer: str,
    role: str,
) -> Dict[str, Any]:
    """Evaluate a student's interview answer and return structured feedback."""
    clean_question = str(question or "").strip()
    clean_answer = str(answer or "").strip()
    clean_role = str(role or "").strip() or "General Professional"

    if not clean_question:
        return {
            "score": 0,
            "strengths": [],
            "issues": ["No interview question was provided."],
            "missing_points": [],
            "improved_answer": "",
            "next_action": "Generate or select an interview question first.",
            "used_llm": False,
        }

    if not clean_answer:
        return {
            "score": 0,
            "strengths": [],
            "issues": ["No answer was provided."],
            "missing_points": [
                "Answer the question directly.",
                "Explain your step-by-step reasoning.",
                "Include a relevant example where possible.",
            ],
            "improved_answer": (
                "Start with a clear direct answer, walk through your reasoning, "
                "and finish with one concrete example."
            ),
            "next_action": "Write 3-5 focused sentences addressing the question.",
            "used_llm": False,
        }

    feedback = evaluate_interview(
        question=clean_question,
        answer=clean_answer,
        role=clean_role,
    )
    return _normalize_feedback(feedback)


def run_interview_turn(
    role: str,
    question: str,
    answer: str,
) -> Dict[str, Any]:
    """Process one complete mock-interview turn."""
    return {
        "role": role,
        "question": question,
        "answer": answer,
        "feedback": evaluate_student_answer(question=question, answer=answer, role=role),
    }
