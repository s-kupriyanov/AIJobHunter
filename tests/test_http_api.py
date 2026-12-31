import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from jobhunter.app import Handler
from jobhunter import storage


class HttpApiTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = TemporaryDirectory()
        self.path_patch = patch("jobhunter.storage.database_path", return_value=Path(self.tempdir.name) / "db.sqlite3")
        self.path_patch.start()
        storage.initialize()
        storage.upsert_jobs([{
            "id": "remoteok:42", "source": "RemoteOK", "title": "Python Engineer", "company": "Example",
            "location": "Remote", "description": "Python developer", "salary_min": None, "salary_max": None,
            "url": "https://remoteok.com/42", "tags": "[]", "posted_at": None,
        }])
    def tearDown(self):
        self.path_patch.stop()
        self.tempdir.cleanup()

    def _make_handler(self) -> Handler:
        handler = Handler.__new__(Handler)
        handler.client_address = ("127.0.0.1", 12345)
        handler.request = Mock()
        handler.server = Mock()
        handler.server.rate_limiter = Mock()
        handler.server.rate_limiter.allow = Mock(return_value=True)
        return handler

    def test_static_assets_are_served(self):
        handler = self._make_handler()
        handler.path = "/app.js"
        handler.wfile = BytesIO()
        handler.send_response = Mock()
        handler.send_header = Mock()
        handler.end_headers = Mock()

        handler.do_GET()

        handler.send_response.assert_called_once_with(200)
        self.assertIn(("Content-Type", "text/javascript; charset=utf-8"), [call.args for call in handler.send_header.call_args_list])
        self.assertIn(b"loadJobs", handler.wfile.getvalue())

    def test_encoded_job_id_can_be_updated(self):
        handler = self._make_handler()
        handler.path = "/api/jobs/remoteok%3A42/status"
        handler._body = Mock(return_value={"status": "saved"})
        handler._json = Mock()

        handler.do_POST()

        handler._json.assert_called_once_with({"ok": True})
        self.assertEqual(storage.list_jobs("saved")[0]["id"], "remoteok:42")


if __name__ == "__main__":
    unittest.main()
