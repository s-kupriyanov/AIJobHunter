import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jobhunter import storage


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tempdir.name) / "jobs.sqlite3"
        self.path_patch = patch("jobhunter.storage.database_path", return_value=self.db_path)
        self.path_patch.start()
        storage.initialize()

    def tearDown(self):
        self.path_patch.stop()
        self.tempdir.cleanup()

    def test_profile_round_trip(self):
        profile = storage.save_profile({"target_roles": [" PM ", "PM"], "keywords": ["Python"], "min_salary": "80000"})

        self.assertEqual(profile["target_roles"], ["PM"])
        self.assertEqual(profile["keywords"], ["Python"])
        self.assertEqual(profile["min_salary"], 80000)

    def test_job_upsert_preserves_pipeline_status(self):
        job = {
            "id": "remoteok:123", "source": "RemoteOK", "title": "Engineer", "company": "Example",
            "location": "Remote", "description": "Python", "salary_min": None, "salary_max": None,
            "url": "https://remoteok.com/123", "tags": '["Python"]', "posted_at": None,
        }
        storage.upsert_jobs([job])
        self.assertTrue(storage.set_job_status("remoteok:123", "saved"))
        job["title"] = "Senior Engineer"
        storage.upsert_jobs([job])

        saved = storage.list_jobs("saved")
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["title"], "Senior Engineer")
        self.assertEqual(saved[0]["tags"], ["Python"])

    def test_invalid_profile_is_rejected(self):
        with self.assertRaises(ValueError):
            storage.save_profile({"keywords": "Python"})


if __name__ == "__main__":
    unittest.main()
