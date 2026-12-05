import unittest

from core.llm import (
    _extract_json_object,
    evaluate_interview,
    explain_job,
    explain_roadmap,
)
from core.matching_engine import matching_engine
from core.profile import Profile, normalize_profile, validate_profile
from core.roadmap_engine import roadmap_engine
from core.roles import (
    canonical_skill,
    contains_word_phrase,
    extract_skills_from_text,
    resolve_role_key,
    title_matches_role,
)


class TestProfileAndRoles(unittest.TestCase):
    def test_normalize_dict_and_validate(self):
        raw = {
            "persona": "Student",
            "name": " Priya ",
            "location": "Hyderabad",
            "skills": [" Python ", "Excel", "python"],
            "target_role": "Data Analyst",
        }
        profile = normalize_profile(raw)
        self.assertIsInstance(profile, Profile)
        self.assertEqual(profile.persona, "student")
        self.assertEqual(profile.name, "Priya")
        self.assertEqual(profile.skills, ["excel", "python"])
        self.assertTrue(validate_profile(profile))
        self.assertFalse(validate_profile({"persona": "unknown"}))

    def test_role_resolution_specificity(self):
        self.assertEqual(resolve_role_key("Backend Developer"), "backend developer")
        self.assertEqual(resolve_role_key("Frontend Developer"), "frontend developer")
        self.assertEqual(resolve_role_key("Full-Stack Developer"), "full stack developer")
        self.assertEqual(resolve_role_key("SDE"), "software engineer")
        self.assertEqual(resolve_role_key("ML Engineer"), "machine learning engineer")
        self.assertEqual(resolve_role_key("Cyber Security Analyst"), "cybersecurity analyst")
        self.assertEqual(resolve_role_key("Completely Unknown Role"), "general")

    def test_word_boundaries_and_skill_extraction(self):
        self.assertTrue(contains_word_phrase("Experience with Java and SQL", "java"))
        self.assertFalse(contains_word_phrase("Experience with JavaScript", "java"))
        self.assertEqual(canonical_skill("powerbi"), "Power BI")
        extracted = extract_skills_from_text("We use Python, PostgreSQL, Docker, and CI/CD pipelines.")
        self.assertIn("Python", extracted)
        self.assertIn("SQL", extracted)
        self.assertIn("Docker", extracted)
        self.assertIn("CI/CD", extracted)

    def test_title_matches_role_prevents_false_positives(self):
        self.assertTrue(title_matches_role("Senior Delivery Driver", "Driver"))
        self.assertFalse(title_matches_role("Data Scientist (driving growth)", "Driver"))
        self.assertTrue(title_matches_role("Junior Business Intelligence Analyst", "Data Analyst"))


class TestMatchingEngine(unittest.TestCase):
    def test_dict_profile_and_description_skill_extraction(self):
        profile = {
            "persona": "student",
            "name": "Priya",
            "location": "Hyderabad",
            "skills": ["Python", "SQL", "Excel"],
            "target_role": "Data Analyst",
            "experience": "Fresher",
            "work_preference": "Any",
        }
        opportunities = [
            {
                "title": "Junior Data Analyst",
                "location": "Berlin",
                "remote": True,
                "tags": ["Remote", "Full-Time"],
                "description": "Analyze dashboards with Python, SQL, and Power BI.",
                "experience": "",
            },
            {
                "title": "Executive Chef",
                "location": "Munich",
                "remote": False,
                "tags": ["Hospitality"],
                "description": "Manage kitchen operations and culinary staff.",
                "experience": "senior",
            },
        ]

        ranked = matching_engine(profile, opportunities)
        self.assertEqual(len(ranked), 2)
        self.assertEqual(ranked[0]["opportunity"]["title"], "Junior Data Analyst")
        self.assertGreater(ranked[0]["score"], 75)
        self.assertIn("python", ranked[0]["matched_skills"])
        self.assertIn("sql", ranked[0]["matched_skills"])
        self.assertIn("power bi", ranked[0]["missing_skills"])
        self.assertGreater(ranked[0]["score"], ranked[1]["score"] + 40)


class TestRoadmapEngine(unittest.TestCase):
    def test_float_and_text_skill_states_and_gap_reduction(self):
        profile = {"persona": "student", "target_role": "Data Analyst"}
        before = roadmap_engine(profile, {"SQL": 0.2, "Python": 0.6, "Excel": 0.6})
        after = roadmap_engine(profile, {"SQL": 0.85, "Python": 0.6, "Excel": 0.6})

        self.assertEqual(before["matched_role"], "data analyst")
        self.assertGreater(after["readiness_percentage"], before["readiness_percentage"])
        before_sql = next(s for s in before["skills"] if s["skill"] == "SQL")
        after_sql = next(s for s in after["skills"] if s["skill"] == "SQL")
        self.assertEqual(before_sql["current_level"], "beginner")
        self.assertEqual(after_sql["current_level"], "advanced")
        self.assertEqual(after_sql["gap"], 0)
        self.assertEqual(after_sql["priority"], 0.0)
        self.assertTrue(all(step.get("milestone") for step in before["roadmap"]))


class TestLLMUtilities(unittest.TestCase):
    def test_extract_json_object(self):
        fenced = '```json\n{"score": 82, "strengths": ["Clear"]}\n```'
        parsed = _extract_json_object(fenced)
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed["score"], 82)

        with_preamble = 'Here is the JSON:\n{"score": 70, "ok": true}'
        self.assertEqual(_extract_json_object(with_preamble)["score"], 70)
        self.assertIsNone(_extract_json_object("not json at all"))

    def test_fallback_interview_evaluation_differentiates_quality(self):
        q = "What is the difference between INNER JOIN and LEFT JOIN in SQL?"
        weak = evaluate_interview(q, "They join tables.", "Data Analyst")
        strong = evaluate_interview(
            q,
            "First, an INNER JOIN returns only matching rows across both SQL tables, "
            "whereas a LEFT JOIN keeps every row from the left table and fills unmatched right columns with NULL. "
            "For example, when joining customers to orders in a sales dataset, LEFT JOIN reveals customers with zero orders.",
            "Data Analyst",
        )
        self.assertGreater(strong["score"], weak["score"])
        self.assertIn("improved_answer", strong)

    def test_deterministic_explanations(self):
        rm = roadmap_engine({"persona": "student", "target_role": "Data Analyst"}, {"python": 0.6})
        text = explain_roadmap("Data Analyst", rm)
        self.assertIn("Data Analyst", text)

        job_text = explain_job(
            {"title": "Data Analyst", "match_percentage": 80, "matched_skills": ["python"], "missing_skills": ["sql"]},
            {"name": "Priya", "skills": ["python"]},
        )
        self.assertIn("Data Analyst", job_text)


if __name__ == "__main__":
    unittest.main()
