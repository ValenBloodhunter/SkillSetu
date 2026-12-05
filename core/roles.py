"""
SkillSetu - Unified Role & Skill Catalog

Single source of truth shared across:
- Dynamic skill assessment (features/student.py)
- Adaptive roadmap engine (core/roadmap_engine.py)
- Opportunity matching & role-family classification (core/matching_engine.py)
- Mock interview preparation (features/interview.py)
"""

from __future__ import annotations

import re
from typing import Any, Dict, List


# ---------------------------------------------------------------------------
# Normalization helpers
# ---------------------------------------------------------------------------

def normalize_text(value: Any) -> str:
    """Safely convert any value to single-spaced lowercase text."""
    if value is None:
        return ""
    return " ".join(str(value).strip().lower().split())


def contains_word_phrase(text: str, phrase: str) -> bool:
    """Check whether `phrase` appears as a whole word/phrase in `text`."""
    clean_text = normalize_text(text)
    clean_phrase = normalize_text(phrase)
    if not clean_text or not clean_phrase:
        return False
    # Handle tokens with punctuation like C++, CI/CD, Node.js
    pattern = r"(?<![a-z0-9])" + re.escape(clean_phrase) + r"(?![a-z0-9])"
    return bool(re.search(pattern, clean_text, flags=re.IGNORECASE))


# ---------------------------------------------------------------------------
# Canonical skill aliases
# ---------------------------------------------------------------------------

SKILL_ALIASES: Dict[str, str] = {
    "python": "Python",
    "python programming": "Python",
    "py": "Python",

    "sql": "SQL",
    "mysql": "SQL",
    "postgresql": "SQL",
    "postgres": "SQL",
    "sqlite": "SQL",
    "t-sql": "SQL",

    "statistics": "Statistics",
    "stats": "Statistics",
    "probability": "Statistics",

    "power bi": "Power BI",
    "powerbi": "Power BI",
    "tableau": "Power BI",

    "excel": "Excel",
    "microsoft excel": "Excel",
    "ms excel": "Excel",
    "spreadsheets": "Excel",

    "pandas": "Pandas",
    "numpy": "Pandas",

    "machine learning": "Machine Learning",
    "ml": "Machine Learning",
    "scikit-learn": "Machine Learning",
    "deep learning": "Machine Learning",

    "data analysis": "Data Analysis",
    "data analytics": "Data Analysis",
    "analytics": "Data Analysis",

    "communication": "Communication",
    "communication skills": "Communication",
    "presentation": "Communication",

    "problem solving": "Problem Solving",
    "problem-solving": "Problem Solving",

    "programming": "Programming",
    "coding": "Programming",

    "data structures": "Data Structures",
    "dsa": "Data Structures",
    "data structures and algorithms": "Data Structures",

    "algorithms": "Algorithms",
    "algorithm": "Algorithms",

    "apis": "APIs",
    "api": "APIs",
    "rest api": "APIs",
    "rest apis": "APIs",
    "restful apis": "APIs",

    "databases": "Databases",
    "database": "Databases",
    "dbms": "Databases",
    "rdbms": "Databases",

    "database design": "Database Design",
    "schema design": "Database Design",

    "backup and recovery": "Backup and Recovery",
    "database backup": "Backup and Recovery",

    "javascript": "JavaScript",
    "js": "JavaScript",
    "typescript": "JavaScript",
    "ts": "JavaScript",

    "react": "React",
    "reactjs": "React",
    "react.js": "React",

    "html": "HTML",
    "html5": "HTML",

    "css": "CSS",
    "css3": "CSS",
    "tailwind": "CSS",

    "git": "Git",
    "github": "Git",
    "version control": "Git",

    "networking": "Networking",
    "computer networking": "Networking",
    "tcp/ip": "Networking",

    "linux": "Linux",
    "unix": "Linux",
    "bash": "Linux",
    "shell": "Linux",

    "cybersecurity": "Cybersecurity",
    "cyber security": "Cybersecurity",
    "infosec": "Cybersecurity",
    "information security": "Cybersecurity",

    "security analysis": "Security Analysis",
    "threat analysis": "Security Analysis",
    "siem": "Security Analysis",

    "cloud": "Cloud",
    "cloud computing": "Cloud",
    "aws": "Cloud",
    "azure": "Cloud",
    "gcp": "Cloud",

    "docker": "Docker",
    "containers": "Docker",
    "kubernetes": "Docker",

    "ci/cd": "CI/CD",
    "cicd": "CI/CD",
    "github actions": "CI/CD",
    "jenkins": "CI/CD",

    "digital literacy": "Digital Literacy",
    "digital skills": "Digital Literacy",
    "computer basics": "Digital Literacy",
}


