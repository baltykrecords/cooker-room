"""Timeline: sections, waveform and beat grid, analysis layers and lighting lanes."""
import bisect

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from ..editing import EFFECT_TYPES, LANE_COLORS, LANE_NAMES, LANE_ORDER, LIGHT_LANES, SECTION_COLORS, SNAPS

LEFT = 104
RULER, SECTION, WAVE = 16, 34, 66
ANALYSIS_H, LIGHT_H = 14, 23
EFFECTS, EFFECTS_H = 6, 50  # the last lane is taller: its events lie in up to three rows
RAINBOW = ["#ff3030", "#ffb000", "#ffee30", "#30e060", "#30c8ff", "#5060ff", "#d050ff"]


def lane_of(e):
    kind = e["type"]
    if kind in EFFECT_TYPES:
        return 6
    if kind == "lasers":
        return 5
    if kind == "movement":
        return 3
    if kind in ("fade", "set_color", "set_intensity", "effect", "group_enable", "group_disable", "reset"):
        return 0
    groups = e.get("groups") or []
    if "DANCE_FLOOR" in groups or groups[:1] == ["FLOOR_LEDS"]:
        return 1
    if "MOVING_HEADS" in groups or "SPOTLIGHTS" in groups:
        return 3
    if "PIXEL_TUBES" in groups:
        return 4
    return 2


def colour_of(e):
    """"rainbow", a list of colours, or one colour."""
    return (e["type"] == "lasers" and e["value"] != "off" and e.get("colors")) or e.get("color") or ("#c0602c" if e["type"] in EFFECT_TYPES else "#8a6a52")


def end_of(e):
    return e["t"] + (e.get("dur") or (e["times"][-1] + 200 if e.get("times") else 0))


