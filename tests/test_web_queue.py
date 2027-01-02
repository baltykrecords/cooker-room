"""The line of people waiting for an analysis: places, leaving, a full line and the sub-path cookie."""
import io
import tempfile
import threading
import time
import unittest

import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient

from cooker import ml
from cooker.web.app import Config, Job, create_app


def wait_until(check, seconds=5):
    end = time.monotonic() + seconds
    while not check():
        if time.monotonic() > end:
            raise AssertionError("timed out")
        time.sleep(0.01)


class QueueTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.config = Config({"COOKER_PASSWORD": "queue-test-password", "COOKER_DATA": self.folder.name,
                              "COOKER_MAX_QUEUE": "2", "COOKER_AWAY_SECONDS": "600", "COOKER_BASE_PATH": "/narzedzia/analizator"})
        self.app = create_app(self.config)
        self.store = self.app.state.store
        self.client = TestClient(self.app)
        self.release = threading.Event()

    def tearDown(self):
        self.release.set()
        wait_until(lambda: not self.store.current and not self.store.waiting)
        self.folder.cleanup()

    def enter(self, name, discarded):
        session = self.store.create()
        job = Job("analyse", name, length=100)
        job.discard = lambda: discarded.append(name)

        def body(progress, cancel):
            while not self.release.wait(0.01):
                if cancel():
                    raise ml.Cancelled()

        self.store.start(session, job, body)
        return session

    def test_places_leaving_and_abandoned_tabs(self):
        discarded = []
        first = self.enter("first", discarded)
        wait_until(lambda: first.job.status == "working")
        second, third, fourth = (self.enter(n, discarded) for n in ("second", "third", "fourth"))
        self.assertEqual(self.store.line()["running"], 1)
        self.assertEqual(self.store.line()["waiting"], 3)
        view = self.store.view(third.job)
        self.assertEqual((view["position"], view["ahead"], view["in_line"]), (2, 2, 3))
        self.assertGreater(view["wait"], self.store.view(second.job)["wait"])

        self.store.cancel(second)  # leaves at once, and the others move up
        self.assertEqual((second.job.status, discarded), ("failed", ["second"]))
        self.assertEqual(self.store.view(third.job)["position"], 1)

        third.seen -= 601  # a closed tab stops asking
        self.store.drop_abandoned()
        self.assertEqual(third.job.status, "failed")
        self.assertIn("away", third.job.error)
        self.assertEqual(self.store.view(fourth.job)["position"], 1)

        first.seen -= 601  # the running one is stopped only because somebody waits
        self.store.drop_abandoned()
        wait_until(lambda: fourth.job.status == "working")
        self.assertEqual(first.job.status, "failed")
        self.assertEqual(discarded, ["second", "third"])

        fourth.seen -= 601  # nobody waits: it may finish
        self.store.drop_abandoned()
        self.assertFalse(fourth.job.cancelled)

    def test_full_queue_cookie_path_and_sign_in(self):
        self.assertEqual(self.client.get("/api/queue").status_code, 401)
        reply = self.client.post("/login", json={"password": "queue-test-password"}, headers={"X-Cooker": "1"})
        self.assertIn("Path=/narzedzia/analizator/;", reply.headers["set-cookie"])
        self.client.cookies.set("cooker_session", reply.cookies["cooker_session"])  # the test client has no sub-path
        line = self.client.get("/api/queue").json()
        self.assertTrue(line.pop("boot"))
        self.assertEqual(line, {"running": 0, "waiting": 0, "wait": 0, "full": False, "update": None})

        discarded = []
        first = self.enter("first", discarded)
        wait_until(lambda: first.job.status == "working")
        self.enter("second", discarded), self.enter("third", discarded)
        sid = self.client.post("/api/sessions", headers={"X-Cooker": "1"}).json()["id"]
        track = io.BytesIO()
        sf.write(track, np.zeros(44100 * 6), 44100, format="WAV")
        refused = self.client.put(f"/api/sessions/{sid}/audio?name=a.wav", content=track.getvalue(), headers={"X-Cooker": "1"})
        self.assertEqual(refused.status_code, 429)
        self.assertIn("queue is full", refused.json()["detail"])


if __name__ == "__main__":
    unittest.main()
