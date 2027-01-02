"""The web server: a shared password, uploads, one analysis at a time, and music that does not stay.

Settings come from the environment (see deploy/README.md):
  COOKER_PASSWORD       required, at least 10 characters
  COOKER_DATA           where uploads, the cache and the shared palettes live (default: ./web-data)
  COOKER_MAX_MINUTES    longest track accepted (default 10)
  COOKER_MAX_MB         largest upload accepted (default 100)
  COOKER_AUDIO_MINUTES  uploaded music and what was separated from it are deleted this long after the upload (default 60)
  COOKER_BASE_PATH      the path the app is published under, e.g. /narzedzia/analizator (the proxy strips it)
  COOKER_MAX_QUEUE      how many analyses may wait for their turn (default 8)
  COOKER_AWAY_SECONDS   someone whose browser has not asked for this long loses their place (default 180)
  COOKER_TRUST_PROXY    1 when a reverse proxy sits in front and sets X-Forwarded-For and X-Forwarded-Proto
"""
import math
import asyncio
import copy
import hashlib
import hmac
import json
import logging
import os
import secrets
import shutil
import threading
import time
import unicodedata
from pathlib import Path
from urllib.parse import quote

import soundfile as sf
from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from .. import __version__, about, chorus, design, ml, models, pipeline, stagefx, structure
from .. import editing
from . import notice
from .session import Editor, Refused, beat_grid_fits

log = logging.getLogger("cooker.web")
STATIC = Path(__file__).parent / "static"
EXTENSIONS = {".mp3": "audio/mpeg", ".wav": "audio/wav", ".flac": "audio/flac", ".ogg": "audio/ogg"}
COOKIE = "cooker_session"
LOGIN_DAYS = 7
JSON_LIMIT = 8 * 1024 * 1024
SESSION_IDLE_HOURS = 24
MAX_SESSIONS = 40
STORAGE_LIMIT = 2 * 1024 ** 3
SPEED_GUESS = 0.6  # seconds of work for one second of music, until the first analyses have been measured
CORRECTION_SECONDS = 20
LEFT = "You were away for too long, so your place in the queue went to the next person. Open the track again."


class Config:
    def __init__(self, env=os.environ):
        self.password = env.get("COOKER_PASSWORD", "")
        if len(self.password) < 10:
            raise SystemExit("Set COOKER_PASSWORD to the shared password (at least 10 characters).")
        self.data = Path(env.get("COOKER_DATA") or "web-data").resolve()
        self.max_minutes = float(env.get("COOKER_MAX_MINUTES") or 10)
        self.max_bytes = int(float(env.get("COOKER_MAX_MB") or 100) * 1024 * 1024)
        self.audio_seconds = float(env.get("COOKER_AUDIO_MINUTES") or 60) * 60
        self.trust_proxy = env.get("COOKER_TRUST_PROXY") == "1"
        self.cookie_path = "/".join(["", *filter(None, (env.get("COOKER_BASE_PATH") or "").split("/")), ""])
        self.max_queue = int(env.get("COOKER_MAX_QUEUE") or 8)
        self.away_seconds = float(env.get("COOKER_AWAY_SECONDS") or 180)


class Job:
    def __init__(self, kind, name, note="", length=0.0):
        self.kind, self.name, self.note = kind, name, note
        self.length = length  # seconds of music, for the estimate of the waiting time
        self.discard = None  # what to undo when the job never gets its turn
        self.status, self.error = "queued", ""
        self.progress, self.stage = editing.Progress(), ""
        self.created, self.started, self.cancelled = time.monotonic(), 0.0, False

    @property
    def running(self):
        return self.status in ("queued", "working")

    def report(self, stage, fraction):
        self.stage = stage
        self.progress.update(stage, fraction)

    def view(self):
        return {"kind": self.kind, "name": self.name, "note": self.note, "status": self.status, "error": self.error, "stage": self.stage,
                "step": self.progress.step, "value": self.progress.value,
                "elapsed": time.monotonic() - self.started if self.started else 0, "waiting": self.status == "queued"}


class Session:
    def __init__(self, sid, folder):
        self.id, self.folder = sid, folder
        self.editor = Editor()
        self.seen = time.time()
        self.audio, self.audio_name, self.audio_at, self.digest = None, None, 0.0, None  # the track on screen
        self.listen_settings = None
        self.project = None  # a saved project waiting for its audio
        self.job, self.ready = None, None
        self.uploading = False

    @property
    def busy(self):
        return self.job is not None and self.job.running