def canonical_skill(skill: Any) -> str:
    """Map a raw skill string to its canonical SkillSetu display name."""
    norm = normalize_text(skill)
    if not norm:
        return ""
    if norm in SKILL_ALIASES:
        return SKILL_ALIASES[norm]
    return " ".join(str(skill).strip().split())


# ---------------------------------------------------------------------------
# Skill assessment prompts & learning milestones
# ---------------------------------------------------------------------------

SKILL_METADATA: Dict[str, Dict[str, Any]] = {
    "Python": {
        "question": "How comfortable are you writing Python scripts, functions, and data workflows?",
        "milestone": "Build a clean Python CLI or data-processing script with functions, error handling, and unit tests.",
        "weeks_per_level": 2,
    },
    "SQL": {
        "question": "How comfortable are you writing SQL queries (JOINs, GROUP BY, window functions)?",
        "milestone": "Solve 15 real SQL analysis queries using JOINs, CTEs, aggregations, and window functions on a sample dataset.",
        "weeks_per_level": 2,
    },
    "Statistics": {
        "question": "How comfortable are you with statistics, distributions, and hypothesis testing?",
        "milestone": "Run an exploratory analysis calculating confidence intervals, correlation, and an A/B hypothesis test.",
        "weeks_per_level": 2,
    },
    "Excel": {
        "question": "How comfortable are you using Excel (PivotTables, XLOOKUP, formulas, charts) for analysis?",
        "milestone": "Build an interactive KPI workbook using PivotTables, XLOOKUP, conditional formatting, and summary charts.",
        "weeks_per_level": 1,
    },
    "Power BI": {
        "question": "How comfortable are you creating interactive dashboards and DAX measures in Power BI?",
        "milestone": "Publish a multi-page dashboard with a star-schema data model, slicers, and custom DAX measures.",
        "weeks_per_level": 2,
    },
    "Pandas": {
        "question": "How comfortable are you cleaning, reshaping, and analyzing tabular data with Pandas?",
        "milestone": "Clean a messy CSV dataset end-to-end (missing values, merges, groupby summaries) in a reproducible notebook.",
        "weeks_per_level": 2,
    },
    "Machine Learning": {
        "question": "How comfortable are you training, evaluating, and tuning machine learning models?",
        "milestone": "Train and cross-validate a baseline vs. tuned model (classification or regression) with clear evaluation metrics.",
        "weeks_per_level": 3,
    },
    "Data Analysis": {
        "question": "How comfortable are you translating raw datasets into structured business insights?",
        "milestone": "Complete an end-to-end case study: define business questions, analyze data, and write a 1-page insight brief.",
        "weeks_per_level": 2,
    },
    "Data Structures": {
        "question": "How comfortable are you choosing and implementing data structures (arrays, hash maps, trees, graphs)?",
        "milestone": "Practice 20 medium problems covering hash maps, stacks/queues, trees, and graph traversals with complexity analysis.",
        "weeks_per_level": 3,
    },
    "Algorithms": {
        "question": "How comfortable are you designing algorithms and reasoning about time and space complexity?",
        "milestone": "Implement sorting, binary search, two-pointer, and dynamic programming solutions and document Big-O trade-offs.",
        "weeks_per_level": 3,
    },
    "Programming": {
        "question": "How comfortable are you structuring modular, maintainable application code?",
        "milestone": "Ship a small end-to-end project with clean module separation, automated tests, and readable documentation.",
        "weeks_per_level": 2,
    },
    "APIs": {
        "question": "How comfortable are you designing, calling, and debugging REST APIs?",
        "milestone": "Build or integrate a REST API with validation, status codes, pagination, and error handling.",
        "weeks_per_level": 2,
    },
    "Databases": {
        "question": "How comfortable are you modeling, querying, and optimizing relational databases?",
        "milestone": "Design a normalized schema with indexes and benchmark query execution plans before and after indexing.",
        "weeks_per_level": 2,
    },
    "Database Design": {
        "question": "How comfortable are you designing normalized relational schemas and ER diagrams?",
        "milestone": "Model a multi-entity application schema in 3NF with foreign keys, constraints, and migration scripts.",
        "weeks_per_level": 2,
    },
    "Backup and Recovery": {
        "question": "How comfortable are you planning and testing database backup and recovery procedures?",
        "milestone": "Configure automated logical backups and rehearse a full point-in-time restore on a test database.",
        "weeks_per_level": 2,
    },
    "HTML": {
        "question": "How comfortable are you writing semantic, accessible HTML pages?",
        "milestone": "Build a semantic multi-section page using landmarks, accessible forms, and keyboard navigation.",
        "weeks_per_level": 1,
    },
    "CSS": {
        "question": "How comfortable are you building responsive layouts with Flexbox, Grid, and modern CSS?",
        "milestone": "Create a responsive layout with CSS Grid/Flexbox that adapts cleanly from 375px mobile to desktop.",
        "weeks_per_level": 2,
    },
    "JavaScript": {
        "question": "How comfortable are you programming in modern JavaScript (ES6+, async/await, DOM)?",
        "milestone": "Build an interactive app using fetch/async-await, state updates, and client-side error handling.",
        "weeks_per_level": 2,
    },
    "React": {
        "question": "How comfortable are you building component-driven interfaces with React?",
        "milestone": "Build a multi-view React application with reusable components, hooks, and API state management.",
        "weeks_per_level": 3,
    },
    "Git": {
        "question": "How comfortable are you using Git branches, pull requests, and resolving merge conflicts?",
        "milestone": "Practice a feature-branch workflow: create branches, rebase/merge cleanly, and review pull requests.",
        "weeks_per_level": 1,
    },
    "Networking": {
        "question": "How comfortable are you with networking fundamentals (DNS, HTTP, TCP/IP, ports, firewalls)?",
        "milestone": "Trace HTTP/DNS traffic with curl/dig/Wireshark and map subnetting and firewall rules in a lab.",
        "weeks_per_level": 2,
    },
    "Linux": {
        "question": "How comfortable are you using Linux CLI, file permissions, processes, and shell scripts?",
        "milestone": "Automate log inspection, service checks, and file permissions using bash scripts in a Linux environment.",
        "weeks_per_level": 2,
    },
    "Cybersecurity": {
        "question": "How comfortable are you with core cybersecurity principles (OWASP Top 10, IAM, encryption)?",
        "milestone": "Audit a sample web app against OWASP Top 10 and document concrete remediations.",
        "weeks_per_level": 3,
    },
    "Security Analysis": {
        "question": "How comfortable are you analyzing logs, alerts, and vulnerability findings?",
        "milestone": "Investigate a simulated incident log set and write a concise root-cause and containment report.",
        "weeks_per_level": 2,
    },
    "Cloud": {
        "question": "How comfortable are you deploying and managing services on a cloud platform (AWS/Azure/GCP)?",
        "milestone": "Deploy a web app with managed storage, IAM least-privilege roles, and cost/health monitoring.",
        "weeks_per_level": 3,
    },
    "Docker": {
        "question": "How comfortable are you containerizing applications with Docker and Compose?",
        "milestone": "Write a multi-stage Dockerfile and docker-compose setup for an app + database stack.",
        "weeks_per_level": 2,
    },
    "CI/CD": {
        "question": "How comfortable are you automating tests, builds, and deployments in CI/CD pipelines?",
        "milestone": "Set up a GitHub Actions pipeline running linting, unit tests, and container builds on every push.",
        "weeks_per_level": 2,
    },
    "Communication": {
        "question": "How comfortable are you explaining technical work clearly to peers and stakeholders?",
        "milestone": "Write a structured 1-page project summary (problem, approach, metrics, trade-offs) and present it in 3 minutes.",
        "weeks_per_level": 1,
    },
    "Problem Solving": {
        "question": "How comfortable are you breaking ambiguous problems into testable steps?",
        "milestone": "Practice decomposing 5 open-ended role scenarios into constraints, options, edge cases, and verification steps.",
        "weeks_per_level": 2,
    },
    "Digital Literacy": {
        "question": "How comfortable are you using spreadsheets, documents, email, and online collaboration tools?",
        "milestone": "Organize a portfolio folder with structured documents, a tracking sheet, and professional email templates.",
        "weeks_per_level": 1,
    },
}


