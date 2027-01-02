"""Warns everybody with the page open that an update is coming.

python -m cooker.web.notice 10      the app will be updated in 10 minutes (5 to 30)
python -m cooker.web.notice off     it will not

Nobody has to remember it: whoever stops or replaces the server while people have a track open, the server gives the warning
itself and goes on working until the time is up (see Server below).

The server and this command share one small file in the data folder, so nothing has to be restarted to warn people."""
import json
import os
import signal
import sys
import threading
import time
from pathlib import Path

import uvicorn

LAST_CALL = 120   # seconds before the update when no new analysis may start: it would not finish
SHORTEST, LONGEST = 5, 30  # minutes of warning
FORGOTTEN = 900   # an update that did not come in this time is not coming


def _file(data):
    return Path(data) / "update.json"


def announce(data, minutes):
    at = time.time() + minutes * 60
    temporary = _file(data).with_suffix(".new")
    temporary.write_text(json.dumps({"at": at}), encoding="ascii")
    temporary.replace(_file(data))
    return at


def cancel(data):
    _file(data).unlink(missing_ok=True)


def left(data):
    """Seconds until the update, 0 when it is due, None when none is planned."""
    try:
        at = float(json.loads(_file(data).read_text(encoding="ascii"))["at"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    now = time.time()
    return None if now - at > FORGOTTEN else max(0.0, at - now)


def after_start(data):
    """The server has just started. If the update was due, this is it, and the warning goes away."""
    if left(data) is None or left(data) < 60:
        cancel(data)


def minutes():
    """How long people get. Never less than SHORTEST, whoever is updating, and less than stop_grace_period in docker-compose.yml."""
    return max(SHORTEST, min(LONGEST, float(os.environ.get("COOKER_UPDATE_MINUTES") or 10)))


class Presence:
    """Which pages are open, and which of them have a track open or being analysed: only those are worth waiting for."""
    SILENT = 150   # seconds without a word after which a page is gone; one in the background speaks once a minute
    REFRESH = 20   # a page that is closing may only be reloading

    def __init__(self):
        self.seen, self.working = -1e9, {}
        self.lock = threading.Lock()

    def heard(self, page, work):
        now = time.monotonic()
        with self.lock:
            self.seen = now
            self.working = {k: until for k, until in self.working.items() if until > now and k != page}
            if work and len(self.working) < 1000:
                self.working[page] = now + self.SILENT

    def left(self, page):
        with self.lock:
            if page in self.working:
                self.working[page] = min(self.working[page], time.monotonic() + self.REFRESH)

    def somebody_works(self):
        now = time.monotonic()
        with self.lock:
            return any(until > now for until in self.working.values())

    def somebody_looks(self):
        return time.monotonic() - self.seen < self.SILENT


class Server(uvicorn.Server):
    """Does not let anybody cut people off. Docker asks a container to stop (an update, a restart, "down") with SIGTERM and
    waits for stop_grace_period. While somebody has a track open, that time is used for the countdown. It ends as soon as
    the last of them closes the page."""

    def __init__(self, config, app):
        super().__init__(config)
        self.app, self.people, self.stopping = app, app.state.people, False

    def handle_exit(self, sig, frame):
        if self.stopping and sig == signal.SIGTERM:
            return None  # asking again does not shorten the time
        if sig != signal.SIGTERM or not self.people.somebody_looks():  # Ctrl+C in a terminal stops at once
            return self._leave(sig, frame)
        self.stopping = True
        threading.Thread(target=self._count_down, args=(sig, frame), daemon=True).start()

    def _count_down(self, sig, frame):
        data = self.app.state.config.data
        seconds = left(data)
        if seconds is None:
            seconds = minutes() * 60
        end = time.time() + seconds
        if self.people.somebody_works():
            print(f"Somebody is using the app. It stops in {seconds / 60:.1f} minutes or when they leave.", flush=True)
        while self.people.somebody_works() and time.time() < end:
            if left(data) is None:  # also after "off": a stop that Docker has asked for cannot be taken back
                announce(data, (end - time.time()) / 60)
            time.sleep(0.5)
        if self.people.somebody_looks():
            announce(data, 0)
            time.sleep(6)  # every open page hears that it is now
        self._leave(sig, frame)

    def _leave(self, sig, frame):
        # this was the update: the next run of the server must not go on counting down to it
        cancel(self.app.state.config.data)
        super().handle_exit(sig, frame)


def main():
    data = os.environ.get("COOKER_DATA") or "web-data"
    what = sys.argv[1] if len(sys.argv) == 2 else ""
    if what == "off":
        cancel(data)
        print("The warning is off.")
    elif what.replace(".", "", 1).isdigit() and SHORTEST <= float(what) <= LONGEST:
        print("Everybody is warned. The update is at", time.strftime("%H:%M:%S UTC", time.gmtime(announce(data, float(what)))))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
