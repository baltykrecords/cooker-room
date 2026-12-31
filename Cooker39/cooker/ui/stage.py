"""Top view of the Cooker Room rig, drawn at the real fixture positions used in the game."""
import math
import random

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF, QRadialGradient
from PySide6.QtWidgets import QWidget

from .. import preset as preset_mod, rig
from ..design import GROUPS


def _layout():
    f = {g: [] for g in GROUPS}

    def add(g, x, z, **extra):
        f[g].append(dict(x=x, z=z, **extra))

    sizes = {"DANCE_FLOOR": dict(w=5, h=5)}
    for g, points in rig.POINTS.items():  # as read from the club
        for x, z in points:
            add(g, x, z, **sizes.get(g, {}))
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        add("HEATING_ELEMENTS", math.cos(a) * 16, math.sin(a) * 16, ang=a, len=12)
        add("DJ_BOOTH_LEDS", math.cos(a) * 12.5, -57 + math.sin(a) * 4.5, ang=a + math.pi / 2, len=5)
        add("FLOOR_LEDS", math.cos(a - math.pi / 8) * 19, math.sin(a - math.pi / 8) * 19, ang=a + 3 * math.pi / 8, len=9)
    for x, z in ((3, 0), (9, 6), (6, 9), (15, 12), (12, 15), (15, 0)):  # the short bars in the seams between the tiles
        for sx, sz in {(x, z), (-x, z), (x, -z), (-x, -z), (z, x), (-z, x), (z, -x), (-z, -x)} if z == 0 else {(x, z), (-x, z), (x, -z), (-x, -z)}:
            add("FLOOR_LEDS", sx, sz, ang=math.pi / 2 if abs(sx) > abs(sz) else 0, len=3.5)
    for z in (-55, -43, 43, 52):
        for x in (-30, -8, 8, 30):
            add("HEATING_ELEMENTS", x, z, ang=0, len=11)
    for k in range(-3, 4):
        add("MAIN_CEILING_LEDS", k * 9, -35, w=8, h=1), add("MAIN_CEILING_LEDS", k * 9, 35, w=8, h=1)
    for z in range(-45, 46, 10):
        add("WALL_LEDS", -63, z, w=1, h=6), add("WALL_LEDS", 63, z, w=1, h=6)
        add("TERRACE_LEDS", -44.6, z, w=1, h=9), add("TERRACE_LEDS", 44.6, z, w=1, h=9)
    for k in range(24):
        add("FAN_LIGHTING", math.cos(k * math.pi / 12) * 13, -70 + math.sin(k * math.pi / 12) * 4, w=2, h=1.4)
    for x in (-52, -30, 30, 52):
        add("DECORATIVE_LEDS", x, -62, w=4, h=1)
    for x in (-50, -44, -38):
        add("ENTRANCE_LEDS", x, 70, w=4, h=2)
    for z in (-10, 8, 26):
        add("COOLING_ZONE_LEDS", -74, z, w=2, h=8)
    for group, items in f.items():
        for item, ranks in zip(items, rig.units([(p["x"], p["z"]) for p in items])):
            item.update(ranks)
    return f


FIXTURES = _layout()