def get_skill_question(skill: str) -> str:
    """Return an assessment question for any canonical or custom skill."""
    canon = canonical_skill(skill)
    meta = SKILL_METADATA.get(canon)
    if meta:
        return meta["question"]
    display = canon or str(skill).strip().title()
    return f"How comfortable are you using {display} in practical work?"


def get_skill_milestone(skill: str, target_level: str = "intermediate") -> str:
    """Return a concrete practical learning milestone for a skill."""
    canon = canonical_skill(skill)
    meta = SKILL_METADATA.get(canon)
    if meta:
        return meta["milestone"]
    display = canon or str(skill).strip().title()
    return f"Complete a hands-on {target_level}-level practice project demonstrating {display}."


def get_skill_weeks_per_level(skill: str) -> int:
    """Return estimated study weeks per gap level for a skill."""
    canon = canonical_skill(skill)
    meta = SKILL_METADATA.get(canon)
    return int(meta.get("weeks_per_level", 2)) if meta else 2


# ---------------------------------------------------------------------------
# Unified Role Requirements (assessment + roadmap share the exact same set!)
# ---------------------------------------------------------------------------

ROLE_REQUIREMENTS: Dict[str, Dict[str, Dict[str, Any]]] = {
    "data analyst": {
        "SQL": {"target_level": "advanced", "importance": 1.00},
        "Python": {"target_level": "intermediate", "importance": 0.85},
        "Statistics": {"target_level": "intermediate", "importance": 0.90},
        "Excel": {"target_level": "intermediate", "importance": 0.80},
        "Power BI": {"target_level": "intermediate", "importance": 0.80},
        "Communication": {"target_level": "intermediate", "importance": 0.65},
    },
    "data scientist": {
        "Python": {"target_level": "advanced", "importance": 1.00},
        "Statistics": {"target_level": "advanced", "importance": 1.00},
        "Machine Learning": {"target_level": "intermediate", "importance": 0.95},
        "Pandas": {"target_level": "intermediate", "importance": 0.85},
        "SQL": {"target_level": "intermediate", "importance": 0.75},
        "Communication": {"target_level": "intermediate", "importance": 0.60},
    },
    "machine learning engineer": {
        "Python": {"target_level": "advanced", "importance": 1.00},
        "Machine Learning": {"target_level": "advanced", "importance": 1.00},
        "Statistics": {"target_level": "intermediate", "importance": 0.80},
        "Pandas": {"target_level": "intermediate", "importance": 0.75},
        "SQL": {"target_level": "intermediate", "importance": 0.65},
        "Docker": {"target_level": "beginner", "importance": 0.65},
    },
    "ai engineer": {
        "Python": {"target_level": "advanced", "importance": 1.00},
        "Machine Learning": {"target_level": "intermediate", "importance": 0.95},
        "APIs": {"target_level": "intermediate", "importance": 0.85},
        "Statistics": {"target_level": "intermediate", "importance": 0.75},
        "Problem Solving": {"target_level": "advanced", "importance": 0.85},
        "Communication": {"target_level": "intermediate", "importance": 0.55},
    },
    "software engineer": {
        "Python": {"target_level": "advanced", "importance": 0.95},
        "Data Structures": {"target_level": "intermediate", "importance": 0.95},
        "Algorithms": {"target_level": "intermediate", "importance": 0.90},
        "APIs": {"target_level": "intermediate", "importance": 0.80},
        "SQL": {"target_level": "beginner", "importance": 0.65},
        "Git": {"target_level": "intermediate", "importance": 0.75},
    },
    "web developer": {
        "HTML": {"target_level": "intermediate", "importance": 0.85},
        "CSS": {"target_level": "intermediate", "importance": 0.80},
        "JavaScript": {"target_level": "advanced", "importance": 1.00},
        "React": {"target_level": "intermediate", "importance": 0.85},
        "Git": {"target_level": "intermediate", "importance": 0.70},
        "APIs": {"target_level": "beginner", "importance": 0.65},
    },
    "frontend developer": {
        "HTML": {"target_level": "intermediate", "importance": 0.85},
        "CSS": {"target_level": "advanced", "importance": 0.90},
        "JavaScript": {"target_level": "advanced", "importance": 1.00},
        "React": {"target_level": "intermediate", "importance": 0.95},
        "Git": {"target_level": "intermediate", "importance": 0.70},
        "Communication": {"target_level": "intermediate", "importance": 0.55},
    },
    "backend developer": {
        "Python": {"target_level": "advanced", "importance": 0.95},
        "APIs": {"target_level": "advanced", "importance": 0.95},
        "SQL": {"target_level": "intermediate", "importance": 0.90},
        "Databases": {"target_level": "intermediate", "importance": 0.85},
        "Git": {"target_level": "intermediate", "importance": 0.75},
        "Docker": {"target_level": "beginner", "importance": 0.65},
    },
    "full stack developer": {
        "HTML": {"target_level": "intermediate", "importance": 0.75},
        "CSS": {"target_level": "intermediate", "importance": 0.75},
        "JavaScript": {"target_level": "advanced", "importance": 1.00},
        "React": {"target_level": "intermediate", "importance": 0.85},
        "APIs": {"target_level": "intermediate", "importance": 0.85},
        "SQL": {"target_level": "intermediate", "importance": 0.80},
    },
    "business analyst": {
        "Excel": {"target_level": "advanced", "importance": 0.90},
        "SQL": {"target_level": "intermediate", "importance": 0.80},
        "Power BI": {"target_level": "intermediate", "importance": 0.85},
        "Data Analysis": {"target_level": "intermediate", "importance": 0.90},
        "Communication": {"target_level": "advanced", "importance": 1.00},
        "Problem Solving": {"target_level": "intermediate", "importance": 0.85},
    },
    "cybersecurity analyst": {
        "Cybersecurity": {"target_level": "intermediate", "importance": 1.00},
        "Networking": {"target_level": "intermediate", "importance": 0.95},
        "Linux": {"target_level": "intermediate", "importance": 0.85},
        "Security Analysis": {"target_level": "intermediate", "importance": 0.90},
        "Python": {"target_level": "beginner", "importance": 0.70},
        "Problem Solving": {"target_level": "advanced", "importance": 0.80},
    },
    "cloud engineer": {
        "Cloud": {"target_level": "advanced", "importance": 1.00},
        "Linux": {"target_level": "intermediate", "importance": 0.90},
        "Networking": {"target_level": "intermediate", "importance": 0.85},
        "Docker": {"target_level": "intermediate", "importance": 0.85},
        "CI/CD": {"target_level": "intermediate", "importance": 0.75},
        "Git": {"target_level": "intermediate", "importance": 0.70},
    },
    "devops engineer": {
        "Linux": {"target_level": "advanced", "importance": 0.95},
        "Docker": {"target_level": "advanced", "importance": 0.95},
        "CI/CD": {"target_level": "advanced", "importance": 0.95},
        "Cloud": {"target_level": "intermediate", "importance": 0.90},
        "Git": {"target_level": "intermediate", "importance": 0.80},
        "Networking": {"target_level": "intermediate", "importance": 0.75},
    },
    "database administrator": {
        "SQL": {"target_level": "advanced", "importance": 1.00},
        "Databases": {"target_level": "advanced", "importance": 0.95},
        "Database Design": {"target_level": "intermediate", "importance": 0.90},
        "Backup and Recovery": {"target_level": "intermediate", "importance": 0.90},
        "Linux": {"target_level": "intermediate", "importance": 0.75},
        "Problem Solving": {"target_level": "intermediate", "importance": 0.70},
    },
    "general": {
        "Communication": {"target_level": "intermediate", "importance": 0.80},
        "Problem Solving": {"target_level": "intermediate", "importance": 0.85},
        "Digital Literacy": {"target_level": "intermediate", "importance": 0.80},
    },
}

