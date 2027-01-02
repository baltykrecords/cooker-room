"""The warning before an update: everybody hears it, no long work starts at the last moment, and it ends by itself."""
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from fastapi.testclient import TestClient

from cooker.web import notice
from cooker.web.app import Config, create_app


class NoticeTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.data = self.folder.name

    def page(self):
        page = TestClient(create_app(Config({"COOKER_PASSWORD": "notice-test-password", "COOKER_DATA": self.data})))
        page.headers["X-Cooker"] = "1"
        page.post("/login", json={"password": "notice-test-password"})
        return page

    def test_everybody_hears_it(self):
        page = self.page()
        self.assertIsNone(page.get("/api/queue").json()["update"])
        notice.announce(self.data, 10)
        self.assertAlmostEqual(page.get("/api/queue").json()["update"], 600, delta=5)
        notice.cancel(self.data)
        self.assertIsNone(page.get("/api/queue").json()["update"])

    def test_no_analysis_at_the_last_moment(self):
        page = self.page()
        sid = page.post("/api/sessions").json()["id"]
        send = lambda: page.put(f"/api/sessions/{sid}/audio?name=a.mp3", content=b"not music")
        notice.announce(self.data, 10)
        self.assertEqual(send().status_code, 415)  # accepted, only the file is bad
        notice.announce(self.data, 1)
        self.assertEqual(send().status_code, 503)

    def test_the_new_server_ends_it(self):
        old = self.page().get("/api/queue").json()["boot"]
        notice.announce(self.data, 0)
        new = self.page().get("/api/queue").json()
        self.assertIsNone(new["update"])
        self.assertNotEqual(new["boot"], old)
        notice.announce(self.data, 8)  # a crash in the middle of the countdown does not call it off
        self.assertIsNotNone(self.page().get("/api/queue").json()["update"])

    def test_forgotten_or_damaged(self):
        notice.announce(self.data, 1)
        with mock.patch("cooker.web.notice.time.time", return_value=__import__("time").time() + 60 + notice.FORGOTTEN + 1):
            self.assertIsNone(notice.left(self.data))
        notice._file(self.data).write_text("{", encoding="ascii")
        self.assertIsNone(notice.left(self.data))

    def test_command(self):
        run = lambda *a: subprocess.run([sys.executable, "-m", "cooker.web.notice", *a], env={**os.environ, "COOKER_DATA": self.data}, capture_output=True).returncode
        self.assertEqual(run("5"), 0)
        self.assertAlmostEqual(notice.left(self.data), 300, delta=10)
        self.assertEqual(run("off"), 0)
        self.assertIsNone(notice.left(self.data))
        self.assertNotEqual(run("soon"), 0)


if __name__ == "__main__":
    unittest.main()
