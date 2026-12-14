import unittest

from jobhunter.matching import score_job


class MatchingTests(unittest.TestCase):
    def test_score_explains_all_configured_dimensions(self):
        profile = {
            "target_roles": ["Product Manager"],
            "keywords": ["Python", "SaaS"],
            "must_have": ["remote"],
            "excluded": ["unpaid"],
            "locations": ["Europe"],
            "min_salary": 80000,
        }
        job = {
            "title": "Senior Product Manager",
            "company": "Example",
            "location": "Remote Europe",
            "description": "Python and SaaS experience. Salary $90000.",
            "salary_min": 90000,
            "salary_max": 110000,
            "tags": [],
        }

        result = score_job(job, profile)

        self.assertEqual(result["score"], 100)
        self.assertFalse(result["blocked"])
        self.assertEqual(len(result["reasons"]), 5)

    def test_excluded_term_blocks_role(self):
        result = score_job(
            {"title": "Product Manager", "description": "Unpaid internship", "tags": []},
            {"target_roles": [], "keywords": [], "must_have": [], "excluded": ["unpaid"], "locations": [], "min_salary": 0},
        )

        self.assertTrue(result["blocked"])
        self.assertEqual(result["score"], 0)

    def test_score_does_not_case_match_partial_words(self):
        result = score_job(
            {"title": "Senior Product Management", "description": "Pythonista role", "tags": []},
            {"target_roles": ["Product Manager"], "keywords": ["Python"], "must_have": [], "excluded": [], "locations": [], "min_salary": 0},
        )

        self.assertEqual(result["score"], 40)


if __name__ == "__main__":
    unittest.main()
