"""Warns everybody with the page open that an update is coming.

python -m cooker.web.notice 10      the app will be updated in 10 minutes (5 to 30)
python -m cooker.web.notice off     it will not

Nobody has to remember it: whoever stops or replaces the server while people have the page open, the server gives the warning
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


class Server(uvicorn.Server):
    """Does not let anybody cut people off. Docker asks a container to stop (an update, a restart, "down") with SIGTERM and
    waits for stop_grace_period. While somebody has the page open, that time is used for the countdown."""
    OPEN = 150  # seconds without a word from any page after which nobody is there; a page in the background speaks once a minute

    def __init__(self, config, app):
        super().__init__(config)
        self.app, self.stopping = app, False

    def somebody(self):
        return time.monotonic() - self.app.state.heard < self.OPEN

    def handle_exit(self, sig, frame):
        if self.stopping and sig == signal.SIGTERM:
            return None  # asking again does not shorten the time
        if sig != signal.SIGTERM or not self.somebody():  # Ctrl+C in a terminal stops at once
            return self._leave(sig, frame)
        self.stopping = True
        threading.Thread(target=self._count_down, args=(sig, frame), daemon=True).start()

    def _count_down(self, sig, frame):
        data = self.app.state.config.data
        seconds = left(data)
        if seconds is None:
            seconds = minutes() * 60
        end = time.time() + seconds
        print(f"Somebody is using the app. It stops in {seconds / 60:.1f} minutes, and they have been told.", flush=True)
        while self.somebody() and time.time() < end:
            if left(data) is None:  # also after "off": a stop that Docker has asked for cannot be taken back
                announce(data, (end - time.time()) / 60)
            time.sleep(0.5)
        if self.somebody():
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