class Stage(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.setMinimumSize(280, 240)  # small enough for a laptop screen with enlarged text
        self.calm = False
        self.muted = set()
        self._playback = None

    def set_calm(self, value):
        self.calm = value
        self._playback = None
        self.update()

    def level(self, state, group, item, t):
        s = state["groups"][group]
        effect = s["effect"]
        if self.calm and effect in ("chase", "alternate", "strobe", "flash"):
            effect = "breathe"
        i, v, f = item["col"], s["speed"], 1.0
        if effect not in ("flash", "strobe"):
            t *= min(getattr(self,"bpm",120)/120, 1.3)
        if effect == "pulse":
            f = .6 + .4 * math.sin(t*v*3)
        elif effect == "sequence":
            f = 1 if i/item["cols"] <= (t*v*.25)%1.3 else .08
        elif effect == "flash":
            f = 1.2 if (t*min(v*2,3))%1 < .3 else .15
        elif effect == "breathe":
            f = 0.6 + 0.4 * math.sin(t * v * 1.2)
        elif effect == "wave":
            f = 0.6 + 0.4 * math.sin(t * v * 2.5 - i * 0.45)
        elif effect == "chase":
            f = 1.0 if (int(t * min(v * 4, 6)) - i) % 6 < 2 else 0.15
        elif effect == "alternate":
            f = 1.0 if (int(t * min(v * 2, 3)) + i) % 2 == 0 else 0.15
        elif effect == "strobe":
            f = 1.0 if (t * min(v * 2.5, 3)) % 1 < 0.2 else 0.05
        b = s["bright"] * f if s["on"] else 0.0
        color = s["color"]
        for p in state["patterns"]:
            if group not in p[4]:
                continue
            env = min(1.0, p[2] * 2.5) if group == "DANCE_FLOOR" and not self.calm else p[2]
            w = preset_mod.weight(p, item) * env * (0.7 if self.calm else 1)
            if w > 0:
                peak = p[0].get("intensity", 1)
                if peak * w > b * 0.6:
                    color = p[0].get("color") or s["color"]
                b += max(0, peak - b) * w
        if group == "DANCE_FLOOR" and not self.calm:  # the game raises the contrast of the tiles
            b = (b - 0.12) / 0.5
        if group == "FAN_LIGHTING":
            b = max(.55, b)
        if group == "STROBES" and self.calm:
            b = 0
        return color, min(1.0, max(0.0, b))

    def phase(self, cue):
        start = preset_mod.stagefx.beat(self.grid,self.bpm,cue.get("time",0))
        beats = self.beat-start
        return beats, beats*math.tau*cue.get("direction",1)/cue.get("cycle",8)

    def lasers(self, p, at, item, state, color, alpha, t, scale):
        """Seven beams from one projector, in the shape the game is playing."""
        base = math.atan2(-item["z"], -abs(item["x"]))  # worked out on one side, flipped for the other
        phase = int(abs(item["x"]) / 12) + int(abs(item["z"]) / 12)
        mode, colors = state["laser"], state["laser_colors"]
        cue = state["laser_cue"]
        x,z = abs(item["x"]),item["z"]
        bank = "side" if abs(z)<5 else "corners" if x>25 else "rear" if z>0 else "front"
        figure = cue.get("banks",{}).get(bank,cue.get("stage"))
        beats,angle = self.phase(cue)
        if bank=="corners" and figure!="cage":
            figure = None
        for k in range(-3, 4):
            a, reach = base + k * 0.14 + 0.2 * math.sin(t * 1.3 + phase), 45.0
            if mode == "cross":
                a = base + (1 if k % 2 else -1) * (0.15 + 0.3 * abs(math.sin(t + k)))
            elif mode == "sweep":
                a = base + 0.7 * math.sin(t * 1.1 + phase) + k * 0.025
            elif mode == "tunnel":
                a = base + 0.3 * math.cos(t * 1.4 + k)
            elif mode == "wave":
                a = base + k * 0.16 + 0.22 * math.sin(t * 2.2 - k * 0.8 + phase)
                reach = 45 + 12 * math.sin(t * 2.2 - k * 0.8)
            elif mode == "circle":
                turn = t * 1.6 + k * 2 * math.pi / 7 + phase
                a, reach = base + 0.35 * math.cos(turn), 40 + 14 * math.sin(turn)
            elif mode == "bloom":
                a = base + k * (0.04 + 0.16 * (0.5 - 0.5 * math.cos(t * 1.5 + phase * 0.6)))
            elif mode == "liquid":
                a = base + k * 0.12 + 0.18 * math.sin(t * 0.7 + k * 1.7 + phase) + 0.1 * math.sin(t * 1.1 - k)
                reach = 42 + 10 * math.sin(t * 0.9 + k * 2.1)
            v = k/3*cue.get("spread",1)
            if figure=="wall":
                dx,dz = (-x,16*v-z) if bank=="side" else (24*v-x,-z)
                a,reach = math.atan2(dz,dx),math.hypot(dx,dz)*(1+.09*math.sin(angle))
            elif figure=="vortex":
                turn = angle*(-1 if z>5 else 1)+k*math.tau/7
                a = base+math.cos(turn)*((.16 if bank=="side" else .34)+.09*math.cos(2*angle))*cue.get("spread",1)
                reach = 42+10*math.sin(turn)
            elif figure=="cage":
                if bank=="corners" and k%3:
                    continue
                a = base+v*(.44+.24*math.sin(angle))
                reach = 66 if bank=="corners" else 48
            elif figure=="punch":
                a = base+v*(.28+(.18 if self.calm else .54)*math.exp(-5*(beats%2)))
            if colors == "rainbow":
                c = QColor.fromHsvF(((k + 3) / 7 + (0 if self.calm else t * 0.18) + phase * 0.05) % 1, 0.9, 1.0)
            elif colors:
                c = QColor(colors[(k + 3 + phase + (0 if self.calm else int(t*1.5))) % len(colors)])
            else:
                c = QColor(color)
            c.setAlphaF(min(1.0, alpha))
            p.setPen(QPen(c, 1))
            p.drawLine(at, at + QPointF((-1 if item["x"] < 0 else 1) * math.cos(a) * reach * scale, math.sin(a) * reach * scale))

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.fillRect(self.rect(), QColor("#070505"))
        scale = min(self.width() / 148, self.height() / 150)
        ox, oy = self.width() / 2, self.height() / 2 + 3 * scale
        pt = lambda x, z: QPointF(ox + x * scale, oy + z * scale)
        p.setPen(QPen(QColor("#2a1a15"), 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRect(QRectF(pt(-64, -74), pt(64, 64)))
        p.drawLine(pt(-44, -74), pt(-44, 64)), p.drawLine(pt(44, -74), pt(44, 64))
        p.setBrush(QColor("#17100e"))
        p.drawRoundedRect(QRectF(pt(-14.5, -61.5), pt(14.5, -52)), 4 * scale, 4 * scale)
        p.setPen(QColor("#6a5248"))
        p.drawText(pt(-3, -55.5), "DJ")
        ref = self.app.reference if self.app.compare.isChecked() else None
        preview = ref[0] if ref else self.app.preview_events()
        if preview is None:
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter, "Lighting preview")
            return
        t = self.app.player.position_ms() / 1000
        self.bpm = ref[2] if ref else self.app.map["tempo"]["bpm"]
        if self._playback is None or getattr(self, "_source", None) is not preview:
            self._source = preview
            cues = [e for e in preview if e["type"] not in ("flash","strobe","screen_strobe")] if self.calm else preview
            self._playback = preset_mod.Playback(cues, ref[1] if ref else self.app.default_color())
        self.grid = ref[3] if ref else getattr(self.app,"preview_beats",[])
        self.beat = preset_mod.stagefx.beat(self.grid,self.bpm,t)
        state = self._playback.at(t)
        ambient = state["groups"]["AMBIENT"]
        if ambient["color"] and ambient["on"]:
            tint = QColor(ambient["color"])
            tint.setAlphaF(.18 * min(1.,ambient["bright"]))
            p.fillRect(QRectF(pt(-64,-74),pt(64,64)),tint)
        p.setPen(Qt.PenStyle.NoPen)
        move = state["move"]
        for group, items in FIXTURES.items():
            if group in self.muted or group == "AMBIENT":
                continue
            for item in items:
                color, b = self.level(state, group, item, t)
                c = QColor(color if b > 0.015 else "#3a2a24")
                c.setAlphaF(min(1.0, 0.1 + 0.9 * b))
                p.setBrush(c)
                at = pt(item["x"], item["z"])
                if group == "DANCE_FLOOR":
                    c.setAlphaF(min(1.0, 0.1 + 0.72 * b))
                    p.setBrush(c)
                    p.drawRect(QRectF(at.x() - 2.5 * scale, at.y() - 2.5 * scale, 5 * scale, 5 * scale))
                elif "len" in item:
                    p.save()
                    p.translate(at)
                    p.rotate(math.degrees(item["ang"]))
                    p.drawRect(QRectF(-item["len"] / 2 * scale, -0.45 * scale, item["len"] * scale, 0.9 * scale))
                    p.restore()
                elif "w" in item:
                    p.drawRect(QRectF(at.x() - item["w"] / 2 * scale, at.y() - item["h"] / 2 * scale, item["w"] * scale, item["h"] * scale))
                else:
                    p.drawEllipse(at, (1.8 if group == "BLINDERS" else 1.1) * scale, (1.8 if group == "BLINDERS" else 1.1) * scale)
                    if group in ("MOVING_HEADS", "SPOTLIGHTS") and b > 0.02:
                        tx, tz = item["x"] * 0.45, item["z"] * 0.45
                        if group == "MOVING_HEADS":
                            pair = int(abs(item["z"]) / 8 + 0.5) + int(abs(item["x"]) / 16 + 0.5)  # the same for both sides
                            side = 1 if item["x"] > 1 else -1 if item["x"] < -1 else 0
                            q, r, name = t * move.get("speed", 1) + pair * 0.5, move.get("range", 1) * 11, move["pattern"]
                            dx, dz = {"sweep": (math.sin(q * 0.8) * 1.4, 0), "circle": (math.cos(q), math.sin(q)), "eight": (math.sin(q) * 1.3, math.sin(q * 2) * 0.6),
                                      "alternate": (math.sin(t * move.get("speed", 1) + (pair % 2) * math.pi) * 1.3, 0),
                                      "random": (math.sin(q * 1.7 + pair * 3) * 1.8, math.cos(q * 1.3 + pair) * 1.8),
                                      "crowd": (math.sin(q * 0.6) * 1.9, math.sin(q * 0.23) * 1.3)}.get(name, (0, 0))
                            tx, tz = tx + dx * r * side, tz + dz * r
                            if move.get("stage"):
                                _, angle = self.phase(move)
                                if move["stage"]=="arch":
                                    tx,tz = -side*(8+5*math.sin(angle)),item["z"]*.6
                                elif move["stage"]=="focus":
                                    width = .39*(1-math.cos(angle))
                                    tx,tz = item["x"]*width,-8+item["z"]*width
                                else:
                                    tx,tz = 21*math.sin(angle),item["z"]*.66
                        c.setAlphaF(0.2 * b)
                        p.setBrush(c)
                        end = pt(tx, tz)
                        p.drawPolygon(QPolygonF([at, end + QPointF(-4 * scale, 0), end + QPointF(4 * scale, 0)]))
                        p.drawEllipse(end, 4 * scale, 4 * scale)
                    if group == "LASERS" and state["laser"] != "off" and b > 0.02:
                        self.lasers(p, at, item, state, c, 0.55 * b, t, scale)
                        p.setPen(Qt.PenStyle.NoPen)
        if "EFFECTS" not in self.muted:
            def glow(x, z, radius, color, alpha):
                g = QRadialGradient(pt(x, z), radius * scale)
                c = QColor(color)
                c.setAlphaF(max(0, min(1, alpha)))
                g.setColorAt(0, c)
                c.setAlphaF(0)
                g.setColorAt(1, c)
                p.setBrush(g)
                p.drawEllipse(pt(x, z), radius * scale, radius * scale)
            if state["ball"] > 0:
                p.setBrush(QColor("#cdd6e6"))
                p.drawEllipse(pt(0, 0), 2.6 * scale, 2.6 * scale)
                for k in range(40):
                    a, r = k * 2.4 + t * 0.5, 11 + (k * 13) % 46
                    p.drawEllipse(pt(math.cos(a) * r, math.sin(a) * r), 0.5 * scale, 0.5 * scale)
            if state["flame_mode"] in ("INWARD SWEEP","STAGE ECHO"):
                points = [(-40,-40),(-40,-18),(-40,18),(-40,34),(-30,-64),(-25.4,-64),(-11,-11),(-11,11),
                          (11,-11),(11,11),(25.4,-64),(30,-64),(40,-40),(40,-18),(40,18),(40,34)]
                seq = ([(0,.38,[4,16]),(.24,.38,[3,15]),(.48,.38,[2,14]),(.72,.38,[1,13]),(1.08,.62,[7,8,9,10])]
                       if state["flame_mode"]=="INWARD SWEEP" else
                       [(0,.38,[6,11]),(.22,.38,[5,12]),(.68,.45,[1,13]),(.92,.45,[2,14]),(1.16,.45,[3,15]),(1.4,.55,[4,16])])
                for delay,duration,ids in seq:
                    if delay <= state["flame"] < delay+duration:
                        for idx in ids:
                            glow(*points[idx-1],7,"#ffb030",1)
            elif 0 <= state["flame"] < 1.6:
                for x, z in ((-11, -11), (11, -11), (-11, 11), (11, 11), (-30, -64), (30, -64), (-40, -18), (40, -18), (-40, 18), (40, 18), (-40, 34), (40, 34)):
                    glow(x, z, 7 * (1 - state["flame"] / 1.8), "#ffb030", 1)
            fire = state["fire"]
            if fire:
                flicker = 0.8 + 0.2 * math.sin(t * 17)
                if fire in ("jets", "finale") and (fire == "jets" or self.calm or int(t * 1.5) % 2 == 0):
                    for x in (-22, -14, 14, 22):
                        glow(x, -18, 6 * flicker, "#ff9a20", 0.95)
                if fire in ("columns", "finale"):
                    for x in (-34, 34):
                        for z in (-8, 20):
                            glow(x, z, 8 * flicker, "#ff7a10", 0.95)
                if fire in ("rings", "finale"):
                    for x in (-24, 24):
                        for k in range(10):
                            glow(x + 6 * math.cos(k * math.pi / 5), 26 + 9 * math.sin(k * math.pi / 5), 3 * flicker, "#ff8c18", 0.9)
            if 0 <= state["co2"] < 1.5:
                for x, z in ((-18, -12), (18, -12), (-26, 30), (26, 30)):
                    glow(x, z, 3 + 8 * state["co2"], "#e8f4ff", 1 - state["co2"] / 1.5)
            rng = random.Random(int(t * 12))
            if state["sparks"] > 0:
                p.setBrush(QColor("#fff2c0"))
                for x, z in ((-15, 0), (15, 0), (-12, -64), (12, -64), (-33, 14), (33, 14)):
                    for _k in range(12):
                        p.drawEllipse(pt(x + rng.uniform(-3, 3), z + rng.uniform(-3, 3)), 0.3 * scale, 0.3 * scale)
            if 0 <= state["confetti"] < 5:
                fixed = random.Random(3)
                for _k in range(120):
                    c = QColor(fixed.choice(["#ff3b30", "#ff9500", "#ffd60a", "#34c759", "#00c7be", "#0a84ff", "#af52de", "#ff2d92", "#ffffff"]))
                    c.setAlphaF(1 - state["confetti"] / 5)
                    p.setBrush(c)
                    at = pt(fixed.uniform(-60, 60), fixed.uniform(-70, 50) + state["confetti"] * 5)
                    p.drawRect(QRectF(at.x(), at.y(), scale, 1.6 * scale))
            if state["fog"] > 0:
                for k in range(14):
                    glow(-33 + (k * 19 + t * 3) % 66, -30 + (k * 29) % 62, 15, "#cfc6c4", 0.13 * state["fog"])
            if state["smoke"] > 0:
                for k in range(6):
                    glow(-55 + (k * 23 + t * 2) % 110, -50 + k * 20, 26, "#96786e", 0.06 * state["smoke"])
        screen = state["screen"]
        if screen and "EFFECTS" not in self.muted and not self.calm:  # the whole picture flashes, as the game screen does
            flash = QColor(screen["color"])
            if flash.red() > 1.6*max(flash.blue(),flash.green()):
                flash = QColor("#fff4e8")
            if not screen["on"]:
                flash = QColor("#000000")
            flash.setAlphaF(0.8 if screen["on"] else 0.7)
            p.fillRect(self.rect(), flash)