class Links:
    """What the game is playing, for the page that follows it (Studio Test). Studio cannot sign in, so the address
    it writes to holds a signed code. Only the last state is kept, in memory."""
    LIMIT = 200

    def __init__(self, key):
        self.key, self.links = key, {}

    def sign(self, code):
        return hmac.new(self.key, b"link:" + code.encode(), hashlib.sha256).hexdigest()[:32]

    def create(self):
        code = secrets.token_hex(8)
        return f"{code}-{self.sign(code)}"

    def get(self, token):
        code, _, signature = token.partition("-")
        if not hmac.compare_digest(self.sign(code).encode(), signature.encode()):
            raise HTTPException(404, "This code is no longer valid. Copy a new one in the analyzer.")
        link = self.links.pop(code, None) or {"n": 0, "message": None, "lag": 0.0, "lags": [], "event": asyncio.Event()}
        self.links[code] = link  # the one used last is at the end
        if len(self.links) > self.LIMIT:
            self.links.pop(next(iter(self.links)))
        return link

    @staticmethod
    def read(body):
        """The game's message, or None when it is not one."""
        try:
            m = json.loads(body.decode("utf-8", "replace"))  # a long name may be cut in the middle of a letter
            if (isinstance(m["name"], str) and len(m["name"]) <= 200 and type(m["playing"]) is bool and type(m["loaded"]) is bool
                    and all(type(m[k]) in (int, float) and math.isfinite(m[k]) for k in ("stamp", "at", "duration"))
                    and m["stamp"] > 0 and 0 <= m["duration"] <= 900 and -5 <= m["at"] <= m["duration"] + 5):
                return {k: m[k] for k in ("stamp", "at", "playing", "loaded", "name", "duration")}
        except (ValueError, KeyError, TypeError, OverflowError, RecursionError):
            pass
        return None

    def put(self, link, message):
        if link["message"] and message["stamp"] < link["message"]["stamp"] and link["message"]["stamp"] - message["stamp"] < 10000:
            return  # an older message that arrived late
        # the smallest delay of the last messages is the closest to the difference between the clocks
        link["lags"] = [*link["lags"], time.time() * 1000 - message["stamp"]][-10:]
        link.update(n=link["n"] + 1, message=message, lag=min(link["lags"]))
        link["event"].set()
        link["event"] = asyncio.Event()