# Explicit aliases mapping user-entered role strings to a canonical ROLE_REQUIREMENTS key.
ROLE_ALIASES: Dict[str, str] = {
    "software developer": "software engineer",
    "sde": "software engineer",
    "swe": "software engineer",
    "application developer": "software engineer",
    "ml engineer": "machine learning engineer",
    "cyber security analyst": "cybersecurity analyst",
    "security analyst": "cybersecurity analyst",
    "soc analyst": "cybersecurity analyst",
    "front end developer": "frontend developer",
    "front-end developer": "frontend developer",
    "back end developer": "backend developer",
    "back-end developer": "backend developer",
    "full-stack developer": "full stack developer",
    "fullstack developer": "full stack developer",
    "dba": "database administrator",
    "bi analyst": "business analyst",
    "reporting analyst": "data analyst",
    "analytics engineer": "data analyst",
}


def resolve_role_key(target_role: Any) -> str:
    """Resolve any free-text target role to the closest canonical role key."""
    role = normalize_text(target_role)
    if not role:
        return "general"

    if role in ROLE_REQUIREMENTS:
        return role

    if role in ROLE_ALIASES:
        return ROLE_ALIASES[role]

    # Longest exact-phrase substring match first (prevents 'developer' beating 'backend developer')
    all_keys = sorted(
        list(ROLE_REQUIREMENTS.keys()) + list(ROLE_ALIASES.keys()),
        key=len,
        reverse=True,
    )
    for key in all_keys:
        if key == "general":
            continue
        if contains_word_phrase(role, key) or (len(role) >= 4 and role in key):
            return ROLE_ALIASES.get(key, key)

    keyword_order = [
        ("machine learning", "machine learning engineer"),
        ("ml", "machine learning engineer"),
        ("scientist", "data scientist"),
        ("frontend", "frontend developer"),
        ("front-end", "frontend developer"),
        ("backend", "backend developer"),
        ("back-end", "backend developer"),
        ("full stack", "full stack developer"),
        ("fullstack", "full stack developer"),
        ("devops", "devops engineer"),
        ("sre", "devops engineer"),
        ("cloud", "cloud engineer"),
        ("cyber", "cybersecurity analyst"),
        ("security", "cybersecurity analyst"),
        ("database", "database administrator"),
        ("business", "business analyst"),
        ("analyst", "data analyst"),
        ("data", "data analyst"),
        ("ai", "ai engineer"),
        ("web", "web developer"),
        ("software", "software engineer"),
        ("engineer", "software engineer"),
        ("developer", "software engineer"),
    ]
    for keyword, mapped in keyword_order:
        if contains_word_phrase(role, keyword):
            return mapped

    return "general"


