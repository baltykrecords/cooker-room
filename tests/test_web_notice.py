"""The warning before an update: everybody hears it, no long work starts at the last moment, and it ends by itself."""
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

import uvicorn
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
        self.assertNotEqual(run("1"), 0)  # too short for anybody to save


class StopTest(unittest.TestCase):
    """Whoever stops the server, people who have the page open get their time."""
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.app = create_app(Config({"COOKER_PASSWORD": "notice-test-password", "COOKER_DATA": self.folder.name}))
        self.server = notice.Server(uvicorn.Config(self.app), self.app)

    def test_nobody_there(self):
        notice.announce(self.folder.name, 10)
        self.server.handle_exit(signal.SIGTERM, None)
        self.assertTrue(self.server.should_exit)
        self.assertIsNone(notice.left(self.folder.name))  # the new server does not count down to an update that has been done

    def test_somebody_there(self):
        people = self.app.state.people
        people.heard("a", True)
        people.heard("b", False)
        pause = threading.Event().wait  # time.sleep is made short below, for everybody
        with mock.patch("cooker.web.notice.time.sleep", lambda s, real=time.sleep: real(0.01)):
            self.server.handle_exit(signal.SIGTERM, None)
            pause(0.3)
            self.assertAlmostEqual(notice.left(self.folder.name), 600, delta=5)
            self.server.handle_exit(signal.SIGTERM, None)  # the second request, and calling the warning off
            notice.cancel(self.folder.name)
            pause(0.3)
            self.assertFalse(self.server.should_exit)
            self.assertAlmostEqual(notice.left(self.folder.name), 600, delta=5)
            people.heard("b", True)
            people.left("a")
            people.working["a"] -= people.REFRESH
            pause(0.3)
            self.assertFalse(self.server.should_exit)  # b still works
            people.heard("b", False)  # only looks at the first screen
            pause(0.3)
            self.assertTrue(self.server.should_exit)
            self.assertIsNone(notice.left(self.folder.name))

    def test_nothing_open(self):
        self.app.state.people.heard("a", False)
        with mock.patch("cooker.web.notice.time.sleep", lambda s, real=time.sleep: real(0.01)):
            self.server.handle_exit(signal.SIGTERM, None)
            threading.Event().wait(0.3)
        self.assertTrue(self.server.should_exit)

    def test_closing_and_refreshing(self):
        people = self.app.state.people
        people.heard("a", True)
        people.left("a")
        self.assertTrue(people.somebody_works())  # perhaps only a refresh
        people.heard("new", True)
        people.working["a"] -= people.REFRESH
        self.assertTrue(people.somebody_works())
        people.heard("new", False)
        self.assertFalse(people.somebody_works())

    def test_time_cannot_be_set_too_short(self):
        for given, real in (("0", 5), ("1", 5), ("12", 12), ("500", 30), ("", 10)):
            with mock.patch.dict(os.environ, {"COOKER_UPDATE_MINUTES": given}):
                self.assertEqual(notice.minutes(), real)


if __name__ == "__main__":
    unittest.main()