class Store:
    """All open sessions, the analysis queue and the clean-up of uploaded music."""

    def __init__(self, config):
        self.config, self.sessions = config, {}
        self.lock = threading.RLock()
        # one at a time, first come, first served: the models need most of the memory
        self.turn = threading.Condition(self.lock)
        self.waiting = []  # (job, session, run)
        self.current = None  # (job, session)
        self.speed = SPEED_GUESS
        self.folder = config.data / "sessions"
        shutil.rmtree(self.folder, ignore_errors=True)  # nothing survives a restart
        self.folder.mkdir(parents=True, exist_ok=True)
        os.environ.setdefault("COOKER_CACHE", str(config.data / "cache"))
        for stale in pipeline.cache_dir().glob("*.npz"):
            stale.unlink(missing_ok=True)
        threading.Thread(target=self._work, daemon=True).start()
        threading.Thread(target=self._sweep_forever, daemon=True).start()

    # ----- sessions -----
    def create(self):
        with self.lock:
            if len(self.sessions) >= MAX_SESSIONS:
                idle = sorted((s for s in self.sessions.values() if not s.busy), key=lambda s: s.seen)
                if not idle:
                    raise HTTPException(503, "The server is busy. Try again in a few minutes.")
                self.drop(idle[0])
            sid = secrets.token_urlsafe(18)
            folder = self.folder / sid
            folder.mkdir()
            self.sessions[sid] = Session(sid, folder)
            return self.sessions[sid]

    def get(self, sid):
        with self.lock:
            session = self.sessions.get(sid)
        if not session:
            raise HTTPException(404, "This editing session has ended. Reload the page.")
        session.seen = time.time()
        return session

    def drop(self, session):
        with self.lock:
            self.sessions.pop(session.id, None)
        self.cancel(session)
        self.forget_audio(session)
        shutil.rmtree(session.folder, ignore_errors=True)

    def forget_audio(self, session):
        """Delete the uploaded track and everything separated from it. The map and the show stay."""
        with self.lock:
            digest, session.digest = session.digest, None
            if session.audio:
                session.audio.unlink(missing_ok=True)
                session.audio = None
            session.editor.signals = None
            if digest and not any(s.digest == digest for s in self.sessions.values()):
                (pipeline.cache_dir() / f"{digest}.npz").unlink(missing_ok=True)

    def keep_one_in_memory(self, newest):
        """Decoded audio and stems are large: only the latest track stays in memory, others are read again if needed."""
        with self.lock:
            for s in self.sessions.values():
                if s is not newest and not s.busy:
                    s.editor.signals = None

    def stored_bytes(self):
        return sum(f.stat().st_size for f in self.config.data.rglob("*") if f.is_file())

    def sweep(self, now=None):
        now = now or time.time()
        with self.lock:
            sessions = list(self.sessions.values())
        for s in sessions:
            if s.busy:
                continue
            if now - s.seen > SESSION_IDLE_HOURS * 3600:
                self.drop(s)
                continue
            if s.audio and now - s.audio_at > self.config.audio_seconds:
                with s.editor.lock:
                    self.forget_audio(s)
            for leftover in s.folder.glob("pending.*"):
                if now - leftover.stat().st_mtime > self.config.audio_seconds:
                    leftover.unlink(missing_ok=True)

    def _sweep_forever(self):
        while True:
            time.sleep(min(10, self.config.away_seconds / 3))
            try:
                self.drop_abandoned()
                self.sweep()
            except Exception:
                log.exception("clean-up failed")

    # ----- jobs and the queue -----
    def _work(self):
        while True:
            with self.turn:
                while not self.waiting:
                    self.turn.wait()
                job, session, run = self.waiting.pop(0)
                self.current = (job, session)
            try:
                run()
            except Exception:
                log.exception("a job could not be run")
            with self.lock:
                self.current = None
                if job.kind == "analyse" and job.status == "done" and job.length:
                    self.speed += 0.4 * ((time.monotonic() - job.started) / job.length - self.speed)

    def start(self, session, job, body, queued=True):
        """Run `body(progress, cancel)` for a session: in turn when it may need the models, at once when it does not."""
        session.job, session.ready = job, None

        def run():
            if job.cancelled:
                return self._give_up(job, "Analysis cancelled.")
            job.status, job.started = "working", time.monotonic()
            try:
                body(job.report, lambda: job.cancelled)
                job.status = "done"
            except ml.Cancelled:
                self._fail(job, "Analysis cancelled.")
            except MemoryError:
                self._fail(job, "Not enough memory. Turn on low memory mode or stem separation off, under Performance.")
            except Exception as error:  # shown to the user with the reason
                log.exception("job failed")
                text = str(error).replace(str(session.folder) + os.sep, "").replace("pending", job.name)
                self._fail(job, f"{type(error).__name__}: {text}")

        if queued:
            with self.turn:
                self.waiting.append((job, session, run))
                self.turn.notify()
        else:
            threading.Thread(target=run, daemon=True).start()

    def cancel(self, session, message="Analysis cancelled."):
        """A waiting job leaves the queue at once. A running one stops at its next step."""
        job = session.job
        if not job or not job.running:
            return
        job.cancelled = True
        with self.lock:
            length = len(self.waiting)
            self.waiting = [w for w in self.waiting if w[0] is not job]
            removed = len(self.waiting) < length
        if removed:
            self._give_up(job, message)

    def _give_up(self, job, message):
        if job.discard:
            job.discard()
        self._fail(job, message)

    def drop_abandoned(self, now=None):
        """A closed tab must not hold up the others: its place is given up once it has stopped asking."""
        now = now or time.time()
        with self.lock:
            gone = [session for _job, session, _run in self.waiting if now - session.seen > self.config.away_seconds]
        for session in gone:
            self.cancel(session, LEFT)
        with self.lock:  # the one being analyzed is stopped only if somebody else is waiting for the turn
            if self.current and self.waiting and now - self.current[1].seen > self.config.away_seconds:
                self.current[0].cancelled = True

    def _estimate(self, job):
        return CORRECTION_SECONDS if job.kind != "analyse" else max(10.0, job.length * self.speed)

    def _left(self):
        """Seconds until the job being worked on is done."""
        if not self.current:
            return 0.0
        job = self.current[0]
        elapsed = time.monotonic() - job.started if job.started else 0.0
        value = job.progress.value
        if value > 0.1 and elapsed > 6:
            return elapsed * (1 - value) / value
        return max(5.0, self._estimate(job) - elapsed)

    def line(self):
        """How many are being served and waiting, and how long a newcomer would wait."""
        with self.lock:
            return {"running": int(self.current is not None), "waiting": len(self.waiting),
                    "wait": round(self._left() + sum(self._estimate(job) for job, _s, _r in self.waiting)),
                    "full": len(self.waiting) >= self.config.max_queue}

    def view(self, job):
        if not job:
            return None
        out = job.view()
        with self.lock:
            for place, (other, _session, _run) in enumerate(self.waiting):
                if other is job:
                    out.update(position=place + 1, in_line=len(self.waiting), ahead=place + int(self.current is not None),
                               wait=round(self._left() + sum(self._estimate(j) for j, _s, _r in self.waiting[:place])))
        return out

    @staticmethod
    def _fail(job, message):
        job.status, job.error = "failed", message

    def analyse(self, session, pending, name, length):
        editor = session.editor
        settings = dict(editor.analysis_settings)
        project, session.project = session.project, None
        corrections = (project or {}).get("corrections", {})
        show_settings = copy.deepcopy(design.merged_settings(project["settings"]) if project else editor.settings)
        job = Job("analyse", name, length=length)

        def body(progress, cancel):
            signals = pipeline.listen(pending, settings, progress, cancel)
            signals.audio.name = name
            keep = project["map"]["sections"] if project else None
            layers = project["map"].get("instruments") if project else None
            music_map = pipeline.interpret(signals, settings, corrections, progress, cancel, keep, layers)
            events = None
            if not project:
                progress("Designing the show", 0.2)
                events = editing.compose(music_map, show_settings)
                ml.check(cancel)
            with editor.lock:
                editor.load_analysis(signals, music_map, events, project)
                old, old_digest = session.audio, session.digest
                final = session.folder / f"track-{secrets.token_hex(4)}{pending.suffix}"
                pending.rename(final)
                session.audio, session.audio_name, session.audio_at = final, name, time.time()
                session.digest, session.listen_settings = signals.audio.digest, settings
                if old:
                    old.unlink(missing_ok=True)
                with self.lock:
                    if old_digest and not any(s.digest == old_digest for s in self.sessions.values()):
                        (pipeline.cache_dir() / f"{old_digest}.npz").unlink(missing_ok=True)
                session.ready = editor.ready_lines(time.monotonic() - job.started, signals.models, bool(project))
            self.keep_one_in_memory(session)

        def cleaned(progress, cancel):
            try:
                body(progress, cancel)
            finally:
                discard()

        def discard():  # cancelled or failed: nothing keeps the upload
            if pending.exists():
                pending.with_suffix(".digest").unlink(missing_ok=True)
                pending.unlink(missing_ok=True)

        job.discard = discard
        self.start(session, job, cleaned)

    def reinterpret(self, session, changes, restore_corrections=None):
        """Apply corrections. Quick while the separated sound is still in memory."""
        editor = session.editor
        in_memory = editor.signals is not None
        if not in_memory and not session.audio:
            if restore_corrections is not None:
                editor.corrections = restore_corrections
            return False  # the music was already deleted: the browser sends it again
        job = Job("correct", editor.map["track"]["name"], "Applying your correction. This reuses the model results, so it is quick.",
                  length=editor.map["track"]["duration_ms"] / 1000)
        with editor.lock:
            body_job, done = editor.reinterpret_job(changes)

        def body(progress, cancel):
            signals = editor.signals
            if signals is None:
                if not session.audio:
                    raise RuntimeError("The music was deleted from the server. Make the change again.")
                signals = pipeline.listen(session.audio, session.listen_settings or dict(editor.analysis_settings), progress, cancel)
                signals.audio.name = session.audio_name
                session.digest = signals.audio.digest
                editor.signals = signals
            music_map = body_job(signals, progress, cancel)
            with editor.lock:
                done(music_map)
            self.keep_one_in_memory(session)

        def undo():
            if restore_corrections is not None:
                editor.corrections = restore_corrections
            with editor.lock:
                if editor.history:
                    editor.history.pop()

        def guarded(progress, cancel):
            try:
                body(progress, cancel)
            except BaseException:
                undo()
                raise

        job.discard = undo
        self.start(session, job, guarded, queued=not in_memory)
        return True