def get_supported_roles() -> List[str]:
    """Return user-friendly list of supported student target roles."""
    return [
        role.title()
        .replace("Ai ", "AI ")
        .replace("Devops", "DevOps")
        for role in ROLE_REQUIREMENTS
        if role != "general"
    ]


# ---------------------------------------------------------------------------
# Role families for direct target-role job title classification
# ---------------------------------------------------------------------------

ROLE_FAMILIES: Dict[str, List[str]] = {
    "driver": [
        "driver", "delivery driver", "truck driver", "van driver",
        "cab driver", "taxi driver", "chauffeur", "courier driver", "fleet driver",
    ],
    "farmer": [
        "farmer", "farm worker", "agriculture worker", "agricultural worker", "agronomist",
    ],
    "electrician": [
        "electrician", "electrical technician", "electrical worker", "wireman",
    ],
    "mechanic": [
        "mechanic", "automobile mechanic", "automotive mechanic", "service technician",
    ],
    "plumber": ["plumber", "plumbing technician", "pipefitter"],
    "carpenter": ["carpenter", "woodworker", "furniture maker"],
    "tailor": ["tailor", "seamstress", "garment worker", "stitching operator"],
    "sales": [
        "sales", "sales executive", "sales representative", "sales associate",
        "sales officer", "account executive", "business development",
    ],
    "accountant": [
        "accountant", "accounts executive", "accounts assistant", "bookkeeper", "finance analyst",
    ],
    "teacher": ["teacher", "school teacher", "tutor", "instructor", "trainer", "educator"],
    "data analyst": [
        "data analyst", "analytics", "reporting analyst", "bi analyst",
        "business intelligence", "data analytics", "product analyst",
    ],
    "data scientist": [
        "data scientist", "data science", "applied scientist", "research scientist",
    ],
    "machine learning engineer": [
        "machine learning", "ml engineer", "mlops", "deep learning", "nlp engineer",
    ],
    "ai engineer": [
        "ai engineer", "artificial intelligence", "genai", "llm engineer", "machine learning",
    ],
    "software engineer": [
        "software engineer", "software developer", "application developer",
        "programmer", "backend engineer", "full stack", "fullstack", "python developer",
        "java developer", "golang developer", "c++ developer", "sde",
    ],
    "web developer": [
        "web developer", "frontend developer", "front-end developer", "front end developer",
        "backend developer", "back-end developer", "full stack developer", "full-stack developer",
        "react developer", "javascript developer", "ui developer",
    ],
    "frontend developer": [
        "frontend", "front-end", "front end", "react developer", "vue developer",
        "angular developer", "ui developer", "web developer",
    ],
    "backend developer": [
        "backend", "back-end", "back end", "api developer", "python developer",
        "node developer", "java developer", "go developer", "server engineer",
    ],
    "full stack developer": [
        "full stack", "full-stack", "fullstack", "web developer", "software engineer",
    ],
    "business analyst": [
        "business analyst", "bi analyst", "product analyst", "operations analyst", "data analyst",
    ],
    "cybersecurity analyst": [
        "cybersecurity", "cyber security", "security analyst", "security engineer",
        "soc analyst", "infosec", "penetration tester",
    ],
    "cloud engineer": [
        "cloud engineer", "cloud architect", "aws engineer", "azure engineer",
        "gcp engineer", "infrastructure engineer", "platform engineer",
    ],
    "devops engineer": [
        "devops", "site reliability", "sre", "platform engineer", "infrastructure engineer",
        "release engineer", "cloud engineer",
    ],
    "database administrator": [
        "database administrator", "dba", "database engineer", "sql developer", "data engineer",
    ],
}


