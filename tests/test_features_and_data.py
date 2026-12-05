import unittest

from data.jobs import _clean_html, _normalize_job
from data.schemes import (
    _candidate_answers,
    _normalise_profile,
    _official_scheme_url,
    _parse_scheme_html,
)
from features.interview import (
    evaluate_student_answer,
    get_interview_question,
    get_role_question_bank,
)
from features.livelihood import (
    create_livelihood_profile,
    evaluate_scheme_fit,
    get_livelihood_opportunities,
    get_livelihood_schemes,
)
from features.student import (
    assess_skills,
    create_student_profile,
    get_assessment_summary,
    get_skill_assessment_questions,
)
from features.student_jobs import (
    filter_student_jobs,
    format_job_result,
    get_student_job_results,
    split_target_role_jobs,
)
from features.student_roadmap import (
    generate_student_roadmap,
    simulate_roadmap_progress,
)
from features.voice import build_livelihood_voice_response, process_text_turn


class TestDataSources(unittest.TestCase):
    def test_job_normalization_and_html_cleaning(self):
        raw = {
            "slug": "data-analyst-1",
            "title": "Data Analyst",
            "company_name": "Insight Labs",
            "location": "Remote",
            "remote": True,
            "tags": ["Python", " SQL "],
            "description": "<div><p>Work with <b>SQL</b> and dashboards.</p></div>",
            "url": "https://example.com/jobs/1",
        }
        job = _normalize_job(raw)
        self.assertEqual(job["company"], "Insight Labs")
        self.assertEqual(job["tags"], ["Python", "SQL"])
        self.assertNotIn("<p>", job["description"])
        self.assertIn("SQL", job["description"])
        self.assertEqual(_clean_html(""), "")

    def test_scheme_url_validation_and_html_parsing(self):
        self.assertEqual(
            _official_scheme_url("/schemes/pm-kisan"),
            "https://www.myscheme.gov.in/schemes/pm-kisan",
        )
        self.assertEqual(_official_scheme_url("http://evil.example/schemes/fake"), "")
        self.assertEqual(_official_scheme_url("https://www.myscheme.gov.in/about"), "")

        html = """
        <html>
          <body>
            <header>Menu Login Accessibility</header>
            <main>
              <h1>PM Kisan Samman Nidhi</h1>
              <p>Details: Central Sector scheme by Ministry of Agriculture supporting small farmers.
              Benefits: Direct income support of Rs 6000 per year.
              Eligibility: Small and marginal rural farmer families.
              Application Process: Register online on the PM-KISAN portal.</p>
            </main>
            <footer>Copyright footer</footer>
          </body>
        </html>
        """
        parsed = _parse_scheme_html(html, "https://www.myscheme.gov.in/schemes/pm-kisan")
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed["scheme_name"], "PM Kisan Samman Nidhi")
        self.assertEqual(parsed["state"], "All India")
        self.assertNotIn("Menu Login", parsed["description"])
        self.assertIn("Rs 6000", parsed["benefits"])
        self.assertIn("marginal rural farmer", parsed["eligibility_signals"])
        self.assertIn("Register online", parsed["application_info"])

    def test_scheme_candidate_answer_aliases(self):
        self.assertIn("Self-Employed/ Entrepreneur", _candidate_answers("Self Employed"))
        self.assertIn("Employed", _candidate_answers("Daily Wage Worker"))
        self.assertEqual(_normalise_profile({"caste": "Other"})["caste"], "General")


