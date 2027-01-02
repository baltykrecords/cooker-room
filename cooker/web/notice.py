"""Warns everybody with the page open that an update is coming.

python -m cooker.web.notice 10      the app will be updated in 10 minutes
python -m cooker.web.notice off     it will not

The server and this command share one small file in the data folder, so nothing has to be restarted to warn people."""
import json
import os
import sys
import time
from pathlib import Path

LAST_CALL = 120   # seconds before the update when no new analysis may start: it would not finish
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


def main():
    data = os.environ.get("COOKER_DATA") or "web-data"
    what = sys.argv[1] if len(sys.argv) == 2 else ""
    if what == "off":
        cancel(data)
        print("The warning is off.")
    elif what.replace(".", "", 1).isdigit() and 0 < float(what) <= 120:
        print("Everybody is warned. The update is at", time.strftime("%H:%M:%S UTC", time.gmtime(announce(data, float(what)))))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