# ---------- the operations the browser may ask for ----------
def _with_ids(ids):
    return {"selected": ids} if ids is not None else {}


def _palette(result):
    return {"notice": result} if result else {}


def _evaluated(result):
    return {"evaluation": result} if result else {}


def _repaired(e, a):
    evaluation, notice = e.repair_show()
    return {"evaluation": evaluation, "notice": notice} if evaluation else {}


OPS = {
    "set_setting": lambda e, a: e.set_setting(a["key"], a["value"]),
    "set_mapping": lambda e, a: e.set_mapping(a["part"], a["group"]),
    "set_strobe": lambda e, a: e.set_strobe(a["key"], a["value"]),
    "set_effect": lambda e, a: e.set_effect(a["key"], a["value"]),
    "set_group_color": lambda e, a: e.set_group_color(a["group"], a.get("color")),
    "set_part_palette": lambda e, a: e.set_part_palette(a["part"], a["name"]),
    "set_analysis_setting": lambda e, a: e.set_analysis_setting(a["key"], a["value"]),
    "new_palette": lambda e, a: _palette(e.new_palette(a["name"], a["colors"])),
    "edit_current_palette": lambda e, a: _palette(e.edit_current_palette(a["name"], a["colors"])),
    "edit_palette": lambda e, a: _palette(e.edit_palette(a["index"], a["color"])),
    "delete_palette": lambda e, a: _palette(e.delete_palette()),
    "rebuild_all": lambda e, a: e.rebuild_all(),
    "undo": lambda e, a: e.undo(),
    "add_event": lambda e, a: _with_ids(e.add_event(a["kind"], a["t"])),
    "paste_events": lambda e, a: _with_ids(e.paste_events(a["clipboard"], a["at"])),
    "duplicate_events": lambda e, a: _with_ids(e.duplicate_events(a["ids"])),
    "disable_events": lambda e, a: e.disable_events(a["ids"]),
    "delete_events": lambda e, a: (e.delete_events(a["ids"]), {"selected": []})[1],
    "keep_suggestions": lambda e, a: e.keep_suggestions(a.get("ids", []), a.get("everything") is True),
    "move_events": lambda e, a: e.move_events(a["times"]),
    "inspect": lambda e, a: e.inspect(a["ids"], a["field"], a.get("value")),
    "rename_section": lambda e, a: e.rename_section(a["i"], a["name"]),
    "set_section_type": lambda e, a: e.set_section_type(a["i"], a["kind"]),
    "set_boundary": lambda e, a: e.set_boundary(a["i"], a["ms"]),
    "drag_boundary": lambda e, a: e.drag_boundary(a["i"], a["ms"]),
    "set_section_palette": lambda e, a: e.set_section_palette(a["i"], a["name"]),
    "set_section_color": lambda e, a: e.set_section_color(a["i"], a["k"], a["color"]),
    "set_section_lasers": lambda e, a: e.set_section_lasers(a["i"], a["mode"]),
    "set_moment_colour": lambda e, a: e.set_moment_colour(a["id"], a.get("color")),
    "split_section": lambda e, a: e.split_section(a["t"]),
    "merge_section": lambda e, a: e.merge_section(a["rows"], a["t"]),
    "delete_section": lambda e, a: e.delete_section(a["rows"], a["t"]),
    "duplicate_section": lambda e, a: e.duplicate_section(a["rows"], a["t"]),
    "regenerate_sections": lambda e, a: e.regenerate_sections(a["rows"], a["t"]),
    "add_segment": lambda e, a: {"picked": e.add_segment(a["name"], a["t"])},
    "change_segment": lambda e, a: e.change_segment(a["name"], a["k"], a["field"], a.get("value")),
    "evaluate_show": lambda e, a: _evaluated(e.evaluate_show()),
    "repair_show": _repaired,
    "new_variation": lambda e, a: _evaluated(e.new_variation()),
    "set_moments": lambda e, a: e.set_moments(a["chosen"]),
    "remove_strobes": lambda e, a: e.remove_strobes(),
    "add_peak_effects": lambda e, a: e.add_peak_effects(),
    "load_preset": lambda e, a: {"notice": e.load_preset(a["text"])},
    "export_report": lambda e, a: {"export": e.export_report()},
    "compare_map": lambda e, a: e.compare_map(a["text"]),
}
READ_ONLY = {"evaluate_show", "export_report", "set_analysis_setting"}
NEEDS_MAP = {"set_boundary", "drag_boundary", "export_report", "compare_map", "add_event", "rebuild_all", "change_segment", "move_events"}


