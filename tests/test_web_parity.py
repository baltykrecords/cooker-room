"""The web editor must make the same show as the desktop window from the same clicks.

Both are driven through one long sequence of operations. On the desktop side the real widgets are used (offscreen), on the
web side the real HTTP API. After every step the events, sections, settings and texts must be identical.

Needs the desktop (PySide6) and web (FastAPI) requirements:  python -m unittest tests.test_web_parity"""
import copy
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from tests import synth  # noqa: E402

try:
    from fastapi.testclient import TestClient
    from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QFormLayout, QMessageBox,
                                   QPushButton, QSlider)
except ImportError as error:  # pragma: no cover
    raise unittest.SkipTest(f"needs PySide6 and FastAPI: {error}")

from cooker import design, palettes  # noqa: E402

PASSWORD = "parity-test-password"


class Desktop:
    """The desktop window, clicked through its own widgets."""

    def __init__(self, window):
        self.w = window

    def field(self, page, label):
        """The widget next to `label` on a tab."""
        for form in page.findChildren(QFormLayout):
            for row in range(form.rowCount()):
                item = form.itemAt(row, QFormLayout.ItemRole.LabelRole)
                if item and item.widget() and item.widget().text() == label:
                    return form.itemAt(row, QFormLayout.ItemRole.FieldRole)
        raise AssertionError(f"no field {label!r}")

    def inspector(self, label):
        return self.field(self.w.inspector_area.widget(), label).widget()

    def spin(self, label, value):
        box = self.inspector(label)
        box.setValue(value)
        box.editingFinished.emit()

    def choose(self, label, text):
        box = self.inspector(label)
        box.setCurrentText(text)
        box.textActivated.emit(text)

    def time(self, widget, ms):
        widget.setText(__import__("cooker.editing", fromlist=["fmt"]).fmt(ms))
        widget.editingFinished.emit()

    def colour(self, button, color):
        button.set_color(color)
        button.on_change(color)

    def button(self, page, text):
        return next(b for b in page.findChildren(QPushButton) if b.text() == text)

    def check(self, page, text):
        return next(b for b in page.findChildren(QCheckBox) if b.text() == text)

    def slider(self, area, label, value, step):
        box = self.field(area.widget(), label).widget()
        slider = box.findChild(QSlider)
        slider.setValue(int(round(value / step)))
        slider.sliderReleased.emit()


