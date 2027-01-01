"""Studio Test in the browser: the game reports to the server and the page follows."""
import json
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from cooker import studio
from cooker.web.app import Config, Links, create_app

STATIC = Path(__file__).resolve().parent.parent / "cooker" / "web" / "static"
NODE = """
globalThis.addEventListener = () => {}; globalThis.location = { search: "?lang=pl" }; globalThis.document = { documentElement: {} }; globalThis.localStorage = { getItem() {}, setItem() {} };
const { target, command, clockError } = await import(process.argv[1]);
const cases = JSON.parse(await new Response(process.stdin).text());
console.log(JSON.stringify({ out: cases.map((c) => target(...c)), lua: command("https://example.org/sync/a-b"),
  clocks: [clockError(80, 1040, 950, 1050), clockError(5080, 1040, 950, 1050), clockError(-2950, 1040, 950, 1050)] }));
"""


def state(**changes):
    return {"stamp": int(time.time() * 1000), "at": 12.5, "playing": True, "loaded": True, "name": "Go", "duration": 120, **changes}


class GameTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        app = create_app(Config({"COOKER_PASSWORD": "game-test-password", "COOKER_DATA": self.folder.name}))
        self.page = TestClient(app).__enter__()  # one loop for both, like the real server
        self.addCleanup(self.page.__exit__, None, None, None)
        self.page.headers["X-Cooker"] = "1"
        self.page.post("/login", json={"password": "game-test-password"})
        self.token = self.page.post("/api/link").json()["token"]

    def send(self, body, token=None):
        return self.page.post(f"/sync/{token or self.token}", content=body if isinstance(body, str) else json.dumps(body), headers={"X-Cooker": ""})

    def test_the_page_hears_the_game_at_once(self):
        first = self.page.get(f"/api/link/{self.token}?after=-1").json()
        self.assertEqual((first["n"], first["message"]), (0, None))
        heard = {}
        waiting = threading.Thread(target=lambda: heard.update(self.page.get(f"/api/link/{self.token}?after=0").json(), t=time.monotonic()))
        waiting.start()
        time.sleep(0.4)
        said = state()
        sent = time.monotonic()
        self.assertEqual(self.send(said).status_code, 200)
        waiting.join(5)
        self.assertEqual((heard["n"], heard["message"]), (1, said))
        self.assertLess(heard["t"] - sent, 0.5)
        self.assertLess(abs(heard["lag"]), 1000)
        self.send(state(stamp=said["stamp"] - 500, at=1))
        self.assertEqual(self.page.get(f"/api/link/{self.token}").json()["message"], said, "a late message changes nothing")

    def test_codes_and_messages_are_checked(self):
        self.assertEqual(self.send(state(), "abc-def").status_code, 404)
        self.assertEqual(self.send(state(), "a" + self.token).status_code, 404)
        for bad in ("{", "[]", "{}", state(at=5000), state(playing=1), state(name=3), state(duration=1e9), json.dumps(state(at=float("nan")))):
            self.assertEqual(self.send(bad).status_code, 400, bad)
        self.assertEqual(self.send("x" * 3000).status_code, 413)
        self.page.cookies.clear()
        self.assertEqual(self.page.get(f"/api/link/{self.token}").status_code, 401)
        self.assertEqual(self.page.post("/api/link").status_code, 401)

    def test_only_so_many_are_kept(self):
        links = Links(b"k")
        for _ in range(Links.LIMIT + 20):
            links.get(links.create())
        self.assertEqual(len(links.links), Links.LIMIT)

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_the_page_follows_like_the_desktop_app(self):
        now = 1_800_000_000_000
        track = {"name": "Żółć " * 12, "duration_ms": 120000}
        name = track["name"].encode()[:48].decode("utf-8", "ignore")
        cases = [(m, track, offset, now) for offset in (0, 30) for m in (
            None, state(stamp=now - 200, name=name), state(stamp=now - 200, name=name, playing=False), state(stamp=now, name=name, playing=False, at=0),
            state(stamp=now - 200, name="Other"), state(stamp=now - 200, name=name, duration=100), state(stamp=now - 200, name=name, loaded=False),
            state(stamp=now - 1000, name=name, at=119.5))]
        done = subprocess.run(["node", "--input-type=module", "-e", NODE, (STATIC / "game.js").as_uri()], input=json.dumps(cases), capture_output=True, text=True, check=True)
        out = json.loads(done.stdout)
        for case, got in zip(cases, out["out"]):
            status, playing, ms = studio.target(*case[:3], case[3] / 1000)
            self.assertEqual(got[:2], [status, playing])
            self.assertAlmostEqual(got[2], ms, places=2)
        self.assertEqual(out["clocks"], [0, 5040, -2990])
        self.assertNotIn("\n", out["lua"])
        self.assertIn("https://example.org/sync/a-b", out["lua"])


if __name__ == "__main__":
    unittest.main()