def meta(config):
    missing = [spec["title"] for key, spec in models.MODELS.items() if key not in models.LEGACY and not models.installed(key)]
    try:
        providers = ", ".join(ml.providers("auto"))
    except Exception as error:
        providers = f"ONNX Runtime failed to load: {error}"
    status = "Models ready. Audio is analyzed on our server." if ml.available() and not missing else \
        f"Not installed on the server: {', '.join(missing) or 'ONNX Runtime'}. Until then signal processing is used instead."
    return {
        "version": __version__, "model_status": status, "providers": providers,
        "limits": {"minutes": config.max_minutes, "bytes": config.max_bytes, "audio_minutes": config.audio_seconds / 60},
        "groups": design.GROUPS, "labels": design.LABELS, "fixtures_count": design.FIXTURES, "patterns": design.PATTERNS, "moves": design.MOVES,
        "effects": design.EFFECTS, "fans": design.FANS, "flames": design.FLAMES, "laser_modes": design.LASER_MODES, "fires": design.FIRES,
        "laser_colours": design.LASER_COLOURS, "confetti_colours": design.CONFETTI_COLOURS, "tint_colours": design.TINT_COLOURS,
        "section_lasers": design.SECTION_LASERS, "energy": design.ENERGY, "density": list(design.DENSITY), "parts": design.PARTS,
        "song_palette_value": design.SONG, "auto_palette_value": design.AUTO, "builtin_palettes": list(design.PALETTES),
        "looks": {key: look["name"] for key, look in chorus.LOOKS.items()}, "section_types": structure.TYPES,
        "figures": {"lasers": stagefx.LASERS, "heads": stagefx.HEADS, "groups": stagefx.GROUPS},
        "templates": list(editing.TEMPLATES), "fx_names": editing.FX_NAMES, "flash_warning": editing.FLASH_WARNING,
        "lane_order": editing.LANE_ORDER, "lane_names": editing.LANE_NAMES, "lane_colors": editing.LANE_COLORS, "light_lanes": editing.LIGHT_LANES,
        "section_colors": editing.SECTION_COLORS, "effect_types": sorted(editing.EFFECT_TYPES), "snaps": editing.SNAPS,
        "steps": [label for _key, label, _names, _share in editing.STEPS], "palette_slots": editing.PALETTE_SLOTS,
        "fixtures": editing.FIXTURES, "about": about.content(about.WEB),
    }


def clean_name(filename):
    base = str(filename).replace("\\", "/").rsplit("/", 1)[-1]
    stem, _, _ext = base.rpartition(".")
    stem = "".join(c for c in (stem or base) if unicodedata.category(c)[0] != "C").strip()
    return stem[:120] or "track"