class Parity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory()
        cls.audio, _, _ = synth.write(cls.folder.name, "two drops 132")
        cls.env = mock.patch.dict(os.environ, {"COOKER_CACHE": str(Path(cls.folder.name) / "desktop-cache")})
        cls.env.start()
        # both sides keep their own palette file in real life; in one process they share this pretend one
        cls.store = {}
        cls.patches = [mock.patch.object(palettes, "load", lambda: copy.deepcopy(cls.store)),
                       mock.patch.object(palettes, "save", lambda p: cls.store.clear() or cls.store.update(copy.deepcopy(p)) or True),
                       mock.patch.object(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes),
                       mock.patch.object(QMessageBox, "warning", lambda *a, **k: QMessageBox.StandardButton.Yes)]
        for p in cls.patches:
            p.start()
        cls.qt = QApplication.instance() or QApplication([])

        from cooker.ui import main
        from cooker.web.app import Config, create_app
        cls.main = main

        def run_now(window, job, done):  # the desktop's worker thread, run in place
            result = job(lambda stage, f: None, lambda: False)
            done(*result)

        cls.run_patch = mock.patch.object(main.Window, "run", run_now)
        cls.run_patch.start()

        config = Config({"COOKER_PASSWORD": PASSWORD, "COOKER_DATA": str(Path(cls.folder.name) / "web")})
        cls.client = TestClient(create_app(config))
        cls.client.__enter__()
        cls.client.headers["X-Cooker"] = "1"
        assert cls.client.post("/login", json={"password": PASSWORD}).status_code == 200

    @classmethod
    def tearDownClass(cls):
        cls.client.__exit__(None, None, None)
        cls.run_patch.stop()
        for p in cls.patches:
            p.stop()
        cls.env.stop()
        cls.folder.cleanup()

    # ---------- helpers ----------
    def open_both(self):
        self.store.clear()
        w = self.main.Window()
        w.analysis_settings["device"] = "cpu"
        w.analyse(self.audio)
        self.d, self.w = Desktop(w), w
        sid = self.client.post("/api/sessions").json()["id"]
        self.url = f"/api/sessions/{sid}"
        self.op("set_analysis_setting", key="device", value="cpu")
        self.upload()
        self.session = self.client.app.state.store.get(sid)
        self.e = self.session.editor

    def upload(self, restore=False):
        data = Path(self.audio).read_bytes()
        r = self.client.put(f"{self.url}/audio?name={Path(self.audio).name}&restore={int(restore)}", content=data)
        self.assertEqual(r.status_code, 200, r.text)
        if not restore:
            self.wait()

    def wait(self):
        for _ in range(3000):
            job = self.client.get(f"{self.url}/job").json()["job"]
            if not job or job["status"] not in ("queued", "working"):
                self.assertNotEqual((job or {}).get("status"), "failed", job)
                return
            time.sleep(0.05)
        self.fail("the job did not finish")

    def op(self, _op, **args):
        name = _op
        r = self.client.post(f"{self.url}/op", json={"op": name, "args": args})
        self.assertEqual(r.status_code, 200, f"{name} {args}: {r.text}")
        out = r.json()
        if out.get("job") and out["job"]["status"] in ("queued", "working"):
            self.wait()
        return out

    def same(self, step):
        w, e = self.w, self.e
        clean = lambda events: json.loads(json.dumps(events, default=float))
        if os.environ.get("PARITY_TRACE"):
            print(step, "desktop", w.next_id, len(w.events), "web", e.next_id, len(e.events), flush=True)
        with self.subTest(step):
            self.assertEqual(clean(w.events), clean(e.events), "events")
            self.assertEqual(clean(w.map["sections"]), clean(e.map["sections"]), "sections")
            self.assertEqual(clean(w.settings), clean(e.settings), "settings")
            self.assertEqual(w.removed, e.removed, "removed")
            self.assertEqual(w.corrections, e.corrections, "corrections")
            self.assertEqual(clean(w.map["instruments"]["layers"]), clean(e.map["instruments"]["layers"]), "instrument layers")
            self.assertEqual(clean(w.suggestions.rows), clean(e.rows), "suggestions")
            self.assertEqual(w.map_text.toPlainText(), e.map_text, "analysis text")
            self.assertEqual(w.chorus_info.text(), e.chorus_info, "chorus text")
            self.assertEqual([w.uncertain.item(i).text() for i in range(w.uncertain.count())], [text for _, text in e.uncertain], "uncertain")
            self.assertEqual(clean(w.preview_events()), clean(e.preview_events()), "preview")

    def select(self, *ids):
        self.w.selected = set(ids)
        self.w.timeline.picked = None
        self.w.show_inspector()

    def first(self, *kinds, **where):
        return next(e for e in self.w.events if (not kinds or e["type"] in kinds) and all(e.get(k) == v for k, v in where.items()))

    # ---------- the test ----------
    def test_same_show_from_the_same_clicks(self):
        self.open_both()
        w, d = self.w, self.d
        self.same("after analysis")

        # top toolbar
        for key, box, value in (("density", w.density_box, "intense"), ("mode", w.mode_box, "automatic")):
            box.setCurrentIndex(box.findData(value))
            self.op("set_setting", key=key, value=value)
            self.same(f"{key}={value}")
        w.energy_box.setCurrentIndex(w.energy_box.findData("peak"))
        w.choose_energy("peak")
        self.op("set_setting", key="energy", value="peak")
        self.same("peak energy")
        # with strobes off, choosing Peak asks to add them (the browser asks the same way)
        label = self.main.FX_NAMES["strobes"]
        box = d.check(w.effects_area.widget(), label)
        box.setChecked(False)
        self.op("set_effect", key="strobes", value=False)
        self.same("strobes off")
        for energy in ("club", "peak"):
            w.choose_energy(energy)  # answers "also add strobes" with yes
            out = self.op("set_setting", key="energy", value=energy)
        self.assertFalse(out["settings"]["fx"]["strobes"])
        self.op("add_peak_effects")
        self.same("peak energy with strobes")
        w.palette_box.setCurrentIndex(3)
        self.op("set_setting", key="palette", value=w.palette_box.currentData())
        self.same("palette")

        # design tab
        page = w.design_area.widget()
        looks = d.field(page, "Chorus look").widget()
        looks.setCurrentIndex(2)
        looks.activated.emit(2)
        self.op("set_setting", key="chorus_look", value=looks.currentData())
        self.same("chorus look")
        lasers = d.field(page, "Laser colours").widget()
        lasers.setCurrentIndex(1)
        lasers.activated.emit(1)
        self.op("set_setting", key="laser_colours", value=lasers.currentData())
        self.same("laser colours")
        for label, key, value, step in (("Overall intensity", "intensity", 0.8, 0.05), ("Movement intensity", "movement", 1.4, 0.1),
                                        ("Transition smoothness", "fade", 2.0, 0.25), ("Fixture variation", "variation", 0.9, 0.1),
                                        ("Confidence needed for major effects", "high_confidence", 0.45, 0.05),
                                        ("Ignore predictions below", "low_confidence", 0.3, 0.05)):
            d.slider(w.design_area, label, value, step)
            self.op("set_setting", key=key, value=round(int(round(value / step)) * step, 3))
            self.same(label)
        w.design_area.widget().findChildren(QComboBox)
        d.field(w.design_area.widget(), "Major effects at once").widget().setCurrentText("3" if w.settings["max_major"] != 3 else "1")
        self.op("set_setting", key="max_major", value=w.settings["max_major"])
        self.same("major effects")
        for text, key in (("Blackout before a drop", "blackout"), ("Flash accents", "flashes"), ("Follow the notes, voice and stops", "follow"),
                          ("Blink faster when the music speeds up (builds, risers, fills)", "rush"),
                          ("Check the show and repair weak spots after generating", "quality_pass")):
            box = d.check(w.design_area.widget(), text)
            box.setChecked(not box.isChecked())
            self.op("set_setting", key=key, value=box.isChecked())
            self.same(text)
        for _ in range(2):  # off and on again
            box = d.check(w.design_area.widget(), "Studio FX · lasers, heads and accents")
            box.setChecked(not box.isChecked())
            self.op("set_setting", key="studio_fx", value=box.isChecked())
            self.same("Studio FX")
        box = d.check(w.design_area.widget(), "Colourful quiet parts (blues and violets)")
        box.setChecked(not box.isChecked())
        self.op("set_setting", key="calm_colours", value="contrast" if box.isChecked() else "palette")
        self.same("quiet colours")
        combo = d.field(w.design_area.widget(), "Bass").widget()
        combo.setCurrentIndex(combo.findData("LASERS"))
        self.op("set_mapping", part="bass", group="LASERS")
        self.same("mapping")

        # effects tab
        for text, key in (("Confetti", "confetti"), ("Lasers", "lasers")):
            label = self.main.FX_NAMES[key]
            box = d.check(w.effects_area.widget(), label)
            box.setChecked(not box.isChecked())
            self.op("set_effect", key=key, value=box.isChecked())
            self.same(f"effect {text}")
        box = d.check(w.effects_area.widget(), "Let the show deploy the mirror ball by itself")
        box.setChecked(not box.isChecked())
        self.op("set_setting", key="auto_mirror", value=box.isChecked())
        self.same("mirror ball")
        for index, value in ((1, "song"), (2, "#FF4D00"), (0, "multi")):
            w.paper_box.setCurrentIndex(index)
            w.paper_box.activated.emit(index)
            self.op("set_setting", key="confetti_colour", value=value)
            self.assertEqual({e.get("color") for e in w.events if e["type"] == "confetti" and not e.get("manual")} <= ({None} if value == "multi" else {value} if value[0] == "#" else {design.palette(w.settings)[0]}), True)
            self.same(f"confetti {value}")
        for key, box in w.tint_boxes.items():
            for index, value in ((1, "song"), (2, "#22D3EE"), (0, "usual")):
                box = w.tint_boxes[key]
                box.setCurrentIndex(index)
                box.activated.emit(index)
                self.op("set_setting", key=key, value=value)
                self.same(f"{key} {value}")
        for kind in ("fire", "confetti"):
            moment = next((r["id"] for r in w.suggestions.rows if r["kind"] == kind), None)
            if moment:
                for color in ("#3DF58A", None):
                    w.set_moment_colour(moment, color)
                    self.op("set_moment_colour", id=moment, color=color)
                    self.same(f"{kind} moment {color}")
        for mode in ("rainbow", "single", "palette", ""):
            w.set_section_lasers(1, mode)
            self.op("set_section_lasers", i=1, mode=mode)
            self.same(f"section lasers {mode}")
        d.slider(w.effects_area, "Intensity", 0.5, 0.05)
        self.op("set_strobe", key="intensity", value=0.5)
        self.same("strobe intensity")
        where = d.field(w.effects_area.widget(), "Lights").widget()
        where.setCurrentIndex(1)
        self.op("set_strobe", key="group", value=where.currentData())
        self.same("strobe lights")

        # colours
        w.set_group_color("DANCE_FLOOR", "#00FF00")
        self.op("set_group_color", group="DANCE_FLOOR", color="#00FF00")
        self.same("group colour")
        w.set_group_color("DANCE_FLOOR", None)
        self.op("set_group_color", group="DANCE_FLOOR", color=None)
        self.same("group colour cleared")
        name = list(design.PALETTES)[2]
        w.set_part_palette("chorus", name)
        self.op("set_part_palette", part="chorus", name=name)
        self.same("part palette")
        box = d.check(w.palette_area.widget(), "Change colours from part to part")
        box.setChecked(False)
        self.op("set_setting", key="journey", value=False)
        self.same("colour journey off")
        w.edit_palette(2, "#123456")
        self.op("edit_palette", index=2, color="#123456")
        self.same("one palette colour")
        colors = ["#FF0000", "#00FF00", "#0000FF", "#FFFF00", "#00FFFF", "#FF00FF"]
        with mock.patch.object(self.main, "PaletteEditor") as editor:
            editor.return_value.exec.return_value = True
            editor.return_value.name.text.return_value, editor.return_value.colors = "Mine", colors
            w.new_palette()
        self.op("new_palette", name="Mine", colors=colors)
        self.same("new palette")
        with mock.patch.object(self.main, "PaletteEditor") as editor:
            editor.return_value.exec.return_value = True
            editor.return_value.name.text.return_value, editor.return_value.colors = "Renamed", colors[::-1]
            w.edit_current_palette()
        self.op("edit_current_palette", name="Renamed", colors=colors[::-1])
        self.same("renamed palette")
        w.delete_palette()
        self.op("delete_palette")
        self.same("deleted palette")

        # timeline tools
        t = w.map["sections"][1]["start"] + 1000
        w.player.seek(t)
        w.add_event("pattern")
        made = self.op("add_event", kind="pattern", t=w.events[[e["id"] for e in w.events].index(next(iter(w.selected)))]["t"])
        self.assertEqual(sorted(w.selected), sorted(made["selected"]))
        self.same("add event")
        pattern = next(iter(w.selected))
        ids = [pattern]

        def inspect(field, value=None):
            self.op("inspect", ids=ids, field=field, value=value)
            self.same(f"inspector {field} {value}")

        for label, field, value in (("Pattern and direction", "pattern", "chase"), ):
            self.select(pattern)
            d.choose(label, value)
            inspect(field, value)
        for label, field, value in (("Delay between steps (s)", "step", 0.4), ("Repetitions", "repetitions", 12), ("Each light stays on (s)", "hold", 0.3),
                                    ("Duration (s)", "duration", 9.5), ("Intensity (%)", "intensity", 55)):
            self.select(pattern)
            d.spin(label, value)
            inspect(field, value)
        for label, field, ms in (("Start", "start", t + 500), ("End", "end", t + 7000)):
            self.select(pattern)
            d.time(d.inspector(label), ms)
            inspect(field, ms)
        self.select(pattern)
        d.colour(d.inspector("Colour"), "#ABCDEF")
        inspect("color", "#ABCDEF")
        self.select(pattern)
        box = d.check(w.inspector_area.widget(), design.LABELS["PIXEL_TUBES"])
        on = not box.isChecked()
        box.setChecked(on)  # the inspector is redrawn at once, so the box is gone afterwards
        inspect("group", ["PIXEL_TUBES", on])
        for on, group in ((True, "PIXEL_TUBES"), ):
            self.select(pattern)
            if w.events[[e["id"] for e in w.events].index(pattern)]["groups"] != [group]:
                d.choose("Type", "movement")
                inspect("type", "movement")
                for label, field, value in (("Path", "path", design.MOVES[2]), ):
                    self.select(pattern)
                    d.choose(label, value)
                    inspect(field, value)
                for label, field, value in (("Speed", "speed", 1.5), ("Size", "range", 1.25)):
                    self.select(pattern)
                    d.spin(label, value)
                    inspect(field, value)
        for kind, label, field, value in (("effect", "Effect", "effect", design.EFFECTS[1]), ("flame_burst", "Setting", "setting", design.FLAMES[1]),
                                          ("lasers", "Setting", "setting", design.LASER_MODES[2]), ("lasers", "Beam colours", "beam_colours", "Rainbow"),
                                          ("fan_speed", "Setting", "setting", design.FANS[1]), ("fire", "Setting", "setting", design.FIRES[1])):
            self.select(pattern)
            if w.events[[e["id"] for e in w.events].index(pattern)]["type"] != kind:
                d.choose("Type", kind)
                inspect("type", kind)
            self.select(pattern)
            d.choose(label, value)
            inspect(field, "rainbow" if value == "Rainbow" else value)
        # the Studio FX figures, and that they disappear with the event they belong to
        for kind, figure in (("lasers", "vortex"), ("movement", "arch"), ("pattern", "ring"), ("lasers", "helix")):
            self.select(pattern)
            d.choose("Type", kind)
            inspect("type", kind)
            if kind == "pattern":
                e = next(e for e in w.events if e["id"] == pattern)
                if e["groups"] != ["DANCE_FLOOR"]:
                    continue
            self.select(pattern)
            d.choose("Studio figure", figure)
            inspect("stage", figure)
            self.select(pattern)
            d.choose("Direction", "-1")
            inspect("direction", -1)
            if kind != "pattern":
                self.select(pattern)
                d.spin("Cycle (beats)", 12)
                inspect("cycle", 12)
            if kind == "lasers":
                self.select(pattern)
                d.spin("Spread", 1.2)
                inspect("spread", 1.2)
                self.select(pattern)
                d.spin("Blend (beats)", 2)
                inspect("blendBeats", 2)
                if figure == "helix":
                    self.select(pattern)
                    d.spin("Lift", 1.3)
                    inspect("lift", 1.3)
                for bank, value in (("Side", "base"), ("Corners", "cage"), ("Side", "auto")):
                    self.select(pattern)
                    d.choose(bank, value)
                    inspect("bank", [bank.lower(), value])
        self.select(pattern)
        d.choose("Setting", "off")
        inspect("setting", "off")
        self.assertNotIn("stage", next(e for e in w.events if e["id"] == pattern))
        for kind, label, value in (("smoke", "Smoke (0-4)", 3), ("fog", "Floor fog (0-1)", 0.6), ("mirrorball", "Mirror ball (0 retracts)", 0.4), ("strobe", "Flashes per second", 2.5)):
            self.select(pattern)
            d.choose("Type", kind)
            inspect("type", kind)
            self.select(pattern)
            d.spin(label, value)
            inspect("rate" if kind == "strobe" else "amount", value)
        self.select(pattern)
        d.choose("Type", "fade")
        inspect("type", "fade")
        self.select(pattern)
        d.spin("Transition (s, 0 is instant)", 2.0)
        inspect("transition", 2.0)

        # one-colour paper, and back to many colours
        self.select(pattern)
        d.choose("Type", "confetti")
        inspect("type", "confetti")
        self.select(pattern)
        d.colour(d.inspector("Paper colour"), "#22D3EE")
        inspect("color", "#22D3EE")
        self.select(pattern)
        d.button(w.inspector_area.widget(), "Many colours").click()
        inspect("color", None)

        for kind, label in (("fire", "Fire colour"), ("screen_strobe", "Strobe colour"), ("mirrorball", "Mirror ball colour")):
            self.select(pattern)
            d.choose("Type", kind)
            inspect("type", kind)
            self.select(pattern)
            d.colour(d.inspector(label), "#FF2010")
            inspect("color", "#FF2010")
            self.select(pattern)
            d.button(w.inspector_area.widget(), "Usual colour").click()
            inspect("color", None)

        # single lights of a pattern, and "fixed delay" on a pattern that follows musical hits
        self.select(pattern)
        d.choose("Type", "pattern")
        inspect("type", "pattern")
        self.select(pattern)
        lights = d.inspector("Single lights")
        lights.setText("1-3,6")
        lights.editingFinished.emit()
        inspect("fixtures", "1-3,6")
        timed = next((e for e in w.events if e["type"] == "pattern" and "times" in e), None)
        if timed:
            ids = [timed["id"]]
            self.select(timed["id"])
            d.button(w.inspector_area.widget(), "Use a fixed delay instead of the music").click()
            inspect("fixed_delay")

        # several at once
        ids = [e["id"] for e in w.events[10:14]]
        self.select(*ids)
        d.spin("Move by (seconds)", 0.25)
        inspect("move_by", 0.25)
        self.select(*ids)
        d.spin("Intensity (%)", 40)
        inspect("intensity", 40)
        self.select(*ids)
        d.colour(d.inspector("Colour"), "#FEDCBA")
        inspect("color", "#FEDCBA")
        self.select(*ids)
        d.choose("Send to group", "BLINDERS")
        inspect("send_to_group", "BLINDERS")

        # copy, paste, duplicate, disable, delete, undo, keep, rebuild
        ids = [e["id"] for e in w.events[20:25]]
        self.select(*ids)
        w.copy_events()
        clipboard = copy.deepcopy(w.clipboard)
        w.player.seek(w.map["sections"][2]["start"])
        at = w.timeline.snapped(w.player.position_ms())
        w.paste_events()
        self.assertEqual(sorted(w.selected), sorted(self.op("paste_events", clipboard=clipboard, at=at)["selected"]))
        self.same("paste")
        ids = sorted(w.selected)
        w.duplicate_events()
        self.assertEqual(sorted(w.selected), sorted(self.op("duplicate_events", ids=ids)["selected"]))
        self.same("duplicate")
        ids = sorted(w.selected)
        w.disable_events()
        self.op("disable_events", ids=ids)
        self.same("disable")
        w.delete_events()
        self.op("delete_events", ids=ids)
        self.same("delete")
        w.undo()
        self.op("undo")
        self.same("undo delete")
        w.undo()
        self.op("undo")
        self.same("undo disable")
        suggested = [e["id"] for e in w.events if e.get("suggested")][:2]
        if suggested:
            self.select(*suggested)
            w.keep_suggestions()
            self.op("keep_suggestions", ids=suggested)
            self.same("keep suggestion")
        w.keep_suggestions(True)
        self.op("keep_suggestions", everything=True)
        self.same("keep all")
        w.rebuild_all()
        self.op("rebuild_all")
        self.same("rebuild")

        # dragging on the timeline
        e = w.events[30]
        w.snapshot()
        w.mark_manual(e)
        e["t"] += 700
        times = {e["id"]: e["t"]}
        w.changed()
        self.op("move_events", times=times)
        self.same("drag events")
        boundary = w.map["sections"][2]["start"] + 1500
        w.snapshot()
        s = w.map["sections"]
        s[2]["start"] = s[1]["end"] = boundary
        s[2]["user"] = s[1]["user"] = True
        w.sections_changed()
        self.op("drag_boundary", i=2, ms=boundary)
        self.same("drag boundary")

        # special effects tab
        w.suggestions.set_all(False)
        self.op("set_moments", chosen={m["id"]: False for m in w.suggestions.rows})
        self.same("no suggestions")
        if w.suggestions.rows:
            item = w.suggestions.table.item(0, 0)
            from PySide6.QtCore import Qt
            item.setCheckState(Qt.CheckState.Checked)
            self.op("set_moments", chosen={w.suggestions.rows[0]["id"]: True})
            self.same("one suggestion")
        w.remove_strobes()
        self.op("remove_strobes")
        self.same("remove strobes")

        # sections tab
        table = w.sections_table
        name = table.cellWidget(1, 0)
        name.setText("Hook")
        name.editingFinished.emit()
        self.op("rename_section", i=1, name="Hook")
        self.same("rename section")
        w.sections_table.cellWidget(1, 1).textActivated.emit("chorus")
        self.op("set_section_type", i=1, kind="chorus")
        self.same("section type")
        ms = w.map["sections"][1]["end"] - 2000
        d.time(w.sections_table.cellWidget(1, 3), ms)
        self.op("set_boundary", i=2, ms=ms)
        self.same("section end")
        own = w.sections_table.cellWidget(1, 5)
        own.setCurrentIndex(3)
        own.activated.emit(3)
        self.op("set_section_palette", i=1, name=own.currentData())
        self.same("section palette")
        w.set_section_color(1, 0, "#336699")
        self.op("set_section_color", i=1, k=0, color="#336699")
        self.same("section colour")
        s = w.map["sections"][3]
        w.player.seek((s["start"] + s["end"]) // 2)
        t = w.timeline.snapped(w.player.position_ms())
        w.split_section()
        self.op("split_section", t=t)
        self.same("split")
        for op, method in (("merge_section", w.merge_section), ("duplicate_section", w.duplicate_section),
                           ("regenerate_sections", w.regenerate_sections), ("delete_section", w.delete_section)):
            w.sections_table.selectRow(2)
            method()
            self.op(op, rows=[2], t=0)
            self.same(op)

        # layers
        w.player.seek(5000)
        t = w.timeline.snapped(w.player.position_ms())
        w.add_segment("guitar")
        picked = self.op("add_segment", name="guitar", t=t)["picked"]
        self.assertEqual(list(w.timeline.picked), picked)
        self.same("add segment")
        k = picked[1]
        for label, field, ms in (("Start", "start", t + 1000), ("End", "end", t + 6000), ("Fade-in (ms)", "fade_ms", 2000)):
            w.show_inspector()
            d.time(d.inspector(label), ms)
            self.op("change_segment", name="guitar", k=k, field=field, value=ms)
            self.same(f"segment {field}")
        w.show_inspector()
        d.spin("Activity (%)", 30)
        self.op("change_segment", name="guitar", k=k, field="activity", value=30)
        self.same("segment activity")
        w.show_inspector()
        d.button(w.inspector_area.widget(), "Delete segment (false detection)").click()
        self.op("change_segment", name="guitar", k=k, field="delete")
        self.same("delete segment")
        w.set_setting("layers_off", ["kick"])
        self.op("set_setting", key="layers_off", value=["kick"])
        self.same("layer off")

        # show quality
        for name in ("evaluate_show", "repair_show", "new_variation"):
            getattr(w, name)()
            out = self.op(name)
            self.same(name)
            self.assertEqual([w.quality_list.item(i).text() for i in range(w.quality_list.count())], [text for text, _ in out["evaluation"]["lines"]], name)

        # music tab: corrections and re-analysis from the cached stems
        d.button(w.music_area.widget(), "Half time").click()
        self.op("correct", values={"tempo_scale": 0.5, "bpm": None})
        self.same("half time")
        d.button(w.music_area.widget(), "Undo corrections").click()
        self.op("clear_corrections")
        self.same("undo corrections")
        w.bpm_box.setValue(128)
        w.apply_bpm()
        self.op("apply_bpm", bpm=128)
        self.same("set bpm")
        d.button(w.music_area.widget(), "Beats +10 ms").click()
        self.op("nudge", delta=10)
        self.same("nudge")
        w.player.seek(700)
        d.button(w.music_area.widget(), "First beat here").click()
        self.op("correct", values={"first_beat": w.player.position_ms()})
        self.same("first beat")
        d.slider(w.music_area, "Drum detection", 1.3, 0.1)
        self.op("reinterpret", key="drum_sensitivity", value=1.3)
        self.same("drum detection")

        # export, save, reopen, import
        with mock.patch.object(self.main, "QDialog") as dialog, mock.patch.object(self.main, "QFileDialog") as files:
            dialog.return_value.exec.return_value = False
            del files
            out = self.op("export_report")
        from cooker import preset
        data = preset.export(w.map, w.events, w.settings)
        self.assertEqual(out["export"]["preset"], preset.dumps(data), "the exported preset")

        project = str(Path(self.folder.name) / "p.cooker.json")
        w.audio_path = self.audio
        with mock.patch.object(self.main.QFileDialog, "getSaveFileName", lambda *a, **k: (project, "")):
            w.save_project()
        saved = json.loads(Path(project).read_text(encoding="utf-8"))
        web_saved = self.client.get(f"{self.url}/download/project").json()
        saved["audio"] = web_saved["audio"] = Path(self.audio).name
        self.assertEqual(saved, web_saved, "the project file")

        w.analyse(self.audio, saved)
        self.client.post(f"{self.url}/project", json={"project": web_saved})
        self.upload()
        self.same("project reopened")

        text = preset.dumps(preset.export(w.map, w.events[:200], w.settings))
        file = Path(self.folder.name) / "in.preset.txt"
        file.write_text(text, encoding="utf-8")
        with mock.patch.object(self.main.QFileDialog, "getOpenFileName", lambda *a, **k: (str(file), "")):
            w.import_preset()
        self.op("load_preset", text=text)
        self.same("preset imported")


if __name__ == "__main__":
    unittest.main()
