import compileall
from pathlib import Path
import unittest

from core.profile import validate_profile
from features.interview import evaluate_student_answer, get_interview_question
from features.livelihood import create_livelihood_profile, get_livelihood_opportunities, get_livelihood_schemes
from features.student import assess_skills, create_student_profile, get_skill_assessment_questions
from features.student_jobs import get_student_job_results
from features.student_roadmap import generate_student_roadmap, simulate_roadmap_progress
from features.voice import process_text_turn
from ui.components import (
    build_coach_box_html,
    build_hero_html,
    build_job_header_html,
    build_roadmap_step_html,
    build_scheme_header_html,
)


class TestEndToEndContracts(unittest.TestCase):
    def test_student_full_journey_contract(self):
        profile = create_student_profile(
            name="Priya Reddy",
            location="Hyderabad",
            education="B.Tech",
            skills=["Python", "Excel"],
            target_role="Data Analyst",
        )
        self.assertTrue(validate_profile(profile))

        questions = get_skill_assessment_questions(profile)
        skill_state = assess_skills({q["skill"]: 3 for q in questions})
        roadmap = generate_student_roadmap(profile, skill_state)
        self.assertIn("readiness_percentage", roadmap)
        self.assertIn("roadmap", roadmap)

        sim = simulate_roadmap_progress(profile, skill_state, skill="sql", improvement=0.4)
        self.assertGreaterEqual(sim["comparison"]["readiness_after"], sim["comparison"]["readiness_before"])

        jobs = get_student_job_results(
            profile,
            opportunities=[
                {
                    "title": "Junior Data Analyst",
                    "company": "FinTech Co",
                    "location": "Remote",
                    "remote": True,
                    "tags": ["Python", "SQL", "Excel"],
                    "description": "Entry-level analytics role.",
                    "url": "https://example.com/da",
                }
            ],
        )
        self.assertEqual(len(jobs), 1)
        self.assertGreaterEqual(jobs[0]["match_percentage"], 70)

        question = get_interview_question(profile["target_role"], "beginner")
        feedback = evaluate_student_answer(
            question,
            "First I inspect missing values and duplicates, then I decide whether to impute or filter, for example using median for skewed income columns.",
            profile["target_role"],
        )
        for key in ("score", "strengths", "issues", "missing_points", "improved_answer", "next_action"):
            self.assertIn(key, feedback)

    def test_livelihood_full_journey_contract(self):
        profile = create_livelihood_profile(
            name="Ravi Kumar",
            location="Guntur",
            skills=["Driving", "Farming"],
            occupation="Farmer",
            target_role="Driver",
            state="Andhra Pradesh",
            is_bpl=True,
        )
        self.assertTrue(validate_profile(profile))

        jobs = get_livelihood_opportunities(
            profile,
            opportunities=[{"title": "Delivery Driver", "location": "Guntur", "remote": False, "tags": ["Driving"], "description": ""}],
        )
        self.assertEqual(len(jobs), 1)

        schemes = get_livelihood_schemes(
            profile,
            schemes_override=[
                {
                    "scheme_name": "Rural Farmer Livelihood Support",
                    "description": "Supports BPL farmers in Andhra Pradesh.",
                    "state": "Andhra Pradesh",
                    "url": "https://www.myscheme.gov.in/schemes/rural-farmer",
                }
            ],
        )
        self.assertEqual(len(schemes["retrieved"]), 1)

        voice_turn = process_text_turn("Which schemes match me?", profile=profile, scheme_result=schemes, synthesize_audio=False)
        self.assertIn("Rural Farmer Livelihood Support", voice_turn["response_text"])

    def test_ui_components_escape_untrusted_markup(self):
        xss = '<img src=x onerror="alert(1)">'
        self.assertNotIn("<img", build_hero_html(xss, xss, xss, [(xss, "done")]))
        self.assertNotIn("<img", build_job_header_html(xss, xss, xss, True, 80, [xss], [xss]))
        self.assertNotIn("<img", build_scheme_header_html(1, xss, 70, "Strong fit", 80, xss))
        self.assertNotIn("<img", build_coach_box_html(xss, xss))
        self.assertNotIn(
            "<img",
            build_roadmap_step_html(
                {
                    "step": 1,
                    "skill": xss,
                    "current_level": "none",
                    "target_level": "intermediate",
                    "priority_band": "High",
                    "estimated_weeks": 2,
                    "reason": xss,
                    "milestone": xss,
                }
            ),
        )

    def test_all_python_sources_compile_cleanly(self):
        root = Path(__file__).resolve().parent.parent
        for folder in ("core", "data", "features", "ui"):
            self.assertTrue(compileall.compile_dir(root / folder, quiet=1))
        self.assertTrue(compileall.compile_file(root / "app.py", quiet=1))


if __name__ == "__main__":
    unittest.main()