class Timeline(QWidget):
    seek = Signal(int)
    selection_changed = Signal()
    about_to_edit = Signal()
    events_moved = Signal()
    boundary_moved = Signal()
    view_changed = Signal()

    def __init__(self, app):
        super().__init__()
        self.app = app
        self.start, self.span = 0.0, 90000.0
        self.snap = "Beat"
        self.drag = None
        self.hidden = set()
        self.picked = None  # (layer name, segment index)
        self.stack, self.next = [], None  # the events under the last click, and the one a second click takes
        self.fit_height()
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    # ----- analysis lanes -----
    def lanes(self):
        have = (self.app.map or {}).get("instruments", {}).get("layers", {})
        out = [n for n in LANE_ORDER if n in have and n not in self.hidden and (have[n]["segments"] or n in ("kick", "bass", "vocals"))]
        return out + ([] if "harmony" in self.hidden else ["harmony"])

    def fit_height(self):
        self.setMinimumHeight(RULER + SECTION + WAVE + ANALYSIS_H * len(self.lanes()) + LIGHT_H * (len(LIGHT_LANES) - 1) + EFFECTS_H + 4)

    # ----- coordinates -----
    def x(self, ms):
        return LEFT + (ms - self.start) / self.span * (self.width() - LEFT)

    def ms(self, x):
        return self.start + (x - LEFT) / max(1, self.width() - LEFT) * self.span

    def lights_top(self):
        return RULER + SECTION + WAVE + ANALYSIS_H * len(self.lanes())

    def duration(self):
        return self.app.map["track"]["duration_ms"] if self.app.map else 1

    def set_view(self, start, span):
        self.span = float(min(max(2000, span), max(2000, self.duration())))
        self.start = float(min(max(0, start), max(0, self.duration() - self.span)))
        self.view_changed.emit()
        self.update()

    def zoom(self, factor, around=None):
        around = self.start + self.span / 2 if around is None else around
        span = min(max(2000, self.span * factor), self.duration())
        self.set_view(around - (around - self.start) * span / self.span, span)

    def snapped(self, ms):
        m = self.app.map
        if self.snap == "Off" or not m:
            return int(round(ms))
        grid = m["downbeats_ms"] if self.snap.startswith("Downbeat") else m["beats_ms"]
        if not grid:
            return int(round(ms))
        divide = {"Eighth": 2, "Sixteenth": 4}.get(self.snap, 1)
        i = max(0, bisect.bisect_right(grid, ms) - 1)
        a = grid[i]
        step = (grid[i + 1] - a if i + 1 < len(grid) else 60000 / m["tempo"]["bpm"]) / divide
        if divide > 1:
            return int(round(a + round((ms - a) / step) * step))
        return min(grid[max(0, i - 1):i + 2], key=lambda g: abs(g - ms))

    # ----- painting -----
    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#000000"))
        m = self.app.map
        if not m:
            p.setPen(QColor("#b59c8d"))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Open a track to see its timeline")
            return
        w, h = self.width(), self.height()
        visible = lambda a, b: b >= self.start and a <= self.start + self.span
        small = QFont(self.font())
        small.setPixelSize(10)
        p.setFont(small)
        text = QColor("#f4e6d0")
        dim = QColor("#b59c8d")
        step = next(s for s in (1000, 5000, 10000, 30000, 60000) if self.span / s <= 14)
        t = int(self.start // step + 1) * step
        p.setPen(dim)
        while t < self.start + self.span:
            p.drawText(int(self.x(t)) + 2, 11, f"{t // 60000}:{t // 1000 % 60:02d}")
            t += step
        for s in m["sections"]:
            if visible(s["start"], s["end"]):
                x, x2 = self.x(s["start"]), self.x(s["end"])
                p.fillRect(QRectF(x, RULER, x2 - x - 1, SECTION - 2), QColor(SECTION_COLORS.get(s["type"], "#444")))
                p.setPen(text)
                label = s["name"] + ("" if s["user"] else f"  {int(s['confidence'] * 100)}%")
                p.drawText(QRectF(x + 4, RULER, x2 - x - 6, SECTION - 2), Qt.AlignmentFlag.AlignVCenter, label)
                p.fillRect(QRectF(x - 1, RULER, 2, h), QColor("#7a5030"))
        top = RULER + SECTION
        wave = self.app.wave
        if wave is not None:
            per = self.duration() / len(wave)
            p.setPen(QColor(244, 230, 208, 110))
            for px in range(LEFT, w, 2):
                i = int(self.ms(px) / per)
                if 0 <= i < len(wave):
                    v = float(wave[i]) * (WAVE - 14) / 2
                    p.drawLine(px, int(top + WAVE / 2 - v), px, int(top + WAVE / 2 + v))
        if self.span < 60000:
            p.setPen(QColor(244, 230, 208, 40))
            for b in m["beats_ms"]:
                if visible(b, b):
                    p.drawLine(int(self.x(b)), top, int(self.x(b)), h)
        for n, b in enumerate(m["downbeats_ms"]):
            if visible(b, b):
                p.setPen(QColor(244, 230, 208, 80))
                p.drawLine(int(self.x(b)), top, int(self.x(b)), h)
                if self.span < 80000 or n % 4 == 0:
                    p.setPen(dim)
                    p.drawText(int(self.x(b)) + 2, top + 10, str(n + 1))
        for t in getattr(self.app, "grid_flags", []):
            if visible(t,t):
                p.fillRect(int(self.x(t))-1, top+WAVE-9, 3, 9, QColor("#ffba4a"))
        # analysis layers: bar height is activity, opacity is confidence, outlines are detected segments
        y = top + WAVE
        data = m.get("instruments", {})
        step = data.get("step_ms", 500)
        for n, name in enumerate(self.lanes()):
            top_l = y + n * ANALYSIS_H
            p.setPen(dim)
            p.drawText(4, top_l + 11, LANE_NAMES[name])
            if name == "harmony":
                for c in m.get("harmony", {}).get("chords", []):
                    if c["chord"] != "-" and visible(c["start"], c["end"]):
                        r = QRectF(self.x(c["start"]), top_l + 1, max(1, self.x(c["end"]) - self.x(c["start"]) - 1), ANALYSIS_H - 2)
                        p.fillRect(r, QColor(255, 201, 77, int(25 + 110 * c["confidence"])))
                        if r.width() > 20:
                            p.setPen(QColor("#f4e6d0"))
                            p.drawText(r, Qt.AlignmentFlag.AlignCenter, c["chord"])
                continue
            layer = data["layers"][name]
            base = QColor(LANE_COLORS[name])
            first, last = max(0, int(self.start // step)), min(len(layer["intensity"]), int((self.start + self.span) // step) + 2)
            for i in range(first, last):
                value, confidence = layer["intensity"][i], layer["confidence"][i]
                if value > 0.02 and confidence > 0.05:
                    base.setAlphaF(0.12 + 0.88 * min(1, confidence))
                    hv = max(1.5, value * (ANALYSIS_H - 3))
                    p.fillRect(QRectF(self.x(i * step), top_l + ANALYSIS_H - 1 - hv, max(1, self.x((i + 1) * step) - self.x(i * step)), hv), base)
            for k, seg in enumerate(layer["segments"]):
                if not visible(seg["start"], seg["end"]):
                    continue
                r = QRectF(self.x(seg["start"]), top_l + 1, self.x(seg["end"]) - self.x(seg["start"]), ANALYSIS_H - 2)
                p.setPen(QPen(QColor("#ffffff") if self.picked == (name, k) else QColor(LANE_COLORS[name]), 2 if self.picked == (name, k) else 1))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawRect(r)
                if seg["entrance"] == "gradual" and seg["fade_ms"]:
                    p.drawLine(int(r.left()), int(r.bottom()), int(min(r.right(), self.x(seg["start"] + seg["fade_ms"]))), int(r.top()))
            if name in ("kick", "snare", "hats") and self.span < 60000:
                kinds = {"kick": ("kick",), "snare": ("snare", "clap"), "hats": ("closed_hat", "open_hat", "cymbal")}[name]
                for d in m["drums"]:
                    if d["type"] in kinds and visible(d["t"], d["t"]):
                        p.fillRect(QRectF(self.x(d["t"]), top_l + 2, 2, ANALYSIS_H - 4), QColor("#ffffff"))
        # lighting lanes
        y = self.lights_top()
        for i, name in enumerate(LIGHT_LANES):
            p.fillRect(QRectF(LEFT, y + i * LIGHT_H, w - LEFT, 1), QColor("#3d1606"))
            p.setPen(dim)
            p.drawText(4, y + i * LIGHT_H + 18, name)
        p.setClipRect(LEFT, y, w - LEFT, h - y)
        rows = self.rows()
        for e in sorted(self.app.events, key=lambda e: e["id"] in self.app.selected):  # the selected ones on top
            if not visible(e["t"], end_of(e)):
                continue
            x, top_e, width, high = self.box(e, rows)
            look = colour_of(e)
            many = RAINBOW if look == "rainbow" else look if isinstance(look, list) else None
            colour = QColor(many[0] if many else look)
            alpha = 0.22 if e.get("off") else 1.0
            if e.get("times"):
                colour.setAlphaF(0.25 * alpha)
                p.fillRect(QRectF(x, top_e, width, high), colour)
                colour.setAlphaF(alpha)
                for off in e["times"]:
                    px = self.x(e["t"] + off)
                    if LEFT <= px <= w:
                        p.fillRect(QRectF(px, top_e, 2, high), colour)
            else:
                colour.setAlphaF(0.65 * alpha)
                p.fillRect(QRectF(x, top_e, width - 1, high), colour)
                colour.setAlphaF(alpha)
                p.fillRect(QRectF(x, top_e, 3, high), colour)
                for n, c in enumerate(many or []):
                    colour = QColor(c)
                    colour.setAlphaF(0.85 * alpha)
                    p.fillRect(QRectF(x, top_e + n * high / len(many), max(3.0, width - 1), high / len(many) + 0.3), colour)
            if width > 46 and high > 9:
                p.setPen(QColor("#ffffff"))
                p.drawText(QRectF(x + 6, top_e, width - 8, high), Qt.AlignmentFlag.AlignVCenter, str(e.get("pattern") or e.get("value") or e["type"]))
            if e["id"] in self.app.selected:
                p.setPen(QPen(QColor("#ffffff"), 2))
                p.drawRect(QRectF(x, top_e - 1, max(6.0, width - 1), high + 2))
        p.setClipping(False)
        if self.app.loop:
            a, b = self.app.loop
            p.fillRect(QRectF(self.x(a), 0, self.x(b) - self.x(a), RULER), QColor(255, 156, 50, 70))
        px = self.x(self.app.player.position_ms())
        if px >= LEFT:
            p.fillRect(QRectF(px - 1, 0, 2, h), QColor("#ffffff"))

    # ----- interaction -----
    def rows(self):
        """Effects that would cover each other get rows of their own: {id: (row, rows)}."""
        out, cluster, ends, far = {}, [], [], float("-inf")

        def close():
            out.update({i: (row, len(ends)) for i, row in cluster})
        for e in sorted((e for e in self.app.events if lane_of(e) == EFFECTS), key=lambda e: (e["t"], e["id"])):
            a = self.x(e["t"])
            b = max(a + 6, self.x(end_of(e)))
            if a >= far:
                close()
                cluster, ends, far = [], [], float("-inf")
            row = next((n for n, end in enumerate(ends) if end <= a), None)
            if row is None:
                row = len(ends) if len(ends) < 3 else ends.index(min(ends))
            if row == len(ends):
                ends.append(b)
            ends[row] = max(ends[row], b)
            cluster.append((e["id"], row))
            far = max(far, b)
        close()
        return out

    def box(self, e, rows):
        """Where an event is drawn: x, y, width, height."""
        lane, x = lane_of(e), self.x(e["t"])
        width, top = max(5.0, self.x(end_of(e)) - x), self.lights_top() + lane * LIGHT_H + 3
        if lane != EFFECTS:
            return x, top, width, LIGHT_H - 7
        row, count = rows.get(e["id"], (0, 1))
        high = (EFFECTS_H - 7) / count
        return x, top + row * high, width, high - (2 if count > 1 else 0)

    def events_at(self, x, y):
        """Every event under the pointer, the best match first."""
        lane, rows, found = min(EFFECTS, int((y - self.lights_top()) // LIGHT_H)), self.rows(), []
        for e in self.app.events:
            if lane_of(e) == lane:
                a, top, width, high = self.box(e, rows)
                if a - 3 <= x <= a + max(6, width):
                    found.append((not top - 1 <= y <= top + high + 1, abs(x - a), e))
        return [e for _, _, e in sorted(found, key=lambda f: f[:2])]

    def neighbours(self, e):
        """The events that lay under the last click, if `e` is one of them."""
        if e["id"] not in self.stack:
            return []
        return sorted((q for q in self.app.events if q["id"] in self.stack), key=lambda q: (q["t"], q["id"]))[:12]

    def mousePressEvent(self, ev):
        m = self.app.map
        if not m:
            return
        x, y = ev.position().x(), ev.position().y()
        if RULER <= y < RULER + SECTION:
            for i, s in enumerate(m["sections"]):
                if i and abs(self.x(s["start"]) - x) < 7:
                    self.about_to_edit.emit()
                    self.drag = ("edge", i)
                    return
        lane = int((y - (RULER + SECTION + WAVE)) // ANALYSIS_H)
        if 0 <= lane < len(self.lanes()) and y >= RULER + SECTION + WAVE and self.lanes()[lane] != "harmony":
            name, at = self.lanes()[lane], self.ms(x)
            for k, seg in enumerate(m["instruments"]["layers"][name]["segments"]):
                if seg["start"] <= at <= seg["end"]:
                    self.picked, self.app.selected = (name, k), set()
                    self.selection_changed.emit()
                    self.update()
                    return
        if y < self.lights_top():
            self.seek.emit(int(max(0, self.ms(x))))
            self.drag = ("scrub",)
            return
        self.picked = None
        shift = ev.modifiers() & Qt.KeyboardModifier.ShiftModifier
        here = self.events_at(x, y)
        again = len(here) > 1 and not shift and len(self.app.selected) == 1 and next((q for q in here if q["id"] in self.app.selected), None)
        e = again or (here[0] if here else None)  # a selected event can be dragged; a second click takes the next one under it
        if not again or {q["id"] for q in here} != set(self.stack):
            self.stack = [q["id"] for q in here]
        self.next = self.stack[(self.stack.index(e["id"]) + 1) % len(self.stack)] if again else None
        if e:
            if shift:
                self.app.selected ^= {e["id"]}
            elif e["id"] not in self.app.selected:
                self.app.selected = {e["id"]}
            self.drag = ["move", x, False, [(q, q["t"]) for q in self.app.events if q["id"] in self.app.selected], e["t"]]
        else:
            if not shift:
                self.app.selected = set()
            self.drag = ("pan", x, self.start)
        self.selection_changed.emit()
        self.update()

    def mouseMoveEvent(self, ev):
        x, y = ev.position().x(), ev.position().y()
        if not self.drag:
            near = RULER <= y < RULER + SECTION and self.app.map and any(i and abs(self.x(s["start"]) - x) < 7 for i, s in enumerate(self.app.map["sections"]))
            self.setCursor(Qt.CursorShape.SizeHorCursor if near else Qt.CursorShape.ArrowCursor)
            return
        kind = self.drag[0]
        if kind == "scrub":
            self.seek.emit(int(max(0, self.ms(x))))
        elif kind == "pan":
            self.set_view(self.drag[2] - (x - self.drag[1]) / max(1, self.width() - LEFT) * self.span, self.span)
        elif kind == "edge":
            sections, i = self.app.map["sections"], self.drag[1]
            value = min(max(self.snapped(self.ms(x)), sections[i - 1]["start"] + 500), sections[i]["end"] - 500)
            sections[i]["start"] = sections[i - 1]["end"] = value
            sections[i]["user"] = sections[i - 1]["user"] = True
            self.update()
        elif kind == "move":
            _, x0, moved, items, lead = self.drag
            if not moved and abs(x - x0) <= 4:
                return
            if not moved:
                self.about_to_edit.emit()
                self.drag[2] = True
                for q, _t in items:
                    self.app.mark_manual(q)
            delta = self.snapped(lead + (x - x0) / max(1, self.width() - LEFT) * self.span) - lead
            for q, old in items:
                q["t"] = int(min(max(0, old + delta), self.duration() - 50))
            self.update()

    def mouseReleaseEvent(self, _):
        drag, self.drag = self.drag, None
        if not drag:
            return
        if drag[0] == "edge":
            self.boundary_moved.emit()
        elif drag[0] == "move" and drag[2]:
            self.events_moved.emit()
        elif drag[0] == "move" and self.next:
            self.app.selected, self.next = {self.next}, None
            self.selection_changed.emit()
            self.update()

    def wheelEvent(self, ev):
        if not self.app.map:
            return
        d = ev.angleDelta()
        if ev.modifiers() & Qt.KeyboardModifier.ShiftModifier or abs(d.x()) > abs(d.y()):
            self.set_view(self.start - (d.x() or d.y()) / 960 * self.span, self.span)
        else:
            self.zoom(0.8 if d.y() > 0 else 1.25, self.ms(ev.position().x()))
        ev.accept()