def create_app(config=None):
    config = config or Config()
    config.data.mkdir(parents=True, exist_ok=True)
    store = Store(config)
    secret_file = config.data / "secret"
    if not secret_file.exists():
        secret_file.write_text(secrets.token_hex(32), encoding="ascii")
        secret_file.chmod(0o600)
    # changing the password signs everyone out
    key = hashlib.sha256((secret_file.read_text(encoding="ascii") + "\0" + config.password).encode()).digest()
    links = Links(key)
    notice.after_start(config.data)
    boot = secrets.token_hex(8)  # tells an open page that the server was started again
    failures, failures_lock = [], threading.Lock()

    app = FastAPI(title="Cooker Room Song Analyzer", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.store, app.state.config, app.state.people = store, config, notice.Presence()

    def token(expires):
        return f"{expires}.{hmac.new(key, str(expires).encode(), hashlib.sha256).hexdigest()}"

    def signed_in(request):
        expires, _, _sig = request.cookies.get(COOKIE, "").partition(".")
        return expires.isdigit() and int(expires) > time.time() and hmac.compare_digest(token(int(expires)), request.cookies[COOKIE])

    def client(request):
        forwarded = request.headers.get("x-forwarded-for") if config.trust_proxy else None
        return forwarded.split(",")[-1].strip() if forwarded else (request.client.host if request.client else "?")

    def secure(request):
        proto = request.headers.get("x-forwarded-proto") if config.trust_proxy else None
        return (proto or request.url.scheme) == "https"

    @app.middleware("http")
    async def guard(request, call_next):
        path = request.scope["path"]
        if path.startswith("/api/"):
            if not signed_in(request):
                return JSONResponse({"detail": "Sign in again."}, 401)
            # a page on another site cannot set this header without permission this server never gives
            if request.method not in ("GET", "HEAD") and request.headers.get("x-cooker") != "1":
                return JSONResponse({"detail": "Refused."}, 403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Robots-Tag"] = "noindex, nofollow"
        response.headers["Content-Security-Policy"] = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                                                       "media-src 'self' blob:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
        if path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        elif path.startswith("/static/"):
            response.headers["Cache-Control"] = "no-cache"
        return response

    app.add_middleware(GZipMiddleware, minimum_size=2000)

    async def read_json(request):
        body = bytearray()
        async for chunk in request.stream():
            body += chunk
            if len(body) > JSON_LIMIT:
                raise HTTPException(413, "That file is too large.")
        try:
            data = json.loads(body or b"{}")
            assert isinstance(data, dict)
        except Exception:
            raise HTTPException(400, "That request could not be read.") from None
        return data

    # ----- pages and sign-in -----
    @app.get("/")
    def index(request: Request):
        return FileResponse(STATIC / ("index.html" if signed_in(request) else "login.html"), headers={"Cache-Control": "no-store"})

    @app.get("/healthz")
    def health():
        return {"ok": True}

    @app.post("/login")
    async def login(request: Request):
        if request.headers.get("x-cooker") != "1":
            raise HTTPException(403, "Refused.")
        data = await read_json(request)
        who, now = client(request), time.time()
        with failures_lock:
            failures[:] = [(ip, t) for ip, t in failures if now - t < 600]
            if len(failures) >= 100 or sum(ip == who for ip, _ in failures) >= 8:
                raise HTTPException(429, "Too many attempts. Wait ten minutes.")
        if not hmac.compare_digest(str(data.get("password", "")).encode(), config.password.encode()):
            with failures_lock:
                failures.append((who, now))
            raise HTTPException(401, "Wrong password.")
        expires = int(now) + LOGIN_DAYS * 86400
        response = JSONResponse({"ok": True})
        response.set_cookie(COOKIE, token(expires), max_age=LOGIN_DAYS * 86400, httponly=True, samesite="strict", secure=secure(request), path=config.cookie_path)
        return response

    @app.post("/logout")
    def logout():
        response = JSONResponse({"ok": True})
        response.delete_cookie(COOKIE, path=config.cookie_path)
        return response

    # ----- following the game -----
    @app.post("/sync/{token}")
    async def from_game(token: str, request: Request):
        link = links.get(token)
        body = bytearray()
        async for chunk in request.stream():
            body += chunk
            if len(body) > 2048:
                raise HTTPException(413, "That request could not be read.")
        message = Links.read(bytes(body))
        if not message:
            raise HTTPException(400, "That request could not be read.")
        links.put(link, message)
        return {"ok": True}

    @app.post("/api/link")
    def new_link():
        return {"token": links.create()}

    @app.get("/api/link/{token}")
    async def news(token: str, after: int = -1):
        """Answers as soon as the game says something new, or after 15 seconds."""
        link, began = links.get(token), time.monotonic()
        if link["n"] == after:
            try:
                await asyncio.wait_for(link["event"].wait(), 15)
            except asyncio.TimeoutError:
                pass
        return {"n": link["n"], "message": link["message"], "lag": link["lag"], "now": time.time() * 1000, "waited": (time.monotonic() - began) * 1000}

    # ----- the editor -----
    @app.get("/api/meta")
    def get_meta():
        return meta(config)

    @app.get("/api/queue")
    def get_queue(page: str = "", work: bool = False):
        app.state.people.heard(page[:40], work)
        return {**store.line(), "update": notice.left(config.data), "boot": boot}

    @app.post("/api/leave")
    def leave(page: str = ""):
        app.state.people.left(page[:40])  # an update does not wait for somebody who has closed the page
        return {"ok": True}

    def state(session, rev=None, extra=None):
        with session.editor.lock:
            out = session.editor.view(rev)
            out["job"] = store.view(session.job)
            left = max(0, config.audio_seconds - (time.time() - session.audio_at)) if session.audio else 0
            out["audio"] = {"name": session.audio_name, "on_server": bool(session.audio), "seconds_left": left}
            out["ready"] = session.ready
            if session.editor.deselect:
                out["selected"], session.editor.deselect = [], False
            out.update(extra or {})
            # encoded while locked: the lists inside belong to the editor and may change right after
            return Response(json.dumps(out, separators=(",", ":"), default=float), media_type="application/json")

    @app.post("/api/sessions")
    def new_session():
        return {"id": store.create().id}

    @app.get("/api/sessions/{sid}")
    def get_session(sid: str, rev: int | None = None):
        return state(store.get(sid), rev)

    @app.get("/api/sessions/{sid}/job")
    def get_job(sid: str):
        session = store.get(sid)
        return {"job": store.view(session.job)}

    @app.delete("/api/sessions/{sid}")
    def end_session(sid: str):
        store.drop(store.get(sid))
        return {"ok": True}

    @app.post("/api/sessions/{sid}/ready")
    def ready_seen(sid: str):
        store.get(sid).ready = None
        return {"ok": True}

    @app.post("/api/sessions/{sid}/saved")
    def saved(sid: str):
        store.get(sid).editor.dirty = False
        return {"ok": True}

    @app.post("/api/sessions/{sid}/cancel")
    def cancel(sid: str):
        store.cancel(store.get(sid))
        return {"ok": True}

    @app.put("/api/sessions/{sid}/audio")
    async def upload(sid: str, request: Request, name: str, restore: bool = False):
        session = store.get(sid)
        if session.busy or session.uploading:
            raise HTTPException(409, "Still working on the previous step.")
        session.uploading = True  # one upload at a time: two would write over each other
        try:
            return await receive(session, request, name, restore)
        finally:
            session.uploading = False

    async def receive(session, request, name, restore):
        suffix = ("." + name.rsplit(".", 1)[-1]).lower() if "." in name else ""
        if suffix not in EXTENSIONS:
            raise HTTPException(415, "Use WAV, FLAC, OGG or MP3.")
        too_big = HTTPException(413, f"The file is larger than {config.max_bytes // 1048576} MB.")
        if int(request.headers.get("content-length") or 0) > config.max_bytes:
            raise too_big
        soon = notice.left(config.data)
        if not restore and soon is not None and soon < notice.LAST_CALL:
            raise HTTPException(503, "The app is about to be updated. Open the track again in a few minutes.")
        if not restore and store.line()["full"]:
            raise HTTPException(429, f"The queue is full: {config.max_queue} analyses are already waiting. Try again in a few minutes.")
        if await run_in_threadpool(store.stored_bytes) > STORAGE_LIMIT:
            raise HTTPException(507, "The server has no room for another track right now. Try again later.")
        pending = session.folder / f"pending{suffix}"
        size = 0
        try:
            with open(pending, "wb") as out:
                async for chunk in request.stream():
                    size += len(chunk)
                    if size > config.max_bytes:
                        raise too_big
                    out.write(chunk)
            try:
                info = await run_in_threadpool(sf.info, str(pending))
            except Exception:
                raise HTTPException(415, f"Could not read {clean_name(name)}{suffix}. Use WAV, FLAC, OGG or MP3.") from None
            if info.duration > config.max_minutes * 60:
                raise HTTPException(413, f"The track is longer than {config.max_minutes:g} minutes.")
            if info.duration < 5:
                raise HTTPException(400, "The clip is shorter than 5 seconds.")
        except BaseException:
            pending.unlink(missing_ok=True)
            raise
        if restore:  # the same track again, after it was deleted from the server
            if not session.editor.map:
                pending.unlink(missing_ok=True)
                raise HTTPException(409, "There is no track open.")
            if abs(info.duration * 1000 - session.editor.map["track"]["duration_ms"]) > 200:
                pending.unlink(missing_ok=True)
                raise HTTPException(400, "That is not the same track: its length is different. Choose the file this show was made from.")
            final = session.folder / f"track-{secrets.token_hex(4)}{suffix}"
            pending.rename(final)
            session.audio, session.audio_name, session.audio_at = final, session.editor.map["track"]["name"], time.time()
        else:
            store.analyse(session, pending, clean_name(name), info.duration)
        return {"ok": True}

    @app.get("/api/sessions/{sid}/audio")
    def audio(sid: str):
        session = store.get(sid)
        if not session.audio or not session.audio.exists():
            raise HTTPException(410, "The music was deleted from the server.")
        return FileResponse(session.audio, media_type=EXTENSIONS[session.audio.suffix])

    @app.post("/api/sessions/{sid}/project")
    async def project(sid: str, request: Request):
        session = store.get(sid)
        data = await read_json(request)
        saved_project = data.get("project")
        if saved_project is None:
            session.project = None
            return {"ok": True}
        try:
            assert saved_project["format"] == "COOKER_PROJECT"
            assert isinstance(saved_project["events"], list) and len(saved_project["events"]) <= 5000
            assert all(isinstance(e["id"], int) and isinstance(e["t"], int) and isinstance(e["type"], str) for e in saved_project["events"])
            assert isinstance(saved_project["map"]["sections"], list) and isinstance(saved_project["settings"], dict)
            beats = saved_project["settings"].get("import_beats")
            assert not beats or beat_grid_fits(beats, 900)
        except Exception:
            raise HTTPException(400, "This is not a Cooker project file.") from None
        session.project = saved_project
        return {"audio": str(saved_project.get("audio", "")).replace("\\", "/").rsplit("/", 1)[-1][:200]}

    @app.get("/api/sessions/{sid}/rescue")
    def rescue(sid: str):
        """A copy of the show for the browser to keep, in case nobody saves it before the server stops."""
        session = store.get(sid)
        editor = session.editor
        with editor.lock:
            if not editor.map:
                raise HTTPException(409, "Open a track first.")
            return {"rev": editor.rev, "name": editor.map["track"]["name"], "preset": editor.export_report()["preset"],
                    "project": json.dumps(editor.project_data(f"{editor.map['track']['name']}{session.audio.suffix if session.audio else '.mp3'}"), default=float)}

    @app.get("/api/sessions/{sid}/download/{what}")
    def download(sid: str, what: str):
        session = store.get(sid)
        editor = session.editor
        with editor.lock:
            if not editor.map:
                raise HTTPException(409, "Open a track first.")
            name = editor.map["track"]["name"]
            if what == "project":
                suffix = session.audio.suffix if session.audio else ".mp3"
                filename, data = f"{name}.cooker.json", editor.project_data(f"{name}{suffix}")
                editor.dirty = False
            elif what == "map":
                filename, data = f"{name}.map.json", editor.map
            else:
                raise HTTPException(404, "Nothing here.")
            body = json.dumps(data, default=float)
        return Response(body, media_type="application/json", headers={"Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}"})

    def run_op(session, name, args, rev):
        editor = session.editor
        if session.busy:
            raise HTTPException(409, "Still working on the previous step.")
        if name in ("correct", "apply_bpm", "nudge", "clear_corrections", "reinterpret"):
            return reinterpret_op(session, name, args, rev)
        if name not in OPS:
            raise HTTPException(404, "Unknown operation.")
        with editor.lock:
            if name in NEEDS_MAP and not editor.map:
                raise HTTPException(409, "Open a track first.")
            history = len(editor.history)
            try:
                result = OPS[name](editor, args)
            except Refused as error:
                raise HTTPException(400, str(error)) from None
            except Exception:
                log.exception("operation %s failed", name)
                if len(editor.history) > history:
                    editor.undo()
                raise HTTPException(400, "That could not be done.") from None
            if name not in READ_ONLY:
                editor.rev += 1
            return state(session, rev, result if isinstance(result, dict) else None)

    def reinterpret_op(session, name, args, rev):
        editor = session.editor
        if not editor.map:
            raise HTTPException(409, "Open a track first.")
        before, changes = dict(editor.corrections), {}
        try:
            if name == "correct":
                editor.correction(args["values"])
            elif name == "apply_bpm":
                bpm = float(args["bpm"])
                if abs(bpm - editor.map["tempo"]["bpm"]) <= 0.005:
                    return state(session, rev)
                editor.correction({"bpm": bpm, "tempo_scale": None, "first_beat": editor.map["beats_ms"][0]})
            elif name == "nudge":
                editor.correction({"first_beat": editor.map["beats_ms"][0] + int(args["delta"])})
            elif name == "clear_corrections":
                editor.corrections = {}
            else:
                key, value = args["key"], float(args["value"])
                if key not in pipeline.DEFAULTS or not key.endswith("_sensitivity") or not 0.5 <= value <= 1.8:
                    raise Refused("Unknown setting.")
                changes = {key: value}
        except (Refused, KeyError, TypeError, ValueError) as error:
            editor.corrections = before
            raise HTTPException(400, str(error) if isinstance(error, Refused) else "That could not be done.") from None
        if not store.reinterpret(session, changes, before):
            return state(session, rev, {"need_audio": True})
        return state(session, rev)

    @app.post("/api/sessions/{sid}/op")
    async def operation(sid: str, request: Request):
        session = store.get(sid)
        data = await read_json(request)
        args = data.get("args") or {}
        if not isinstance(args, dict):
            raise HTTPException(400, "That request could not be read.")
        rev = data.get("rev")
        return await run_in_threadpool(run_op, session, str(data.get("op")), args, rev if isinstance(rev, int) else None)

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app
