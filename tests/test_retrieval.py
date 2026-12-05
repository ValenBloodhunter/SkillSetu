import unittest

from core.retrieval import (
    _chunk_text,
    _make_id,
    _scheme_to_text,
    retrieve_schemes,
)


class TestRetrieval(unittest.TestCase):
    def test_chunking_long_and_short(self):
        self.assertEqual(_chunk_text(""), [])
        self.assertEqual(_chunk_text("Short text", chunk_size=900), ["Short text"])

        text = "A" * 2000
        chunks = _chunk_text(text, chunk_size=900, overlap=120)
        self.assertGreater(len(chunks), 2)
        self.assertTrue(all(chunks))

    def test_scheme_to_text(self):
        scheme = {
            "scheme_name": "Example Scholarship",
            "description": "Education support.",
            "eligibility_signals": "Students.",
            "benefits": "Financial assistance.",
            "application_info": "Apply online.",
        }
        text = _scheme_to_text(scheme)
        self.assertIn("Example Scholarship", text)
        self.assertIn("Students.", text)
        self.assertIn("Financial assistance.", text)
        self.assertIn("Apply online.", text)

    def test_deterministic_chunk_ids(self):
        scheme = {"url": "https://www.myscheme.gov.in/schemes/ex", "scheme_name": "Ex"}
        self.assertEqual(_make_id(scheme, 0), _make_id(scheme, 0))
        self.assertNotEqual(_make_id(scheme, 0), _make_id(scheme, 1))

    def test_empty_query_returns_empty(self):
        self.assertEqual(retrieve_schemes("   "), [])


if __name__ == "__main__":
    unittest.main()
