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

    # Edge case tests
    def test_unicode_handling(self):
        """Test that Unicode characters are handled correctly."""
        result = score_job(
            {"title": "Développeur Python", "description": "Expérience en SaaS", "tags": ["Français"]},
            {"target_roles": ["Développeur"], "keywords": ["Python", "SaaS"], "must_have": [], "excluded": [], "locations": [], "min_salary": 0},
        )
        self.assertFalse(result["blocked"])
        self.assertGreater(result["score"], 0)

    def test_empty_lists_in_profile(self):
        """Test profile with all empty lists gets default scores."""
        profile = {
            "target_roles": [],
            "keywords": [],
            "must_have": [],
            "excluded": [],
            "locations": [],
            "min_salary": 0,
        }
        job = {"title": "Engineer", "description": "Python", "tags": []}
        result = score_job(job, profile)
        self.assertFalse(result["blocked"])
        # Default scores: 8 (no roles) + 20 (no keywords) + 20 (no must_have) + 15 (no locations) + 5 (no salary) = 68
        self.assertEqual(result["score"], 68)

    def test_tech_terms_cpp_csharp_nodejs(self):
        """Test that C++, C#, Node.js are matched correctly."""
        result = score_job(
            {"title": "C++ Developer", "description": "C# and Node.js experience", "tags": []},
            {"target_roles": [], "keywords": ["C++", "C#", "Node.js"], "must_have": [], "excluded": [], "locations": [], "min_salary": 0},
        )
        # 8 (no roles) + 35 (3/3 keywords) + 20 (no must_have) + 15 (no locations) + 5 (no salary) = 83
        self.assertEqual(result["score"], 83)

    def test_phrase_matching(self):
        """Test multi-word phrase matching."""
        result = score_job(
            {"title": "Engineer", "description": "Machine learning engineer needed", "tags": []},
            {"target_roles": [], "keywords": ["machine learning"], "must_have": [], "excluded": [], "locations": [], "min_salary": 0},
        )
        # 8 + 35 (1/1 phrase matched) + 20 + 15 + 5 = 83
        self.assertEqual(result["score"], 83)

    def test_partial_word_not_matched(self):
        """Test that partial words are not matched (e.g., Python vs Pythonic)."""
        result = score_job(
            {"title": "Engineer", "description": "Pythonic code", "tags": []},
            {"target_roles": [], "keywords": ["Python"], "must_have": [], "excluded": [], "locations": [], "min_salary": 0},
        )
        # 8 (no roles) + 0 (0/1 keyword) + 20 + 15 + 5 = 48
        self.assertEqual(result["score"], 48)

    def test_special_chars_in_tags(self):
        """Test SQL special characters in tags don't break matching."""
        result = score_job(
            {"title": "Engineer", "description": "Python", "tags": ["C++", "C#", "Node.js", "SQL"]},
            {"target_roles": [], "keywords": ["C++", "C#", "Node.js", "SQL"], "must_have": [], "excluded": [], "locations": [], "min_salary": 0},
        )
        # 8 + 35 (4/4) + 20 + 15 + 5 = 83
        self.assertEqual(result["score"], 83)

    def test_long_strings(self):
        """Test very long description and title."""
        long_desc = "Python " * 10000  # ~70k chars
        result = score_job(
            {"title": "Senior " * 100, "description": long_desc, "tags": []},
            {"target_roles": ["Senior"], "keywords": ["Python"], "must_have": [], "excluded": [], "locations": [], "min_salary": 0},
        )
        self.assertFalse(result["blocked"])
        self.assertGreater(result["score"], 0)

    def test_case_insensitive_matching(self):
        """Test that matching is case insensitive."""
        result = score_job(
            {"title": "PYTHON DEVELOPER", "description": "saas platform", "tags": []},
            {"target_roles": ["python developer"], "keywords": ["SAAS"], "must_have": [], "excluded": [], "locations": [], "min_salary": 0},
        )
        # 25 (role) + 35 (keyword) + 20 + 15 + 5 = 100
        self.assertEqual(result["score"], 100)

    def test_excluded_term_in_tags(self):
        """Test excluded term in tags blocks the job."""
        result = score_job(
            {"title": "Engineer", "description": "Great job", "tags": ["unpaid"]},
            {"target_roles": [], "keywords": [], "must_have": [], "excluded": ["unpaid"], "locations": [], "min_salary": 0},
        )
        self.assertTrue(result["blocked"])
        self.assertEqual(result["score"], 0)

    def test_remote_keyword_in_description(self):
        """Test 'remote' keyword in description matches location preference."""
        result = score_job(
            {"title": "Engineer", "description": "Fully remote position", "tags": [], "location": "NYC"},
            {"target_roles": [], "keywords": [], "must_have": [], "excluded": [], "locations": ["Europe"], "min_salary": 0},
        )
        # 8 (no roles) + 20 (no keywords) + 20 (no must_have) + 15 (remote matches) + 5 = 68
        self.assertEqual(result["score"], 68)


if __name__ == "__main__":
    unittest.main()