def get_role_title_terms(target_role: Any) -> List[str]:
    """Return title-matching terms for a target role across student & livelihood modes."""
    target = normalize_text(target_role)
    if not target:
        return []

    if target in ROLE_FAMILIES:
        return list(ROLE_FAMILIES[target])

    canonical_key = ROLE_ALIASES.get(target)
    if canonical_key and canonical_key in ROLE_FAMILIES:
        return list(ROLE_FAMILIES[canonical_key])

    for family in sorted(ROLE_FAMILIES.keys(), key=len, reverse=True):
        if contains_word_phrase(target, family) or target in family:
            return list(ROLE_FAMILIES[family])

    return [target]


def title_matches_role(title: str, target_role: str) -> bool:
    """Return True if a job title directly matches the target role family."""
    terms = get_role_title_terms(target_role)
    if not terms:
        return True
    return any(contains_word_phrase(title, term) for term in terms)


# ---------------------------------------------------------------------------
# Extractable skill vocabulary for enriching live job listings
# ---------------------------------------------------------------------------

EXTRACTABLE_SKILLS: List[str] = sorted(
    set(SKILL_ALIASES.keys())
    | {
        "java", "c++", "c#", "go", "golang", "rust", "php", "ruby", "swift", "kotlin",
        "node.js", "nodejs", "django", "flask", "fastapi", "spring", "next.js", "vue",
        "angular", "mongodb", "redis", "kafka", "spark", "airflow", "dbt", "snowflake",
        "terraform", "ansible", "graphql", "figma", "sap", "salesforce", "jira",
        "pytorch", "tensorflow", "nlp", "computer vision", "r",
    },
    key=len,
    reverse=True,
)


def extract_skills_from_text(text: str, max_skills: int = 12) -> List[str]:
    """Extract canonical technical skills from free text using whole-word checks."""
    clean = normalize_text(text)
    if not clean:
        return []

    found: List[str] = []
    seen = set()
    for term in EXTRACTABLE_SKILLS:
        # Skip overly ambiguous single-letter tokens unless explicitly matched carefully
        if len(term) <= 1:
            continue
        if contains_word_phrase(clean, term):
            display = SKILL_ALIASES.get(term, term)
            norm_display = normalize_text(display)
            if norm_display not in seen:
                seen.add(norm_display)
                found.append(display)
                if len(found) >= max_skills:
                    break
    return found