class TestStudentFeatures(unittest.TestCase):
    def test_assessment_aligns_with_roadmap_requirements(self):
        profile = create_student_profile(
            name="Priya",
            location="Hyderabad",
            education="B.Tech",
            skills=["Python", "Excel"],
            target_role="Backend Developer",
        )
        questions = get_skill_assessment_questions(profile)
        assessed_skills = {q["skill"] for q in questions}
        self.assertIn("apis", assessed_skills)
        self.assertIn("sql", assessed_skills)
        self.assertIn("python", assessed_skills)

        skill_state = assess_skills({q["skill"]: 3 for q in questions})
        summary = get_assessment_summary(skill_state)
        self.assertEqual(summary["skills_assessed"], len(questions))

        roadmap = generate_student_roadmap(profile, skill_state)
        self.assertEqual(roadmap["matched_role"], "backend developer")
        self.assertGreater(roadmap["readiness_percentage"], 50)

    def test_student_jobs_dict_profile_and_score_formatting(self):
        # Regression: score=1 (1%) must NOT be multiplied by 100 into 100%!
        formatted_one = format_job_result({"opportunity": {"title": "Test"}, "score": 1})
        self.assertEqual(formatted_one["match_percentage"], 1)

        formatted_ratio = format_job_result({"opportunity": {"title": "Test"}, "score": 0.75})
        self.assertEqual(formatted_ratio["match_percentage"], 75)

        profile = create_student_profile(
            name="Priya",
            location="Hyderabad",
            education="B.Tech",
            skills=["Python", "SQL"],
            target_role="Data Analyst",
        )
        opps = [
            {"title": "Data Analyst", "company": "Acme", "location": "Remote", "remote": True, "tags": ["Python", "SQL"], "description": ""},
            {"title": "HR Manager", "company": "Beta", "location": "Berlin", "remote": False, "tags": ["Recruiting"], "description": ""},
        ]
        results = get_student_job_results(profile, opportunities=opps)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["title"], "Data Analyst")

        target, other = split_target_role_jobs(results, "Data Analyst")
        self.assertEqual(len(target), 1)
        self.assertEqual(len(other), 1)
        self.assertEqual(len(filter_student_jobs(results, work_mode="Remote")), 1)

    def test_roadmap_simulation_resolves_gaps(self):
        profile = create_student_profile("Priya", "Hyderabad", "B.Tech", ["Python"], "Data Analyst")
        sim = simulate_roadmap_progress(profile, {"python": 0.4, "sql": 0.2}, skill="python", improvement=0.4)
        self.assertGreater(sim["comparison"]["readiness_after"], sim["comparison"]["readiness_before"])
        self.assertIn("Python", sim["comparison"]["resolved_skills"])

    def test_interview_rotation_and_bank(self):
        bank = get_role_question_bank("Data Analyst", difficulty="beginner")
        self.assertGreaterEqual(len(bank), 3)
        q1 = get_interview_question("Data Analyst", "beginner")
        q2 = get_interview_question("Data Analyst", "beginner", previous_questions=[q1])
        self.assertNotEqual(q1, q2)

        empty_fb = evaluate_student_answer(q1, "", "Data Analyst")
        self.assertEqual(empty_fb["score"], 0)


class TestLivelihoodAndVoice(unittest.TestCase):
    def test_livelihood_profile_and_scheme_fit(self):
        profile = create_livelihood_profile(
            name="Ravi",
            location="Guntur",
            skills=["Driving", "Farming"],
            occupation="Farmer",
            target_role="Driver",
            state="Andhra Pradesh",
            residence="Rural",
            age=28,
            gender="Male",
            is_bpl=True,
            annual_family_income=110000,
        )
        self.assertEqual(profile.persona, "livelihood")

        good_scheme = {
            "scheme_name": "Andhra Pradesh Rythu Bharosa",
            "description": "Financial support for rural farmer families below poverty line.",
            "state": "Andhra Pradesh",
            "url": "https://www.myscheme.gov.in/schemes/rythu",
        }
        wrong_scheme = {
            "scheme_name": "Kerala Women Student Scholarship",
            "description": "Education scholarship for women only who are students in Kerala.",
            "state": "Kerala",
            "url": "https://www.myscheme.gov.in/schemes/kerala-women",
        }

        good_fit = evaluate_scheme_fit(good_scheme, profile)
        wrong_fit = evaluate_scheme_fit(wrong_scheme, profile)
        self.assertEqual(good_fit["fit_label"], "Strong fit")
        self.assertEqual(wrong_fit["fit_label"], "Weak fit")
        self.assertGreater(len(wrong_fit["fit_warnings"]), 0)

        scheme_res = get_livelihood_schemes(profile, limit=5, schemes_override=[wrong_scheme, good_scheme])
        self.assertEqual(scheme_res["retrieved"][0]["scheme_name"], "Andhra Pradesh Rythu Bharosa")

        opps = get_livelihood_opportunities(
            profile,
            opportunities=[
                {"title": "Delivery Driver", "location": "Guntur", "remote": False, "tags": ["Driving"], "description": ""},
            ],
        )
        self.assertEqual(len(opps), 1)
        self.assertGreater(opps[0]["score"], 60)

    def test_voice_multilingual_text_mode(self):
        profile = create_livelihood_profile("Ravi", "Guntur", ["Driving"], occupation="Farmer", target_role="Driver", language="Telugu")
        scheme_res = {"retrieved": [{"scheme_name": "PM Kisan", "fit_label": "Strong fit", "fit_score": 82}]}

        reply_en = build_livelihood_voice_response("Tell me about government schemes", profile=profile, scheme_result=scheme_res, use_llm=False)
        self.assertIn("PM Kisan", reply_en)

        reply_hi = build_livelihood_voice_response("सरकारी योजना बताओ", profile=profile, scheme_result=scheme_res, use_llm=False)
        self.assertIn("PM Kisan", reply_hi)

        reply_te = build_livelihood_voice_response("నా ఉద్యోగం గురించి చెప్పు", profile=profile, use_llm=False)
        self.assertIn("Driver", reply_te)

        turn = process_text_turn("What are my skills?", profile=profile, preferred_language="Telugu", synthesize_audio=False)
        self.assertIn("Driving", turn["response_text"])


if __name__ == "__main__":
    unittest.main()
