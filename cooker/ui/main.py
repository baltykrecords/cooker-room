"""Main window of the Cooker Room Song Analyzer."""
import copy
import json
import sys
import time
from pathlib import Path

import numpy as np
from PySide6.QtCore import QSettings, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog,
                               QFormLayout, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QListWidget, QMainWindow,
                               QMessageBox, QPushButton, QScrollArea, QScrollBar, QSlider, QSplitter, QTableWidget,
                               QTableWidgetItem, QTabWidget, QTextEdit, QToolBar, QVBoxLayout, QWidget)

from .. import __version__, chorus, design, instruments, ml, models, palettes, pipeline, preset, quality, structure, timing
from ..editing import FLASH_WARNING, FX_NAMES, FX_TYPES, QUALITY_LABELS, TEMPLATES, compose, parse_list, signature
from .common import STYLE, load_fonts, ColorButton, chip, TimeEdit, fmt, parse_time
from .player import Player
from .. import studio
from .insight import Activation
from .logo import app_icon
from .overlay import Overlay, duration_words
from .palette_editor import PaletteEditor, fill as fill_palettes, pixmap
from .stage import Stage
from .suggestions import Suggestions
from .tutorial import Tutorial, seen as tutorial_seen
from .timeline import LANE_NAMES, LANE_ORDER, SNAPS, Timeline

class Worker(QThread):
    progress = Signal(str, float)
    done = Signal(object, object)
    failed = Signal(str)

    def __init__(self, job):
        super().__init__()
        self.job, self.cancelled = job, False

    def run(self):
        try:
            result = self.job(lambda stage, f: self.progress.emit(stage, f), lambda: self.cancelled)
            self.done.emit(*result)
        except ml.Cancelled:
            self.failed.emit("Analysis cancelled.")
        except MemoryError:
            self.failed.emit("Not enough memory. Turn on low memory mode or stem separation off, under Performance.")
        except Exception as error:  # shown to the user with the reason
            self.failed.emit(f"{type(error).__name__}: {error}")


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"Cooker Room Song Analyzer {__version__}")
        self.resize(1500, 940)
        self.map, self.signals, self.wave = None, None, None
        self.events, self.removed, self.selected, self.clipboard, self.history = [], set(), set(), [], []
        self.settings = copy.deepcopy(design.DEFAULTS)
        self.settings["custom_palettes"] = palettes.load()
        self.analysis_settings = dict(pipeline.DEFAULTS)
        self.corrections = {}
        self.next_id, self.loop, self.worker, self.audio_path, self._preview = 1, None, None, None, None
        self.player = Player()
        self.studio_clock = studio.Clock()
        self.dirty = False
        self._job_started = 0.0
        self._build()
        self.setAcceptDrops(True)
        self.overlay = Overlay(self, self.centralWidget())
        self.overlay.cancel.connect(self.cancel)
        self.overlay.open_requested.connect(self.open_track)
        self.overlay.welcome()
        self._update_enabled()
        self.tutorial = None
        self.timer = QTimer(self, interval=33, timeout=self._tick)
        self.timer.start()

    # ---------- layout ----------
    def _build(self):
        bar = QToolBar()
        bar.setMovable(False)
        self.addToolBar(bar)

        self.needs_track = []

        def button(text, slot, primary=False, tip="", needs=False):
            b = QPushButton(text)
            b.clicked.connect(slot)
            b.setToolTip(tip)
            if needs:
                self.needs_track.append(b)
            if primary:
                b.setObjectName("primary")
            bar.addWidget(b)
            return b

        self.open_button = button("Open track", self.open_track, True, "Analyze an audio file (Ctrl+O). You can also drop it on the window.")
        self.open_buttons = [self.open_button]
        self.cancel_button = button("Cancel", self.cancel, tip="Stop the analysis (Esc). Nothing is changed.")
        self.cancel_action = bar.actions()[-1]
        self.open_buttons.append(button("Open project", self.open_project, tip="Reopen saved work"))
        button("Save project", self.save_project, tip="Save the analysis and your edits (Ctrl+S)", needs=True)
        button("Import preset", self.import_preset, tip="Load a preset made earlier, to edit it", needs=True)
        self.export_button = button("Export preset", self.export_preset, True, "Check the show and copy it for the game (Ctrl+E)", needs=True)
        button("Help", self.show_help, tip="Keyboard shortcuts and how to use the app (F1)")
        button("Tutorial", self.show_tutorial, tip="A short tour of the window and of how to get a show into the game")
        bar.addSeparator()

        def combo(label, items, key):
            bar.addWidget(QLabel(f" {label} "))
            c = QComboBox()
            for value, name in items:
                c.addItem(name, value)
            c.setCurrentIndex(max(0, c.findData(self.settings[key])))
            c.currentIndexChanged.connect(lambda: self.set_setting(key, c.currentData()))
            bar.addWidget(c)
            return c

        self.mode_box = combo("Mode", [("automatic", "Automatic"), ("professional", "Professional"), ("manual", "Manual assisted")], "mode")
        self.palette_box = combo("Palette", [(n, n) for n in design.PALETTES], "palette")
        self.sync_palette_box()
        self.palette_box.setToolTip("The song's main palette. Auto picks one for each song. Each part of the song can have its own: see the Colours and Sections tabs.")
        button("+", self.new_palette, tip="New palette: your own colours")
        self.density_box = combo("Density", [(k, k.capitalize()) for k in design.DENSITY], "density")
        self.density_box.setToolTip("How much is layered and how often the composition changes")
        bar.addWidget(QLabel(" Energy "))
        self.energy_box = QComboBox()
        for key, text in design.ENERGY.items():
            self.energy_box.addItem(text, key)
        self.energy_box.setCurrentIndex(self.energy_box.findData(self.settings["energy"]))
        self.energy_box.setToolTip("How hard the show hits. Match the track: judged from loudness, drums and tempo.\nPeak: the whole room swings on the kick.")
        self.energy_box.activated.connect(lambda: self.choose_energy(self.energy_box.currentData()))
        bar.addWidget(self.energy_box)
        self.cancel_button.setEnabled(False)
        self.cancel_action.setVisible(False)  # only there while something can be cancelled: the toolbar is full

        # preview + transport
        self.stage = Stage(self)
        self.reference = None
        left = QWidget()
        lay = QVBoxLayout(left)
        header = QHBoxLayout()
        self.live = QLabel("RHYTHM   /   Open a track")
        self.live.setStyleSheet("color:#ff4d00; font-family:Michroma; font-size:11px; padding:3px")
        header.addWidget(self.live, 1)
        self.pin = QPushButton("Pin A")
        self.pin.setToolTip("Remember this lighting pass until another track is loaded. Editing and export always use the current show.")
        self.pin.clicked.connect(self.pin_reference)
        self.compare = QPushButton("View A")
        self.compare.setCheckable(True)
        self.compare.setEnabled(False)
        self.compare.toggled.connect(lambda on: self.stage.update())
        self.compare.setToolTip("Switch preview between the pinned cues and the current edit, at the same time position.")
        self.focus = QPushButton("Expand")
        self.focus.setCheckable(True)
        self.focus.setShortcut(QKeySequence("F11"))
        self.focus.setToolTip("Expand the stage or return to editing (F11)")
        self.focus.toggled.connect(self.focus_stage)
        for button_ in (self.pin, self.compare, self.focus):
            header.addWidget(button_)
        lay.addLayout(header)
        sync = QHBoxLayout()
        self.studio_test = QCheckBox("Studio Test")
        self.studio_test.setToolTip("Follow Music Sync from a local Windows Studio Play session.")
        self.studio_test.toggled.connect(self.set_studio)
        sync.addWidget(self.studio_test)
        self.copy_sync = QPushButton("Copy Lua")
        self.copy_sync.clicked.connect(self.copy_studio)
        self.copy_sync.setToolTip("Paste once in the Server Command Bar during Play.")
        sync.addWidget(self.copy_sync)
        self.offset = QDoubleSpinBox()
        self.offset.setDecimals(0)
        self.offset.setRange(-1000, 1000)
        self.offset.setSingleStep(10)
        self.offset.setSuffix(" ms")
        self.offset.setToolTip("Positive advances the music. Negative delays it.")
        self.offset.setEnabled(False)
        sync.addWidget(self.offset)
        self.sync_status = QLabel("Offline")
        sync.addWidget(self.sync_status, 1)
        lay.addLayout(sync)
        lay.addWidget(self.stage, 1)
        row = QHBoxLayout()
        self.transport = []
        for text, slot in (("Play / Pause", self.toggle), ("Stop", self.stop), ("Restart", self.restart)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            self.transport.append(b)
            row.addWidget(b)
        self.clock = QLabel(fmt(0))
        self.clock.setMinimumWidth(95)
        row.addWidget(self.clock)
        speed = QComboBox()
        for v in (0.5, 0.75, 1.0, 1.25, 1.5):
            speed.addItem(f"{v}×", v)
        speed.setCurrentIndex(2)
        speed.currentIndexChanged.connect(lambda: setattr(self.player, "speed", speed.currentData()))
        row.addWidget(speed)
        self.loop_box = QCheckBox("Loop")
        self.loop_box.setToolTip("Loop the selected events, or the section under the cursor")
        self.loop_box.toggled.connect(self.set_loop)
        row.addWidget(self.loop_box)
        jump = QLineEdit()
        jump.setPlaceholderText("Jump to 00:01:23.450")
        jump.returnPressed.connect(lambda: parse_time(jump.text()) is not None and self.seek(parse_time(jump.text())))
        row.addWidget(jump)
        self.transport.extend([speed, self.loop_box, jump])
        lay.addLayout(row)
        row = QHBoxLayout()
        calm = QCheckBox("Calm preview")
        calm.toggled.connect(self.stage.set_calm)
        row.addWidget(calm)
        for name, groups in (("Floor", ["DANCE_FLOOR", "FLOOR_LEDS"]), ("Ceiling", ["MAIN_CEILING_LEDS", "HEATING_ELEMENTS", "FAN_LIGHTING"]),
                             ("Movers", ["MOVING_HEADS", "SPOTLIGHTS"]), ("Tubes", ["PIXEL_TUBES"]), ("Lasers", ["LASERS"]), ("Effects", ["EFFECTS"])):
            box = QCheckBox(name)
            box.setChecked(True)
            box.toggled.connect(lambda on, g=groups: self.stage.muted.difference_update(g) if on else self.stage.muted.update(g))
            box.toggled.connect(lambda _: self.stage.update())
            row.addWidget(box)
        row.addWidget(QLabel("Volume"))
        self.volume = QSlider(Qt.Orientation.Horizontal)
        self.volume.setRange(0, 100)
        self.volume.setFixedWidth(110)
        self.volume.setAccessibleName("Volume")
        self.volume.valueChanged.connect(self.set_volume)
        self.volume.setValue(int(QSettings("Baltyk Group", "Cooker Room Song Analyzer").value("volume", 100)))
        self.set_volume(self.volume.value())
        row.addWidget(self.volume)
        lay.addLayout(row)

        self.tabs = QTabWidget()
        self.inspector_area, self.design_area, self.music_area, self.effects_area, self.palette_area, self.performance_area = (self._scroll() for _ in range(6))
        self.layers_area = self._scroll()
        self.sections_table = QTableWidget(0, 9)
        self.sections_table.setHorizontalHeaderLabels(["Name", "Type", "Start", "End", "Sure", "Palette", "Colours", "Lasers", "Character"])
        self.sections_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.sections_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        sections = QWidget()
        sl = QVBoxLayout(sections)
        grid = QHBoxLayout()
        for text, slot in (("Split at cursor", self.split_section), ("Merge with next", self.merge_section), ("Duplicate", self.duplicate_section),
                           ("New at cursor", self.split_section), ("Delete", self.delete_section), ("Regenerate selected", self.regenerate_sections)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            grid.addWidget(b)
        sl.addLayout(grid)  # over the table: under it nobody finds them
        sl.addWidget(self.sections_table)
        analysis = QWidget()
        al = QVBoxLayout(analysis)
        self.map_text = QTextEdit(readOnly=True)
        self.uncertain = QListWidget()
        self.uncertain.itemDoubleClicked.connect(lambda item: self.seek(item.data(Qt.ItemDataRole.UserRole)))
        al.addWidget(self.map_text, 2)
        al.addWidget(QLabel("Uncertain predictions (double-click to listen)"))
        al.addWidget(self.uncertain, 2)
        row = QHBoxLayout()
        for text, slot in (("Export Musical Map", self.export_map), ("Compare with another map", self.compare_map)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        al.addLayout(row)
        show = QWidget()
        ql = QVBoxLayout(show)
        row = QHBoxLayout()
        for text, slot in (("Evaluate show", self.evaluate_show), ("Repair weak spots", self.repair_show), ("New variation", self.new_variation)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        ql.addLayout(row)
        self.activation = Activation()
        self.activation.seek.connect(self.seek)
        ql.addWidget(self.activation, 3)
        self.quality_list = QListWidget()
        self.quality_list.itemDoubleClicked.connect(lambda i: i.data(Qt.ItemDataRole.UserRole) is not None and self.seek(i.data(Qt.ItemDataRole.UserRole)))
        ql.addWidget(self.quality_list, 2)
        self.quality_tab = show
        self.suggestions = Suggestions(self)
        for widget, name in ((self.inspector_area, "Inspector"), (sections, "Sections"), (self.suggestions, "Special effects"), (self.layers_area, "Layers"), (show, "Show quality"), (self.design_area, "Design"), (self.effects_area, "Effects"),
                             (self.palette_area, "Colours"), (self.music_area, "Music"), (analysis, "Analysis"), (self.performance_area, "Performance")):
            self.tabs.addTab(widget, name)

        upper = QSplitter(Qt.Orientation.Horizontal)
        upper.addWidget(left), upper.addWidget(self.tabs)
        upper.setSizes([640, 860])

        lower = self.timeline_box = QWidget()
        ll = QVBoxLayout(lower)
        ll.setContentsMargins(6, 0, 6, 4)
        row = QToolBar()
        row.addWidget(QLabel("Snap "))
        snap = QComboBox()
        snap.addItems(SNAPS)
        snap.setCurrentText("Beat")
        snap.currentTextChanged.connect(lambda v: setattr(self.timeline, "snap", v))
        row.addWidget(snap)
        for text, slot in (("−", lambda: self.timeline.zoom(1.5)), ("+", lambda: self.timeline.zoom(0.66)), ("Whole track", lambda: self.timeline.set_view(0, 1e12)),
                           ("Add event", self.add_event), ("Copy", self.copy_events), ("Paste", self.paste_events), ("Duplicate", self.duplicate_events),
                           ("Disable", self.disable_events), ("Delete", self.delete_events), ("Undo", self.undo), ("Keep suggestion", self.keep_suggestions),
                           ("Keep all", lambda: self.keep_suggestions(True)), ("Rebuild show", self.rebuild_all)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        ll.addWidget(row)
        self.timeline = Timeline(self)
        self.timeline_scroll = QScrollArea()
        self.timeline_scroll.setWidgetResizable(True)
        self.timeline.seek.connect(self.seek)
        self.timeline.selection_changed.connect(self.show_inspector)
        self.timeline.about_to_edit.connect(self.snapshot)
        self.timeline.events_moved.connect(self.changed)
        self.timeline.boundary_moved.connect(self.sections_changed)
        self.timeline_scroll.setWidget(self.timeline)
        ll.addWidget(self.timeline_scroll, 1)
        self.scroll = QScrollBar(Qt.Orientation.Horizontal)
        self.scroll.valueChanged.connect(lambda v: self.timeline.set_view(v, self.timeline.span) if v != int(self.timeline.start) else None)
        self.timeline.view_changed.connect(self._sync_scroll)
        ll.addWidget(self.scroll)

        main = QSplitter(Qt.Orientation.Vertical)
        main.addWidget(upper), main.addWidget(lower)
        main.setSizes([460, 520])
        self.setCentralWidget(main)
        for keys, slot in ((QKeySequence.StandardKey.Copy, self.copy_events), (QKeySequence.StandardKey.Paste, self.paste_events),
                           (QKeySequence.StandardKey.Undo, self.undo), (QKeySequence.StandardKey.Delete, self.delete_events),
                           (QKeySequence("Space"), self.toggle), (QKeySequence.StandardKey.Save, self.save_project),
                           (QKeySequence.StandardKey.Open, self.open_track), (QKeySequence("Ctrl+E"), self.export_preset),
                           (QKeySequence.StandardKey.HelpContents, self.show_help)):
            action = QAction(self)
            action.setShortcut(keys)
            action.triggered.connect(slot)
            self.addAction(action)
        self.build_settings_pages()
        self.show_inspector()
        self.statusBar().showMessage(self.model_status())

    def _scroll(self):
        area = QScrollArea()
        area.setWidgetResizable(True)
        return area

    def _page(self, area):
        page = QWidget()
        layout = QVBoxLayout(page)
        area.setWidget(page)
        return layout

    def missing_models(self):
        if not ml.available():
            return []
        return [key for key in models.MODELS if key not in models.LEGACY and not models.installed(key)]

    def offer_models(self):
        keys = self.missing_models()
        size = sum(models.MODELS[k]["size_mb"] for k in keys)
        names = "\n".join(f"•  {models.MODELS[k]['title']}  ({models.MODELS[k]['license']})" for k in keys)
        self.overlay.ask("Download the AI models?",
                         f"About {size} MB, once, from their authors:\n\n{names}\n\nThey find the beats, the voice and the instruments. "
                         "Your music is never uploaded. Without them the app works, but understands songs less well.",
                         [("Not now", self.skip_models, False), ("Download", lambda: self.download_models(keys), True)])

    def skip_models(self):
        self.overlay.welcome()
        if not tutorial_seen():
            self.show_tutorial(offer=True)

    def download_models(self, keys):
        def job(progress, cancel):
            for n, key in enumerate(keys):
                ml.check(cancel)
                models.install(key, progress=lambda m, n=n: progress(m, n / len(keys)))
            return None, None

        def done(*_):
            self.overlay.welcome()
            self.statusBar().showMessage("Models ready. Audio is processed on this computer only.")
            if not tutorial_seen():
                self.show_tutorial(offer=True)

        self.overlay.ask("Downloading the AI models…", "This can take a few minutes. It happens only once.", [])
        self.worker = Worker(job)
        self.worker.progress.connect(lambda stage, _: self.statusBar().showMessage(stage))
        self.worker.done.connect(done)
        self.worker.failed.connect(lambda message: self.overlay.ask(
            "The download did not finish", message + "\n\nCheck the internet connection and try again.",
            [("Continue without", self.skip_models, False), ("Try again", lambda: self.download_models(self.missing_models()), True)]))
        self.worker.start()

    def model_status(self):
        if not ml.available():
            return "AI models cannot run with this Python version. Signal processing only: no vocal detection. Use Python 3.14 for the full version."
        missing = [spec["title"] for key, spec in models.MODELS.items() if key not in models.LEGACY and not models.installed(key)]
        return "Models ready. Audio is processed on this computer only." if not missing else \
            f"Not installed: {', '.join(missing)}. Run setup_models.py; until then signal processing is used instead."

    def _slider(self, value, lo, hi, step, on_change):
        s = QSlider(Qt.Orientation.Horizontal)
        s.setRange(int(lo / step), int(hi / step))
        s.setValue(int(round(value / step)))
        label = QLabel(f"{value:g}")
        label.setMinimumWidth(34)
        s.valueChanged.connect(lambda v: label.setText(f"{v * step:g}"))
        s.sliderReleased.connect(lambda: on_change(round(s.value() * step, 3)))
        box = QWidget()
        layout = QHBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(s), layout.addWidget(label)
        return box

    def build_settings_pages(self):
        o, a = self.settings, self.analysis_settings

        def check(text, value, on_change):
            box = QCheckBox(text)
            box.setChecked(bool(value))
            box.toggled.connect(on_change)
            return box

        # design
        page = self._page(self.design_area)
        form = QFormLayout()
        page.addLayout(form)
        looks = QComboBox()
        looks.addItem("Auto (from the song)", "auto")
        for key, look in chorus.LOOKS.items():
            looks.addItem(look["name"], key)
        looks.setCurrentIndex(max(0, looks.findData(o["chorus_look"])))
        looks.setToolTip("How choruses and drops move light through the room. \"New variation\" also tries another one.")
        looks.activated.connect(lambda: self.set_setting("chorus_look", looks.currentData()))
        form.addRow("Chorus look", looks)
        lasers = QComboBox()
        for key, text in design.LASER_COLOURS.items():
            lasers.addItem(text, key)
        lasers.setCurrentIndex(max(0, lasers.findData(o["laser_colours"])))
        lasers.setToolTip("Whether the laser beams of one moment share a colour or show many")
        lasers.activated.connect(lambda: self.set_setting("laser_colours", lasers.currentData()))
        form.addRow("Laser colours", lasers)
        self.chorus_info = QLabel()
        self.chorus_info.setWordWrap(True)
        form.addRow(self.chorus_info)
        self.show_chorus_info()
        for key, text, lo, hi, step in (("intensity", "Overall intensity", 0.4, 1.3, 0.05), ("movement", "Movement intensity", 0.4, 1.8, 0.1),
                                        ("fade", "Transition smoothness", 0.25, 3, 0.25), ("variation", "Fixture variation", 0, 1, 0.1)):
            form.addRow(text, self._slider(o[key], lo, hi, step, lambda v, k=key: self.set_setting(k, v)))
        major = QComboBox()
        major.addItems(["1", "2", "3"])
        major.setCurrentText(str(o["max_major"]))
        major.currentTextChanged.connect(lambda v: self.set_setting("max_major", int(v)))
        form.addRow("Major effects at once", major)
        for key, text in (("high_confidence", "Confidence needed for major effects"), ("low_confidence", "Ignore predictions below")):
            form.addRow(text, self._slider(o[key], 0.2, 0.9, 0.05, lambda v, k=key: self.set_setting(k, v)))
        form.addRow(check("Blackout before a drop", o["blackout"], lambda v: self.set_setting("blackout", v)))
        form.addRow(check("Flash accents", o["flashes"], lambda v: self.set_setting("flashes", v)))
        form.addRow(check("Follow the notes, voice and stops", o["follow"], lambda v: self.set_setting("follow", v)))
        form.addRow(check("Blink faster when the music speeds up (builds, risers, fills)", o["rush"], lambda v: self.set_setting("rush", v)))
        form.addRow(check("Studio FX · lasers, heads and accents", o.get("studio_fx", True),
                          lambda v: self.set_setting("studio_fx", v)))
        form.addRow(check("Colourful quiet parts (blues and violets)", o["calm_colours"] == "contrast",
                          lambda v: self.set_setting("calm_colours", "contrast" if v else "palette")))
        form.addRow(check("Check the show and repair weak spots after generating", o["quality_pass"], lambda v: self.set_setting("quality_pass", v)))
        box = QGroupBox("Which fixtures answer to the music")
        mapping = QFormLayout(box)
        for part, text in (("kick", "Kick"), ("bass", "Bass"), ("snare", "Snare and clap"), ("hats", "Hi-hats"), ("vocals", "Vocals"), ("melody", "Melody"), ("energy", "Energy"), ("piano", "Piano"), ("synth", "Synth"), ("pads", "Sustained layer"), ("lead", "Melodic layer"), ("guitar", "Guitar"), ("strings", "Strings")):
            combo = QComboBox()
            for g in design.GROUPS:
                if part == "vocals" and g in ("DANCE_FLOOR", "FLOOR_LEDS"):
                    continue
                combo.addItem(design.LABELS[g], g)
            selected = combo.findData(o["mapping"][part])
            combo.setCurrentIndex(selected if selected >= 0 else combo.findData("SPOTLIGHTS"))
            combo.currentIndexChanged.connect(lambda _i, c=combo, k=part: (self.settings.__setitem__("mapping", {**self.settings["mapping"], k: c.currentData()}), self.auto_rebuild()))
            mapping.addRow(text, combo)
        page.addWidget(box)
        page.addStretch()

        # effects
        page = self._page(self.effects_area)
        page.addWidget(QLabel("The generator only uses what is ticked."))
        for key, text in FX_NAMES.items():
            box = check(text, o["fx"][key], lambda v, k=key: None)
            box.toggled.connect(lambda v, k=key, b=box: self.toggle_effect(k, v, b))
            page.addWidget(box)
        paper = QHBoxLayout()
        paper.addWidget(QLabel("Confetti colour"))
        self.paper_box = QComboBox()
        for key, text in (*design.CONFETTI_COLOURS.items(), ("own", "One colour of your choice")):
            self.paper_box.addItem(text, key)
        now = o.get("confetti_colour", "multi")
        self.paper_box.setCurrentIndex(max(0, self.paper_box.findData(now if now in design.CONFETTI_COLOURS else "own")))
        paper.addWidget(self.paper_box, 1)
        self.paper_color = ColorButton(None if now in design.CONFETTI_COLOURS else now, lambda c: self.set_setting("confetti_colour", c), "choose")
        self.paper_color.setEnabled(now not in design.CONFETTI_COLOURS)
        paper.addWidget(self.paper_color)

        def choose_paper():
            value = self.paper_box.currentData()
            self.paper_color.setEnabled(value == "own")
            self.paper_color.set_color((self.paper_color.color or "#FF4D00") if value == "own" else None)
            self.set_setting("confetti_colour", self.paper_color.color if value == "own" else value)
        self.paper_box.activated.connect(choose_paper)
        page.addLayout(paper)
        self.tint_boxes = {}
        for key, (text, _kinds) in design.TINTS.items():
            line, box, now = QHBoxLayout(), QComboBox(), o.get(key, "usual")
            own = now not in design.TINT_COLOURS
            for value, name in (*design.TINT_COLOURS.items(), ("own", "One colour of your choice")):
                box.addItem(name, value)
            box.setCurrentIndex(box.findData("own" if own else now))
            color = ColorButton(now if own else None, lambda c, k=key: self.set_setting(k, c), "choose")
            color.setEnabled(own)

            def choose(_n, k=key, box=box, color=color):
                value = box.currentData()
                color.setEnabled(value == "own")
                color.set_color((color.color or "#22D3EE") if value == "own" else None)
                self.set_setting(k, color.color if value == "own" else value)
            box.activated.connect(choose)
            line.addWidget(QLabel(text)), line.addWidget(box, 1), line.addWidget(color)
            self.tint_boxes[key] = box
            page.addLayout(line)
        page.addWidget(QLabel("Flashes are never red: a red strobe turns warm white."))
        page.addWidget(check("Let the show deploy the mirror ball by itself", o["auto_mirror"], lambda v: self.set_setting("auto_mirror", v)))
        box = QGroupBox("Strobe")
        form = QFormLayout(box)
        for key, text, lo, hi, step in (("rate", "Flashes per second", 1, 3, 0.5), ("duration", "Seconds", 0.1, 3, 0.1), ("intensity", "Intensity", 0.05, 1, 0.05)):
            form.addRow(text, self._slider(o["strobe"][key], lo, hi, step, lambda v, k=key: (self.settings["strobe"].__setitem__(k, v), self.auto_rebuild())))
        where = QComboBox()
        for g in ("STROBES", "MOVING_HEADS", "BLINDERS", "SPOTLIGHTS"):
            where.addItem(design.LABELS[g], g)
        where.currentIndexChanged.connect(lambda: (self.settings["strobe"].__setitem__("group", where.currentData()), self.auto_rebuild()))
        form.addRow("Lights", where)
        page.addWidget(box)
        page.addStretch()

        # music interpretation
        page = self._page(self.music_area)
        form = QFormLayout()
        page.addLayout(form)
        self.bpm_box = QDoubleSpinBox(minimum=40, maximum=220, decimals=2)
        self.bpm_box.editingFinished.connect(self.apply_bpm)
        form.addRow("BPM", self.bpm_box)
        row = QHBoxLayout()
        for text, slot in (("Half time", lambda: self.correct(tempo_scale=0.5, bpm=None)), ("Double time", lambda: self.correct(tempo_scale=2, bpm=None)),
                           ("First beat here", lambda: self.correct(first_beat=self.player.position_ms())), ("Bar starts here", lambda: self.correct(first_downbeat=self.player.position_ms(),bar_offset=0)),
                           ("Undo corrections", self.clear_corrections)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        form.addRow(row)
        row = QHBoxLayout()
        for text, delta in (("Beats −10 ms", -10), ("Beats +10 ms", 10)):
            b = QPushButton(text)
            b.clicked.connect(lambda _c, d=delta: self.nudge(d))
            row.addWidget(b)
        form.addRow(row)
        for label,step in (("−1 beat",-1),("+1 beat",1)):
            b=QPushButton(label)
            b.setToolTip("Change the start of the bar without moving the audio or individual beats")
            b.clicked.connect(lambda _,d=step:self.correct(bar_offset=(self.corrections.get("bar_offset",0)+d)%self.map["tempo"]["beats_per_bar"]))
            row.addWidget(b)
        signature_box = QComboBox()
        for n, text in ((0, "Detected"), (4, "4/4"), (3, "3/4")):
            signature_box.addItem(text, n)
        signature_box.currentIndexChanged.connect(lambda: self.correct(beats_per_bar=signature_box.currentData() or None))
        form.addRow("Time signature", signature_box)
        for key, text in (("drum_sensitivity", "Drum detection"), ("bass_sensitivity", "Bass detection"), ("vocal_sensitivity", "Vocal detection"), ("melody_sensitivity", "Melodic activity"),
                          ("section_sensitivity", "Section detection"), ("build_sensitivity", "Build-up detection"), ("drop_sensitivity", "Drop detection")):
            form.addRow(text, self._slider(a[key], 0.5, 1.8, 0.1, lambda v, k=key: self.reinterpret(**{k: v})))
        page.addWidget(QLabel("Changes reuse the model results, so they take seconds. Sections you edited are kept."))
        page.addStretch()

        self.build_layers_page()
        # colours
        self.build_palette_page()

        # performance
        page = self._page(self.performance_area)
        form = QFormLayout()
        page.addLayout(form)
        device = QComboBox()
        for value, text in (("auto", "Automatic (GPU if available)"), ("cpu", "CPU"), ("gpu", "GPU when available")):
            device.addItem(text, value)
        device.currentIndexChanged.connect(lambda: self.analysis_settings.__setitem__("device", device.currentData()))
        form.addRow("Run models on", device)
        mode = QComboBox()
        for value, text in (("fast", "Fast: one tag model, window moved every 1.5 s"), ("balanced", "Balanced: two tag models, every 0.75 s"), ("detailed", "Detailed: two tag models, every 0.25 s")):
            mode.addItem(text, value)
        mode.setCurrentIndex(mode.findData(a["analysis_mode"]))
        mode.currentIndexChanged.connect(lambda: self.analysis_settings.__setitem__("analysis_mode", mode.currentData()))
        form.addRow("Instrument analysis", mode)
        separate = QComboBox()
        separate.addItem("On: separate vocals, piano, drums and bass", True)
        separate.addItem("Off: much less accurate, no vocals or piano stem", False)
        separate.currentIndexChanged.connect(lambda: self.analysis_settings.__setitem__("use_stems", separate.currentData()))
        form.addRow("Source separation", separate)
        form.addRow(check("Low memory mode (slower)", a["low_memory"], lambda v: self.analysis_settings.__setitem__("low_memory", v)))
        try:
            found = ", ".join(ml.providers("auto"))
        except Exception as error:
            found = f"ONNX Runtime failed to load: {error}"
        note = QLabel(f"Available: {found}\nQuality and device apply to the next track you open.\n\n{self.model_status()}")
        note.setWordWrap(True)
        page.addWidget(note)
        page.addStretch()

    def build_layers_page(self):
        page = self._page(self.layers_area)
        note = QLabel("Show: draw the lane on the timeline. Use: let the layer influence the lights. Click a segment on the timeline to see the evidence and edit it.")
        note.setWordWrap(True)
        page.addWidget(note)
        for name in [*LANE_ORDER, "harmony"]:
            row = QHBoxLayout()
            row.addWidget(QLabel(LANE_NAMES[name]), 1)
            show = QCheckBox("Show")
            show.setChecked(name not in self.timeline.hidden)
            show.toggled.connect(lambda on, n=name: self.show_layer(n, on))
            row.addWidget(show)
            if name != "harmony":
                use = QCheckBox("Use")
                use.setChecked(name not in self.settings["layers_off"])
                use.toggled.connect(lambda on, n=name: self.set_setting("layers_off", sorted(set(self.settings["layers_off"]) - {n} if on else set(self.settings["layers_off"]) | {n})))
                add = QPushButton("Add segment at cursor")
                add.clicked.connect(lambda _c, n=name: self.add_segment(n))
                row.addWidget(use), row.addWidget(add)
            page.addLayout(row)
        page.addWidget(QLabel("Electric piano is not listed: neither model can tell it from piano or synth."))
        page.addStretch()

    def show_layer(self, name, on):
        self.timeline.hidden.discard(name) if on else self.timeline.hidden.add(name)
        self.timeline.picked = None
        self.timeline.fit_height()
        self.timeline.update()

    def add_segment(self, name):
        if not self.map:
            return
        self.snapshot()
        layers = self.map["instruments"]["layers"]
        step = self.map["instruments"]["step_ms"]
        layer = layers.setdefault(name, {"label": instruments.LAYERS[name], "intensity": [0] * (self.map["track"]["duration_ms"] // step),
                                         "confidence": [0] * (self.map["track"]["duration_ms"] // step), "segments": [], "sources": []})
        start = self.timeline.snapped(self.player.position_ms())
        layer["segments"].append({"start": start, "end": min(start + 8000, self.map["track"]["duration_ms"]), "intensity": 0.7, "confidence": 0.98,
                                  "trend": "stable", "entrance": "immediate", "fade_ms": 0, "user": True, "evidence": {"you": 1.0}})
        layer["segments"].sort(key=lambda s: s["start"])
        self.timeline.picked = (name, next(i for i, s in enumerate(layer["segments"]) if s["start"] == start))
        self.segment_changed(name)
        self.tabs.setCurrentIndex(0)

    def segment_changed(self, name):
        """A hand-edited layer is redrawn from its segments and kept through re-analysis."""
        layer, step = self.map["instruments"]["layers"][name], self.map["instruments"]["step_ms"]
        layer["edited"] = True
        n = len(layer["intensity"])
        layer["intensity"], layer["confidence"] = [0] * n, [0] * n
        for s in layer["segments"]:
            for i in range(max(0, s["start"] // step), min(n, (s["end"] + step - 1) // step)):
                ramp = min(1, max(0.15, (i * step - s["start"]) / s["fade_ms"])) if s["fade_ms"] else 1
                layer["intensity"][i], layer["confidence"][i] = round(s["intensity"] * ramp, 3), s["confidence"]
        self.timeline.fit_height()
        self.auto_rebuild()

    def segment_inspector(self, page):
        name, k = self.timeline.picked
        layer = self.map["instruments"]["layers"][name]
        if k >= len(layer["segments"]):
            return False
        s = layer["segments"][k]
        title = QLabel(f"{layer['label']}: {fmt(s['start'])} to {fmt(s['end'])}")
        title.setWordWrap(True)
        page.addWidget(title)
        form = QFormLayout()
        page.addLayout(form)

        def change(**values):
            self.snapshot()
            target = self.map["instruments"]["layers"][name]["segments"][k]
            target.update(values, user=True, confidence=0.98)
            self.segment_changed(name)

        form.addRow("Start", TimeEdit(s["start"], lambda v: change(start=min(v, s["end"] - 500))))
        form.addRow("End", TimeEdit(s["end"], lambda v: change(end=max(v, s["start"] + 500))))
        form.addRow("Fade-in (ms)", TimeEdit(s["fade_ms"], lambda v: change(fade_ms=v, entrance="gradual" if v else "immediate")))
        box = QDoubleSpinBox(minimum=0, maximum=100, decimals=0)
        box.setValue(s["intensity"] * 100)
        box.editingFinished.connect(lambda: abs(box.value() - s["intensity"] * 100) > 0.5 and change(intensity=box.value() / 100))
        form.addRow("Activity (%)", box)
        form.addRow("Confidence", QLabel("set by you" if s["user"] else f"{int(s['confidence'] * 100)}%"))
        form.addRow("Trend", QLabel(s["trend"]))
        form.addRow("Entrance", QLabel(s["entrance"] + (f" over {s['fade_ms'] / 1000:.1f} s" if s["fade_ms"] else "")))
        evidence = QGroupBox("Evidence, average over this segment (model scores are not probabilities of being right)")
        rows = QFormLayout(evidence)
        for source, value in s["evidence"].items():
            rows.addRow(source, QLabel(f"{value:.2f}"))
        page.addWidget(evidence)

        def delete():
            self.snapshot()
            del self.map["instruments"]["layers"][name]["segments"][k]
            self.timeline.picked = None
            self.segment_changed(name)

        b = QPushButton("Delete segment (false detection)")
        b.clicked.connect(delete)
        page.addWidget(b)
        page.addStretch()
        return True

    # ---------- show quality ----------
    def evaluate_show(self):
        if not self.map:
            return
        data = preset.export(self.map, self.events, self.settings)
        result, issues, timeline = quality.evaluate(data, self.map, self.settings)
        self.activation.show_data(timeline, self.map["sections"])
        self.quality_list.clear()
        for key, label in QUALITY_LABELS.items():
            self.quality_list.addItem(f"{label}: {result[key]}")
        for kind, t, _amount, text in issues:
            self.quality_list.addItem("Weak spot: " + text)
            self.quality_list.item(self.quality_list.count() - 1).setData(Qt.ItemDataRole.UserRole, int(t * 1000))
        if not issues:
            self.quality_list.addItem("No empty, static or flat stretches found. That does not prove the show is good; watch it.")

    def repair_show(self):
        if not self.map:
            return
        self.snapshot()
        repaired, done = quality.improve(self.events, self.map, self.settings)
        for e in repaired[:]:
            if "id" not in e:
                e["id"], self.next_id = self.next_id, self.next_id + 1
        self.events = repaired
        self.changed()
        self.evaluate_show()
        self.statusBar().showMessage(f"{len(done)} weak spots repaired." if done else "Nothing to repair.")

    def new_variation(self):
        self.set_setting("variation_seed", self.settings["variation_seed"] + 1)
        self.evaluate_show()

    def build_palette_page(self):
        o = self.settings
        page = self._page(self.palette_area)
        custom = o["palette"] in o["custom_palettes"]
        picked = f"Auto: {design.palette_name(o)}" if o["palette"] == design.AUTO else o["palette"]
        heading = QLabel(f"<b>{picked}</b>: the song's main palette")
        page.addWidget(heading)
        row = QHBoxLayout()
        for text, slot, on in (("New palette", self.new_palette, True), ("Edit", self.edit_current_palette, True), ("Delete", self.delete_palette, custom)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            b.setEnabled(on)
            row.addWidget(b)
        page.addLayout(row)
        row = QHBoxLayout()
        for i, color in enumerate(design.palette(o)):
            button = ColorButton(color, lambda c, i=i: self.edit_palette(i, c))
            button.setText("")
            button.setMinimumHeight(30)
            button.setToolTip("Click to change this colour")
            row.addWidget(button)
        page.addLayout(row)

        box = QGroupBox("Colours per part of the song")
        parts = QFormLayout(box)
        journey = QCheckBox("Change colours from part to part")
        journey.setChecked(o["journey"])
        journey.toggled.connect(lambda v: self.set_colours("journey", v))
        parts.addRow(journey)
        for part, text in design.PARTS.items():
            choice = QComboBox()
            auto = design.part_palette_name(part, {**o, "part_palettes": {}})
            fill_palettes(choice, o, [("", f"Auto: {auto}"), (design.SONG, "Same as the song")])
            choice.setCurrentIndex(max(0, choice.findData(o["part_palettes"].get(part, ""))))
            choice.activated.connect(lambda _i, p=part, c=choice: self.set_part_palette(p, c.currentData()))
            parts.addRow(text, choice)
        parts.addRow(QLabel("One section on its own: the Palette column in the Sections tab."))
        page.addWidget(box)
        page.addWidget(QLabel("A colour chosen for a group replaces the section colour for it."))
        form = QFormLayout()
        page.addLayout(form)
        for g in design.GROUPS:
            if g == "STROBES":
                continue
            row = QHBoxLayout()
            button = ColorButton(o["group_colors"].get(g), lambda c, g=g: self.set_group_color(g, c), "follow palette")
            clear = QPushButton("×")
            clear.clicked.connect(lambda _c, g=g, b=button: (b.set_color(None), self.set_group_color(g, None)))
            row.addWidget(button), row.addWidget(clear)
            form.addRow(design.LABELS[g], row)

    # ---------- settings ----------
    def set_setting(self, key, value):
        if self.settings.get(key) == value:
            return
        self.snapshot()
        self.settings[key] = value
        if key == "mode" and value == "manual":
            self.events = [e for e in self.events if e.get("manual")]
            self.rebuild()
            self.changed()
            return
        self.auto_rebuild()
        if key in ("palette", "variation_seed", "chorus_look"):
            self.build_palette_page()
            self.map_changed()

    def set_effect(self, key, value):
        self.snapshot()
        self.settings["fx"][key] = value
        if not value:  # off means off: remove it everywhere, including your own events
            self.events = [e for e in self.events if e["type"] not in FX_TYPES.get(key, ()) and not (key == "blinders" and e.get("groups") == ["BLINDERS"])]
        self.auto_rebuild()

    def set_group_color(self, group, color):
        self.snapshot()
        if color:
            self.settings["group_colors"][group] = color
        else:
            self.settings["group_colors"].pop(group, None)
        self.auto_rebuild()

    def set_colours(self, key, value):
        """A change of colours: rebuild and show it everywhere."""
        if self.settings.get(key) == value:
            return
        self.set_setting(key, value)
        self.build_palette_page()
        self.map_changed()

    def set_part_palette(self, part, name):
        chosen = dict(self.settings["part_palettes"])
        chosen.pop(part, None)
        if name:
            chosen[part] = name
        self.set_colours("part_palettes", chosen)

    def _palettes_changed(self):
        """Keep your palettes for next time and redraw what shows them."""
        if not palettes.save(self.settings["custom_palettes"]):
            self.statusBar().showMessage("The palette could not be saved for next time; it is kept in this project.", 10000)
        self.sync_combos()
        self.build_palette_page()
        self.auto_rebuild()
        self.map_changed()

    def new_palette(self):
        name, i = "My palette", 2
        while name in self.settings["custom_palettes"]:
            name, i = f"My palette {i}", i + 1
        dialog = PaletteEditor(self, name, design.palette(self.settings), self.settings["custom_palettes"])
        if dialog.exec():
            self.snapshot()
            name = dialog.name.text()
            self.settings["custom_palettes"] = {**self.settings["custom_palettes"], name: dialog.colors}
            self.settings["palette"] = name
            self._palettes_changed()

    def edit_current_palette(self):
        old = design.palette_name(self.settings)
        mine = old in self.settings["custom_palettes"]
        others = [n for n in self.settings["custom_palettes"] if n != old]
        dialog = PaletteEditor(self, old if mine else f"{old} (mine)", design.palette(self.settings), others)
        if dialog.exec():
            self.snapshot()
            self._replace_palette(old if mine else None, dialog.name.text(), dialog.colors)

    def _replace_palette(self, old, name, colors):
        """Store `colors` under `name`; if it was `old` before, everything that used `old` follows the new name."""
        o = self.settings
        kept = {n: c for n, c in o["custom_palettes"].items() if n != old}
        o["custom_palettes"] = {**kept, name: list(colors)}
        o["palette"] = name
        if old and old != name:
            o["part_palettes"] = {p: name if n == old else n for p, n in o["part_palettes"].items()}
            for s in self.map["sections"] if self.map else []:
                if s.get("palette") == old:
                    s["palette"] = name
        self._palettes_changed()

    def delete_palette(self):
        o = self.settings
        name = o["palette"]
        if name not in o["custom_palettes"] or QMessageBox.question(self, "Delete palette", f"Delete the palette “{name}”?") != QMessageBox.StandardButton.Yes:
            return
        self.snapshot()
        o["custom_palettes"] = {n: c for n, c in o["custom_palettes"].items() if n != name}
        o["part_palettes"] = {p: n for p, n in o["part_palettes"].items() if n != name}
        for s in self.map["sections"] if self.map else []:
            if s.get("palette") == name:
                s.pop("palette")
        o["palette"] = design.AUTO
        self._palettes_changed()

    def edit_palette(self, index, color):
        """One colour of the song's palette. A built-in palette is copied first, so it stays as it was."""
        old = design.palette_name(self.settings)
        mine = old in self.settings["custom_palettes"]
        colors = list(design.palette(self.settings))
        colors[index] = color
        self.snapshot()
        self._replace_palette(old if mine else None, old if mine else f"{old} (mine)", colors)

    def sync_palette_box(self):
        box = self.palette_box
        box.blockSignals(True)
        box.clear()
        fill_palettes(box, self.settings, [(design.AUTO, "Auto (per song)")])
        box.setIconSize(pixmap(["#000000"], 40).size())
        box.setCurrentIndex(max(0, box.findData(self.settings["palette"])))
        box.blockSignals(False)

    def sync_combos(self):
        self.sync_palette_box()
        for box, key in ((self.mode_box, "mode"), (self.density_box, "density"), (self.energy_box, "energy")):
            box.blockSignals(True)
            box.setCurrentIndex(box.findData(self.settings[key]))
            box.blockSignals(False)

    # ---------- analysis ----------
    def busy(self):
        return self.worker is not None and self.worker.isRunning()

    def run(self, job, done):
        if self.busy():
            self.statusBar().showMessage("Still working on the previous step.")
            return
        self.worker = Worker(job)
        self.worker.progress.connect(self.on_progress)
        self.worker.done.connect(done)
        self.worker.failed.connect(self.failed)
        self.worker.finished.connect(self._job_over)
        self.cancel_button.setEnabled(True)
        self.cancel_action.setVisible(True)
        self.player.pause()
        self.worker.start()
        self._update_enabled()

    def cancel(self):
        if self.busy():
            self.worker.cancelled = True
            self.statusBar().showMessage("Cancelling. This takes a few seconds while the current step stops…")
            self.overlay.title.setText("Cancelling…")

    def on_progress(self, stage, fraction):
        self.overlay.update_progress(stage, fraction)
        self.statusBar().showMessage(stage)
        self.setWindowTitle(f"{int(self.overlay.progress.value * 100)}% · analyzing · Cooker Room Song Analyzer")

    def _job_over(self):
        self.cancel_button.setEnabled(False)
        self.cancel_action.setVisible(False)
        self._update_enabled()
        self._title()

    def failed(self, message):
        if "cancelled" in message:
            self.statusBar().showMessage("Analysis cancelled. Nothing was changed.", 8000)
            self.overlay.dismiss() if self.map else self.overlay.welcome()
        else:
            self.statusBar().showMessage("The analysis did not finish.")
            self.overlay.failed(message)
            QApplication.alert(self)

    def _update_enabled(self):
        ready = self.map is not None and not self.busy()
        self.pin.setEnabled(ready)
        self.studio_test.setEnabled(ready)
        self.compare.setEnabled(ready and self.reference is not None)
        for widget in self.open_buttons:
            widget.setEnabled(not self.busy())
        for widget in self.needs_track:
            widget.setEnabled(ready)
        for widget in (self.tabs, self.timeline, self.mode_box, self.palette_box, self.density_box, self.energy_box):
            widget.setEnabled(not self.busy())

    def _title(self):
        name = f"{self.map['track']['name']}{' •' if self.dirty else ''} · " if self.map else ""
        self.setWindowTitle(f"{name}Cooker Room Song Analyzer {__version__}")

    def confirm_discard(self):
        """True when it is fine to lose what is on screen."""
        if not self.dirty or not self.map:
            return True
        buttons = QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel
        answer = QMessageBox.question(self, "Unsaved changes", f"Save your changes to “{self.map['track']['name']}” first?", buttons, QMessageBox.StandardButton.Save)
        if answer == QMessageBox.StandardButton.Save:
            self.save_project()
            return not self.dirty
        return answer == QMessageBox.StandardButton.Discard

    def dragEnterEvent(self, event):
        if not self.busy() and any(u.toLocalFile().lower().endswith((".mp3", ".wav", ".flac", ".ogg")) for u in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self, event):
        path = next((u.toLocalFile() for u in event.mimeData().urls() if u.toLocalFile().lower().endswith((".mp3", ".wav", ".flac", ".ogg"))), None)
        if path and self.confirm_discard():
            self.analyse(path)

    def open_track(self):
        if self.busy() or not self.confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Open track", "", "Audio (*.mp3 *.wav *.flac *.ogg)")
        if path:
            self.analyse(path)

    def analyse(self, path, project=None):
        self.studio_test.setChecked(False)
        settings = dict(self.analysis_settings)
        corrections = (project or {}).get("corrections", {})

        show_settings = copy.deepcopy(design.merged_settings(project["settings"]) if project else self.settings)

        def job(progress, cancel):
            signals = pipeline.listen(path, settings, progress, cancel)
            keep = project["map"]["sections"] if project else None
            layers = project["map"].get("instruments") if project else None
            music_map = pipeline.interpret(signals, settings, corrections, progress, cancel, keep, layers)
            events = None
            if not project:
                progress("Designing the show", 0.2)
                events = compose(music_map, show_settings)
                ml.check(cancel)
            return signals, (music_map, events)

        def done(signals, result):
            music_map, events = result
            self.player.stop()
            self.reference = None
            self.compare.setChecked(False)
            self.compare.setEnabled(False)
            self.settings.pop("import_beats", None)
            self.signals, self.map, self.audio_path = signals, music_map, str(path)
            self.corrections = dict(corrections)
            self.player.load(signals.audio.stereo, signals.audio.sr)
            hop = 2205
            mono = signals.audio.stereo.mean(axis=1)
            rms = np.sqrt(np.mean(mono[:len(mono) // hop * hop].reshape(-1, hop) ** 2, axis=1))
            self.wave = np.clip(rms / (np.percentile(rms, 99) + 1e-9), 0, 1)
            self.history, self.removed, self.selected, self.events = [], set(), set(), []
            if project:
                self.settings = design.merged_settings(project["settings"])
                self.settings["custom_palettes"] = {**palettes.load(), **self.settings["custom_palettes"]}
                self.events, self.removed = project["events"], set(project.get("removed", []))
                self.next_id = 1 + max((e["id"] for e in self.events), default=0)
                self.sync_combos(), self.build_settings_pages()
            else:
                for e in events:
                    e["id"], self.next_id = self.next_id, self.next_id + 1
                self.events = events
            self.timeline.picked = None
            self.timeline.fit_height()
            self.timeline.set_view(0, min(90000, music_map["track"]["duration_ms"]))
            self.changed()
            self.map_changed()
            t = music_map["tempo"]
            self.statusBar().showMessage(f"{music_map['track']['name']}: {t['bpm']} BPM. Models used: {', '.join(signals.models) or 'none (signal processing only)'}.")
            self.dirty = False
            self._title()
            self.announce_ready(signals, project)

        if self.busy():
            return
        self.overlay.working(Path(path).stem)
        self._job_started = self.overlay.started
        self.run(job, done)

    def announce_ready(self, signals, project):
        """Say clearly that it worked, what was found and what to do next."""
        import time
        m = self.map
        took = duration_words(time.monotonic() - self._job_started)
        style = design.show_style(m, self.settings)
        lines = [f"{m['track']['name']}  ·  {fmt(m['track']['duration_ms'])[3:8]}  ·  {m['tempo']['bpm']} BPM  ·  {len(m['sections'])} sections  ·  {len(self.events)} lighting events",
                 f"Took {took}. Models used: {', '.join(signals.models) or 'none (signal processing only)'}."]
        buttons = [("Close", self.overlay.dismiss, False), ("Play the show  (Space)", lambda: (self.overlay.dismiss(), self.player.play()), True)]
        if project:
            lines.append("Your saved work was restored.")
        else:
            lines.append(f"Show energy: <b>{design.ENERGY[style].lower()}</b>. Change it at the top under Energy.")
            count = len(self.suggestions.rows)
            if count:
                lines.append(f"{count} special moments are suggested (fire, confetti, sparks, strobe and more).")
                buttons.insert(1, ("See the suggestions", self.show_suggestions, False))
        if any(e["type"] in ("strobe", "screen_strobe") for e in self.events):
            lines.append(FLASH_WARNING)
            buttons.insert(0, ("Remove strobes", self.remove_strobes, False))
        self.overlay.body.setTextFormat(Qt.TextFormat.RichText)
        self.overlay.finished("Your show is ready", "<br><br>".join(lines), buttons)
        QApplication.alert(self)

    def show_suggestions(self):
        self.overlay.dismiss()
        self.tabs.setCurrentWidget(self.suggestions)

    def remove_strobes(self):
        self.snapshot()
        for key in ("strobes", "screen_strobe"):
            self.settings["fx"][key] = False
        self.events = [e for e in self.events if e["type"] not in ("strobe", "screen_strobe")]
        with_busy(self, "Removing the strobes…", lambda: (self.auto_rebuild(), self.build_settings_pages()))
        self.overlay.dismiss()

    def set_moments(self, chosen):
        """Switch suggested moments on or off and rebuild."""
        self.snapshot()
        self.settings["moments"] = {**self.settings.get("moments", {}), **chosen}
        with_busy(self, "Rebuilding the show…", self.auto_rebuild)

    def set_moment_colour(self, moment, color=None):
        """One suggested moment in a colour of its own; None gives it its usual one back."""
        chosen = {k: v for k, v in self.settings.get("moment_colours", {}).items() if k != moment}
        if color is not None:
            chosen[moment] = design.safe_flash(color) if moment.startswith("screen_strobe") else color
        self.snapshot()
        self.settings["moment_colours"] = chosen
        with_busy(self, "Rebuilding the show…", self.auto_rebuild)

    def show_tutorial(self, offer=False):
        if self.tutorial is not None and self.tutorial.isVisible():
            return
        self.tutorial = Tutorial(self, offer is True)
        self.tutorial.open()

    def add_peak_effects(self):
        self.snapshot()
        self.settings["fx"].update(strobes=True, screen_strobe=True, sparks=True, confetti=True)
        self.settings["max_major"] = 3
        with_busy(self, "Adding strobes, sparks and confetti…", lambda: (self.auto_rebuild(), self.build_settings_pages()))
        self.overlay.dismiss()

    def toggle_effect(self, key, on, box):
        if on and key in ("strobes", "screen_strobe"):
            answer = QMessageBox.warning(self, "Strobes", FLASH_WARNING + "<br><br>Switch strobes on?", QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                box.blockSignals(True), box.setChecked(False), box.blockSignals(False)
                return
        with_busy(self, "Rebuilding the show…", lambda: self.set_effect(key, on))

    def choose_energy(self, value):
        with_busy(self, "Rebuilding the show…", lambda: self.set_setting("energy", value))
        if value == "peak" and not self.settings["fx"]["strobes"] and self.map:
            answer = QMessageBox.question(self, "Peak show", "Also add strobes, sparks and confetti?<br><br>" + FLASH_WARNING,
                                          QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
            if answer == QMessageBox.StandardButton.Yes:
                self.add_peak_effects()

    def show_help(self):
        QMessageBox.information(self, "How to use", "<b>Work order:</b> open a track → check the sections → play → adjust → export.<br><br>"
                                "Ctrl+O open track &nbsp; Ctrl+S save &nbsp; Ctrl+E export<br>Space play or pause &nbsp; Esc cancel analysis<br>"
                                "Ctrl+C / Ctrl+V copy and paste events &nbsp; Del delete &nbsp; Ctrl+Z undo<br><br>"
                                "Timeline: click to select, Shift-click for several, drag to move, mouse wheel to zoom, Shift+wheel to scroll. "
                                "Click an instrument bar to see why it was detected.")

    def reinterpret(self, **changes):
        """Redo drums, bass, vocals and structure from cached stems and beats. No model runs."""
        self.analysis_settings.update({k: v for k, v in changes.items() if k in pipeline.DEFAULTS})
        if not self.signals:
            return
        self.snapshot()
        keep = self.map["sections"] if any(s["user"] or s.get("palette") or s.get("colors") for s in self.map["sections"]) else None
        settings, corrections = dict(self.analysis_settings), dict(self.corrections)
        layers = self.map.get("instruments")

        def job(progress, cancel):
            return self.signals, pipeline.interpret(self.signals, settings, corrections, progress, cancel, keep, layers)

        def done(_, music_map):
            if keep:  # the last section still has to end with the track
                music_map["sections"][-1]["end"] = music_map["track"]["duration_ms"]
            self.map = music_map
            self.auto_rebuild()
            self.map_changed()
            self.overlay.dismiss()
            self.statusBar().showMessage("Analysis updated.", 8000)

        if self.busy():
            return
        self.overlay.working(self.map["track"]["name"], "Applying your correction. This reuses the model results, so it is quick.")
        self.run(job, done)

    def correct(self, **values):
        for key, value in values.items():
            if value is None:
                self.corrections.pop(key, None)
            else:
                self.corrections[key] = value
        self.reinterpret()

    def apply_bpm(self):
        if self.map and abs(self.bpm_box.value() - self.map["tempo"]["bpm"]) > 0.005:
            self.correct(bpm=self.bpm_box.value(), tempo_scale=None, first_beat=self.map["beats_ms"][0])

    def nudge(self, delta):
        if self.map:
            self.correct(first_beat=self.map["beats_ms"][0] + delta)

    def clear_corrections(self):
        self.corrections = {}
        self.reinterpret()

    # ---------- show ----------
    def rebuild(self, only=None):
        """Generate again. Your own and changed events always stay."""
        if not self.map:
            return
        kept = [e for e in self.events if e.get("manual") or e.get("locked") or (only is not None and e.get("section") not in only)]
        taken = {signature(e) for e in kept}
        generated = compose(self.map, self.settings, only)
        fresh = [e for e in generated if signature(e) not in self.removed and signature(e) not in taken]
        for e in fresh:
            e["id"], self.next_id = self.next_id, self.next_id + 1
        self.events = sorted(kept + fresh, key=lambda e: e["t"])
        self.selected = set()

    def rebuild_all(self):
        def work():
            self.snapshot()
            self.rebuild()
            self.changed()
        with_busy(self, "Rebuilding the show…", work)

    def show_chorus_info(self):
        """Which choreography and colours this song's choruses got."""
        if not self.map:
            self.chorus_info.setText("Open a track to see what its choruses get.")
            return
        design.tune(self.map, self.settings)
        main, answer = chorus.choose(self.map, self.settings, design.track_power(self.map))
        short = lambda key: chorus.LOOKS[key]["name"].split(":")[0]
        self.chorus_info.setText(f"Main motif: {short(main)}. Response: {short(answer)}. Colours: {design.palette_name(self.settings)}.")

    def auto_rebuild(self):
        if self.map and self.settings["mode"] != "manual":
            self.rebuild()
        self.changed()

    def changed(self):
        self.events.sort(key=lambda e: e["t"])
        self.compare.setChecked(False)
        self._preview = None
        if self.map:
            self.suggestions.refresh()
            self.show_beams()
        self.timeline.update()
        self.show_inspector()

    def focus_stage(self, expanded):
        self.tabs.setVisible(not expanded)
        self.timeline_box.setVisible(not expanded)
        self.focus.setText("Restore" if expanded else "Expand")
        self.stage.update()

    def pin_reference(self):
        if self.map:
            self.compare.setChecked(False)
            self.reference = (copy.deepcopy(self.preview_events()), self.default_color(), self.map["tempo"]["bpm"], self.preview_beats)
            self.compare.setEnabled(True)
            self.statusBar().showMessage("Pinned A. Make changes, then use View A to compare at the same time.", 6000)

    def preview_events(self):
        if not self.map:
            return None
        if self._preview is None:
            data = preset.export(self.map, self.events, self.settings)
            self._preview = data["events"]
            self.preview_beats = data["track"].get("beatSeconds",[])
        return self._preview

    def default_color(self):
        return design.palette(self.settings)[0]

    # ---------- history ----------
    def snapshot(self):
        if self.map and not self.dirty:
            self.dirty = True
            self._title()
        self.history.append(copy.deepcopy((self.events, self.map["sections"] if self.map else [], self.removed, self.settings)))
        del self.history[:-40]

    def undo(self):
        if not self.history:
            return
        self.events, sections, self.removed, self.settings = self.history.pop()
        if self.map and sections:
            self.map["sections"] = sections
        self.selected = set()
        self.sync_combos()
        self.changed()
        self.map_changed()

    # ---------- events ----------
    def chosen(self):
        return [e for e in self.events if e["id"] in self.selected]

    def mark_manual(self, e):
        if not e.get("manual"):
            self.removed.add(signature(e))
        e["manual"] = True

    def edit(self, fn):
        self.snapshot()
        for e in self.chosen():
            self.mark_manual(e)
            fn(e)
            if e.get("stage") not in preset.stagefx.choices(e):
                for key in ("stage","cycle","direction","spread","banks","lift","blendBeats"):
                    e.pop(key,None)
        self.changed()

    def _new(self, data):
        data = {**copy.deepcopy(data), "id": self.next_id, "manual": True}
        self.next_id += 1
        self.events.append(data)
        return data

    def add_event(self, kind="pattern"):
        if not self.map:
            return
        self.snapshot()
        kind = kind if isinstance(kind, str) else "pattern"
        e = self._new({"t": self.timeline.snapped(self.player.position_ms()), "type": kind, **TEMPLATES[kind]})
        self.selected = {e["id"]}
        self.changed()

    def copy_events(self):
        if self.selected:
            self.clipboard = copy.deepcopy(self.chosen())

    def paste_events(self, at=None):
        if not self.clipboard or not self.map:
            return
        self.snapshot()
        base = min(e["t"] for e in self.clipboard)
        at = self.timeline.snapped(self.player.position_ms()) if at is None or isinstance(at, bool) else at
        self.selected = set()
        for c in self.clipboard:
            e = self._new({**c, "t": min(at + c["t"] - base, self.map["track"]["duration_ms"] - 50)})
            e.pop("suggested", None), e.pop("off", None)
            self.selected.add(e["id"])
        self.changed()

    def duplicate_events(self):
        if self.selected:
            self.copy_events()
            self.paste_events(min(e["t"] for e in self.clipboard) + int(240000 / self.map["tempo"]["bpm"]))

    def disable_events(self):
        self.edit(lambda e: e.__setitem__("off", not e.get("off")))

    def delete_events(self):
        if not self.selected:
            return
        self.snapshot()
        self.removed |= {signature(e) for e in self.chosen()}
        self.events = [e for e in self.events if e["id"] not in self.selected]
        self.selected = set()
        self.changed()

    def keep_suggestions(self, everything=False):
        self.snapshot()
        for e in self.events:
            if e.get("suggested") and (everything is True or e["id"] in self.selected):
                e.pop("suggested"), e.pop("off", None)
                self.mark_manual(e)
        self.changed()

    # ---------- inspector ----------
    def show_inspector(self):
        page = self._page(self.inspector_area)
        chosen = self.chosen()
        if not chosen and self.map and self.timeline.picked and self.segment_inspector(page):
            return
        if not chosen:
            page.addWidget(QLabel("Click an event on the timeline, Shift-click for several, or add one:"))
            combo = QComboBox()
            combo.addItems(TEMPLATES)
            add = QPushButton("Add at cursor")
            add.clicked.connect(lambda: self.add_event(combo.currentText()))
            page.addWidget(combo), page.addWidget(add)
            page.addStretch()
            return
        form = QFormLayout()
        page.addLayout(form)

        def spin(value, lo, hi, step, on_change, decimals=2):
            box = QDoubleSpinBox(minimum=lo, maximum=hi, singleStep=step, decimals=decimals)
            box.setValue(value)
            box.editingFinished.connect(lambda: abs(box.value() - value) > 1e-6 and on_change(box.value()))
            return box

        def combo(items, value, on_change):
            box = QComboBox()
            box.addItems(items)
            box.setCurrentText(str(value))
            box.textActivated.connect(on_change)
            return box

        if len(chosen) > 1:
            form.addRow(QLabel(f"{len(chosen)} events selected"))
            form.addRow("Move by (seconds)", spin(0, -600, 600, 0.01, lambda v: self.edit(lambda e: e.__setitem__("t", max(0, e["t"] + int(v * 1000)))), 3))
            form.addRow("Intensity (%)", spin(0, 0, 100, 5, lambda v: self.edit(lambda e: e.__setitem__("intensity", v / 100)), 0))
            form.addRow("Colour", ColorButton(None, lambda c: self.edit(lambda e: e.__setitem__("color", c)), "choose for all"))
            form.addRow("Send to group", combo(["choose"] + design.GROUPS, "choose", lambda g: g != "choose" and self.edit(lambda e: "groups" in e and e.__setitem__("groups", [g]))))
            page.addStretch()
            return
        e = chosen[0]
        near = self.timeline.neighbours(e)  # what lies on top of each other on the timeline
        if len(near) > 1:
            form.addRow(QLabel("More than one thing happens here. Choose which one to edit\n(or click the same place again):"))
            for q in near:
                b = QPushButton(f"{q['type']}  {fmt(q['t'])[4:10]}")
                b.setCheckable(True)
                b.setChecked(q["id"] == e["id"])
                b.clicked.connect(lambda _on, i=q["id"]: (setattr(self, "selected", {i}), self.timeline.update(), QTimer.singleShot(0, self.show_inspector)))
                form.addRow(b)

        def set_(key, value):
            self.edit(lambda x: x.__setitem__(key, value))

        def change_type(kind):
            def apply(x):
                keep = {k: x[k] for k in ("id", "t", "manual", "section") if k in x}
                groups, color = x.get("groups"), x.get("color")
                x.clear()
                x.update(keep, type=kind, **copy.deepcopy(TEMPLATES[kind]))
                if groups and "groups" in x:
                    x["groups"] = groups
                if color and "groups" in x:
                    x["color"] = color
            self.edit(apply)

        form.addRow("Type", combo(list(TEMPLATES) + (["hits"] if e["type"] == "hits" else []), e["type"], change_type))
        options = preset.stagefx.choices(e)
        if options:
            def select_stage(value):
                def change(x):
                    x.pop("banks",None)
                    if value == "base":
                        x.pop("stage",None)
                    else:
                        x["stage"] = value
                self.edit(change)
            form.addRow("Studio figure", combo(["base", *options], e.get("stage","base"), select_stage))
            if e.get("stage"):
                form.addRow("Direction", combo(["1","-1"], e.get("direction",1), lambda v:set_("direction",int(v))))
                if e["type"] != "pattern":
                    form.addRow("Cycle (beats)", spin(e.get("cycle",8),2,64,1,lambda v:set_("cycle",v)))
                if e["type"] == "lasers":
                    form.addRow("Spread", spin(e.get("spread",1),.5,1.4,.05,lambda v:set_("spread",v)))
                    if e.get("stage") in ("wall","ceiling","helix","bloom","scissors"):
                        form.addRow("Lift",spin(e.get("lift",1),.5,1.4,.05,lambda v:set_("lift",v)))
                    form.addRow("Blend (beats)",spin(e.get("blendBeats",1),.15,4,.1,lambda v:set_("blendBeats",v)))
                    for bank in ("front","side","rear","corners"):
                        def change_bank(v, key=bank):
                            banks = dict(e.get("banks",{}))
                            if v=="auto":
                                banks.pop(key,None)
                            else:
                                banks[key]=v
                            set_("banks",banks)
                        modes = ["cage"] if bank=="corners" else options
                        form.addRow(bank.title(), combo(["auto","base",*modes],e.get("banks",{}).get(bank,"auto"),change_bank))
        form.addRow("Start", TimeEdit(e["t"], lambda v: set_("t", v)))
        if "dur" in e:
            form.addRow("End", TimeEdit(e["t"] + e["dur"], lambda v: set_("dur", max(50, v - e["t"]))))
            form.addRow("Duration (s)", spin(e["dur"] / 1000, 0.05, 240, 0.05, lambda v: set_("dur", int(v * 1000)), 3))
        if e["type"] in ("fade", "set_color", "set_intensity"):
            form.addRow("Transition (s, 0 is instant)", spin(e.get("dur", 0) / 1000, 0, 30, 0.1, lambda v: self.edit(
                lambda x: x.update(type="fade", dur=int(v * 1000)) if v > 0 else (x["type"] == "fade" and x.__setitem__("dur", 50))), 3))
        if "intensity" in e or e["type"] in ("fade", "pattern", "pulse", "flash"):
            form.addRow("Intensity (%)", spin(e.get("intensity", 1) * 100, 0, 100, 5, lambda v: set_("intensity", v / 100), 0))
        if "groups" in e and e["type"] not in ("strobe", "effect", "set_intensity"):
            form.addRow("Colour", ColorButton(e.get("color"), lambda c: set_("color", c), "section colour"))
        if e["type"] in design.TINTED:  # confetti, fire, strobes and the mirror ball may wear a colour of their own
            paper = e["type"] == "confetti"
            label = "Paper colour" if paper else next(text for text, kinds in design.TINTS.values() if e["type"] in kinds)
            safe = design.safe_flash if "strobe" in e["type"] else lambda c: c
            form.addRow(label, ColorButton(e.get("color"), lambda c: set_("color", safe(c)), "many colours" if paper else "usual colour"))
            if e.get("color"):
                many = QPushButton("Many colours" if paper else "Usual colour")
                many.clicked.connect(lambda: self.edit(lambda x: x.pop("color", None)))
                form.addRow("", many)
        if e["type"] == "pattern":
            form.addRow("Pattern and direction", combo(design.PATTERNS, e["pattern"], lambda v: set_("pattern", v)))
            if "times" in e:
                b = QPushButton("Use a fixed delay instead of the music")
                b.clicked.connect(lambda: self.edit(lambda x: (x.pop("times", None), x.__setitem__("step", 500))))
                form.addRow(f"Steps on {len(e['times'])} musical hits", b)
            else:
                form.addRow("Delay between steps (s)", spin(e["step"] / 1000, 0.05, 8, 0.05, lambda v: set_("step", int(v * 1000)), 3))
                form.addRow("Repetitions", spin(round(e["dur"] / e["step"]), 1, 4000, 1, lambda v: set_("dur", min(240000, int(v) * e["step"])), 0))
            form.addRow("Each light stays on (s)", spin(e["hold"] / 1000, 0.05, 8, 0.05, lambda v: set_("hold", int(v * 1000)), 3))
            maximum = design.FIXTURES.get((e.get("groups") or [""])[0])
            if maximum:
                edit = QLineEdit(",".join(map(str, e.get("fixtures", []))))
                edit.setPlaceholderText(f"all, or e.g. 1-4,7 of {maximum}, left to right")
                edit.editingFinished.connect(lambda: parse_list(edit.text(), maximum) != e.get("fixtures", []) and self.edit(
                    lambda x: x.__setitem__("fixtures", parse_list(edit.text(), maximum)) if parse_list(edit.text(), maximum) else x.pop("fixtures", None)))
                form.addRow("Single lights", edit)
        if e["type"] == "movement":
            form.addRow("Path", combo(design.MOVES, e["pattern"], lambda v: set_("pattern", v)))
            form.addRow("Speed", spin(e["speed"], 0.25, 3, 0.05, lambda v: set_("speed", v)))
            form.addRow("Size", spin(e["range"], 0.25, 2, 0.05, lambda v: set_("range", v)))
        if e["type"] == "effect":
            form.addRow("Effect", combo(design.EFFECTS, e["effect"], lambda v: set_("effect", v)))
            form.addRow("Speed", spin(e.get("speed", 1), 0.25, 3, 0.05, lambda v: set_("speed", v)))
        if e["type"] in ("strobe", "screen_strobe"):
            form.addRow("Flashes per second", spin(e["rate"], 1, 3, 0.5, lambda v: set_("rate", v), 1))
        if e["type"] == "lasers":
            names = {"one": "One colour", "rainbow": "Rainbow", "palette": "Palette colours"}
            now = "rainbow" if e.get("colors") == "rainbow" else "palette" if e.get("colors") else "one"

            def colours(name):
                value = {"rainbow": "rainbow", "palette": design.palette(self.settings)[:4]}.get(name)
                self.edit(lambda x: x.__setitem__("colors", value) if value else x.pop("colors", None))

            box = combo(list(names.values()), names[now], lambda text: colours(next(k for k, v in names.items() if v == text)))
            form.addRow("Beam colours", box)
        for kind, choices in (("flame_burst", design.FLAMES), ("lasers", design.LASER_MODES), ("fan_speed", design.FANS), ("fire", design.FIRES)):
            if e["type"] == kind:
                form.addRow("Setting", combo(choices, e["value"], lambda v: set_("value", v)))
        if e["type"] == "smoke":
            form.addRow("Smoke (0-4)", spin(e["value"], 0, 4, 1, lambda v: set_("value", int(v)), 0))
        if e["type"] == "fog":
            form.addRow("Floor fog (0-1)", spin(e["value"], 0, 1, 0.1, lambda v: set_("value", v)))
        if e["type"] == "mirrorball":
            form.addRow("Mirror ball (0 retracts)", spin(e["value"], 0, 1, 0.1, lambda v: set_("value", v)))
        if "groups" in e:
            box = QGroupBox("Fixture groups")
            layout = QVBoxLayout(box)
            for g in design.GROUPS:
                check = QCheckBox(design.LABELS[g])
                check.setChecked(g in e["groups"])
                check.toggled.connect(lambda on, g=g: self.edit(lambda x: x.__setitem__("groups", [q for q in x["groups"] if q not in (g, "ALL")] + ([g] if on else []))))
                layout.addWidget(check)
            page.addWidget(box)
        state = "Suggestion: not in the show until you keep it." if e.get("suggested") else \
            "Disabled." if e.get("off") else "Your edit. Rebuilding keeps it." if e.get("manual") else "Made by the generator."
        page.addWidget(QLabel(state))
        page.addStretch()

    # ---------- sections ----------
    def map_changed(self):
        m = self.map
        if not m:
            return
        self.show_chorus_info()
        self.build_palette_page()
        self.suggestions.refresh()
        t = m["tempo"]
        self.bpm_box.blockSignals(True), self.bpm_box.setValue(t["bpm"]), self.bpm_box.blockSignals(False)
        table = self.sections_table
        table.setRowCount(len(m["sections"]))
        for i, s in enumerate(m["sections"]):
            name = QLineEdit(s["name"])
            name.editingFinished.connect(lambda i=i, w=name: self.rename_section(i, w.text()))
            kind = QComboBox()
            kind.addItems(structure.TYPES)
            kind.setCurrentText(s["type"])
            kind.textActivated.connect(lambda v, i=i: self.set_section_type(i, v))
            table.setCellWidget(i, 0, name), table.setCellWidget(i, 1, kind)
            table.setCellWidget(i, 2, TimeEdit(s["start"], lambda v, i=i: self.set_boundary(i, v)))
            table.setCellWidget(i, 3, TimeEdit(s["end"], lambda v, i=i: self.set_boundary(i + 1, v)))
            table.setItem(i, 4, QTableWidgetItem("yours" if s["user"] else f"{int(s['confidence'] * 100)}%"))
            colors = QWidget()
            row = QHBoxLayout(colors)
            row.setContentsMargins(0, 0, 0, 0)
            own = QComboBox()
            auto = design.part_palette_name(design.PART_OF.get(s["type"], "verse"), self.settings)
            fill_palettes(own, self.settings, [("", f"Auto: {auto}")])
            own.setCurrentIndex(max(0, own.findData(s.get("palette", ""))))
            own.activated.connect(lambda _n, i=i, w=own: self.set_section_palette(i, w.currentData()))
            table.setCellWidget(i, 5, own)
            current = design.section_colors(s, self.settings)
            for k, c in enumerate(current):
                b = ColorButton(c, lambda v, i=i, k=k: self.set_section_color(i, k, v))
                b.setText("")
                b.setFixedWidth(26)
                row.addWidget(b)
            table.setCellWidget(i, 6, colors)
            lasers = QWidget()
            line = QHBoxLayout(lasers)
            line.setContentsMargins(0, 0, 0, 0)
            beams = QComboBox()
            beams.setToolTip("Colours of the laser beams in this part")
            for key, text in design.SECTION_LASERS.items():
                beams.addItem(text, key)
            beams.setCurrentIndex(max(0, beams.findData(s.get("lasers", ""))))
            beams.activated.connect(lambda _n, i=i, w=beams: self.set_section_lasers(i, w.currentData()))
            line.addWidget(beams)
            line.addStretch()
            table.setCellWidget(i, 7, lasers)
            table.setItem(i, 8, QTableWidgetItem(f"{s['character']} · {', '.join(s['elements'])}"))
        self.show_beams()
        counts = {}
        for h in m["drums"]:
            counts[h["type"]] = counts.get(h["type"], 0) + 1
        self.map_text.setPlainText("\n".join([
            f"Track: {m['track']['name']}  ({fmt(m['track']['duration_ms'])})",
            f"Tempo: {t['bpm']} BPM, confidence {t['confidence']}, {'variable' if t['variable'] else 'steady'} (half {t['half']}, double {t['double']})",
            f"Bars of {t['beats_per_bar']}, rhythm {t['feel']}, syncopation {t['syncopation']}",
            f"Key estimate: {m['harmony']['key']} (confidence {m['harmony']['key_confidence']})",
            f"Probable percussion: {', '.join(f'{v} {k.replace(chr(95), chr(32))}' for k, v in sorted(counts.items()))}",
            f"Vocal regions: {len(m['vocals'])}" + ("" if m["analysis"]["separated_stems"] else " (needs stem separation)"),
            f"Bass: {sum(e['type'] == 'dropout' for e in m['bass']['events'])} dropouts, {sum(e['type'] == 'return' for e in m['bass']['events'])} returns, "
            f"{sum(e['type'] == 'note_change' for e in m['bass']['events'])} note changes",
            f"Models ({m['analysis']['mode']} mode): {', '.join(m['analysis']['models']) or 'none'}",
            f"Chords (estimate): {' '.join(c['chord'] for c in m['harmony'].get('chords', [])[:24])}",
            "",
            "Arrangement:",
            *[f"  {fmt(a['start'])[3:8]}-{fmt(a['end'])[3:8]}  {', '.join(LANE_NAMES[n] for n in a['playing']) or 'nothing recognised'}" for a in m.get("arrangement", [])],
        ]))
        self.uncertain.clear()
        self.grid_flags = list(timing.review(m))
        for t_ms in self.grid_flags[:50]:
            self.uncertain.addItem(f"{fmt(t_ms)}   Check beat spacing")
            self.uncertain.item(self.uncertain.count()-1).setData(Qt.ItemDataRole.UserRole,t_ms)
        self.map_text.append(f"Grid: {len(t['filtered_ms']) if 'filtered_ms' in t else 0} double detections filtered. "
                             f"{len(self.grid_flags)} intervals to review (amber markers).")
        low = self.settings["high_confidence"]
        doubtful = [(s["start"], f"section '{s['name']}'", s["confidence"]) for s in m["sections"] if not s["user"] and s["confidence"] < low]
        doubtful += [(v["start"], "vocal", v["confidence"]) for v in m["vocals"] if v["confidence"] < low]
        doubtful += [(h["t"], h["type"].replace("_", " "), h["confidence"]) for h in m["drums"] if h["confidence"] < self.settings["low_confidence"]]
        for t_ms, what, conf in sorted(doubtful)[:300]:
            self.uncertain.addItem(f"{fmt(t_ms)}   {what}   {int(conf * 100)}%")
            self.uncertain.item(self.uncertain.count() - 1).setData(Qt.ItemDataRole.UserRole, t_ms)
        self.timeline.update()

    def show_beams(self):
        """What colours the lasers really have in every part, next to the choice."""
        for i, s in enumerate(self.map["sections"]):
            cell = self.sections_table.cellWidget(i, 7)
            if cell is None:
                continue
            if cell.layout().count() == 3:
                cell.layout().takeAt(1).widget().deleteLater()
            look = design.laser_look(self.events, s)
            cell.layout().insertWidget(1, chip(look) if look else QLabel("no lasers" if look is None else ""))

    def sections_changed(self):
        for n, s in enumerate(self.map["sections"]):
            s["id"] = s.get("id") or n + 100
        self.auto_rebuild()
        self.map_changed()

    def rename_section(self, i, name):
        s = self.map["sections"][i]
        if name.strip() and name != s["name"]:
            self.snapshot()
            s["name"], s["user"] = name.strip()[:16], True
            self.changed()

    def set_section_type(self, i, kind):
        self.snapshot()
        s = self.map["sections"][i]
        if s["name"] == s["type"]:
            s["name"] = kind
        s["type"], s["user"], s["character"] = kind, True, structure.CHARACTER[kind]
        self.sections_changed()

    def set_boundary(self, i, ms):
        sections = self.map["sections"]
        if not 0 < i < len(sections):
            return self.map_changed()
        self.snapshot()
        value = min(max(ms, sections[i - 1]["start"] + 100), sections[i]["end"] - 100)
        sections[i - 1]["end"] = sections[i]["start"] = value
        sections[i - 1]["user"] = sections[i]["user"] = True
        self.sections_changed()

    def set_section_palette(self, i, name):
        self.snapshot()
        s = self.map["sections"][i]
        s.pop("colors", None)
        if name:
            s["palette"] = name
        else:
            s.pop("palette", None)
        self.sections_changed()

    def set_section_lasers(self, i, mode):
        self.snapshot()
        s = self.map["sections"][i]
        if mode:
            s["lasers"] = mode
            design.repaint_lasers(self.events, s, self.settings)
        else:
            s.pop("lasers", None)
        self.sections_changed()

    def set_section_color(self, i, k, color):
        self.snapshot()
        s = self.map["sections"][i]
        colors = list(design.section_colors(s, self.settings))
        colors[k] = color
        s["colors"] = colors
        self.sections_changed()

    def _rows(self):
        rows = sorted({i.row() for i in self.sections_table.selectedIndexes()})
        if rows or not self.map:
            return rows
        t = self.player.position_ms()
        return [i for i, s in enumerate(self.map["sections"]) if s["start"] <= t < s["end"]]

    def _new_id(self):
        return 1 + max(s["id"] for s in self.map["sections"])

    def split_section(self):
        if not self.map:
            return
        t = self.timeline.snapped(self.player.position_ms())
        for i, s in enumerate(self.map["sections"]):
            if s["start"] + 200 < t < s["end"] - 200:
                self.snapshot()
                new = {**copy.deepcopy(s), "id": self._new_id(), "start": t, "user": True}
                s["end"], s["user"] = t, True
                self.map["sections"].insert(i + 1, new)
                return self.sections_changed()

    def merge_section(self):
        rows = self._rows()
        if rows and rows[0] + 1 < len(self.map["sections"]):
            self.snapshot()
            s = self.map["sections"]
            s[rows[0]]["end"], s[rows[0]]["user"] = s[rows[0] + 1]["end"], True
            del s[rows[0] + 1]
            self.sections_changed()

    def delete_section(self):
        rows = self._rows()
        if rows and len(self.map["sections"]) > 1:
            self.snapshot()
            s, i = self.map["sections"], rows[0]
            if i:
                s[i - 1]["end"], s[i - 1]["user"] = s[i]["end"], True
            else:
                s[1]["start"], s[1]["user"] = 0, True
            del s[i]
            self.sections_changed()

    def duplicate_section(self):
        """Put a copy of this section's lights onto the section that follows it."""
        rows = self._rows()
        if not rows or rows[0] + 1 >= len(self.map["sections"]):
            return
        self.snapshot()
        source, target = self.map["sections"][rows[0]], self.map["sections"][rows[0] + 1]
        mine = [e for e in self.events if source["start"] <= e["t"] < source["end"]]
        self.removed |= {signature(e) for e in self.events if target["start"] <= e["t"] < target["end"]}
        self.events = [e for e in self.events if not target["start"] <= e["t"] < target["end"]]
        for e in mine:
            t = target["start"] + e["t"] - source["start"]
            if t < target["end"]:
                self._new({**e, "t": t, "section": target["id"]})
        target.update(type=source["type"], colors=source.get("colors"), user=True, name=source["name"])
        if source.get("palette"):
            target["palette"] = source["palette"]
        if source.get("lasers"):
            target["lasers"] = source["lasers"]
        self.changed(), self.map_changed()

    def regenerate_sections(self):
        rows = self._rows()
        if not rows:
            return
        self.snapshot()
        ids = {self.map["sections"][i]["id"] for i in rows}
        inside = [(self.map["sections"][i]["start"], self.map["sections"][i]["end"]) for i in rows]
        hit = lambda e: any(a <= e["t"] < b for a, b in inside)
        self.removed = {r for r in self.removed if not any(a <= int(r.split("|")[1]) < b for a, b in inside)}
        self.events = [e for e in self.events if not hit(e)]
        self.rebuild(only=ids)
        self.changed()

    # ---------- transport ----------
    def copy_studio(self):
        QApplication.clipboard().setText(studio.COMMAND)
        self.statusBar().showMessage("Copied. Paste once in the Studio Server Command Bar during Play.", 12000)

    def set_studio(self, on):
        self.player.studio_origin = None
        self.player.stop()
        self.studio_clock.close()
        self.offset.setEnabled(on)
        self.sync_status.setText("Waiting for Studio" if on else "Offline")
        for control in self.transport:
            control.setEnabled(not on)
        if on:
            self.saved_speed = self.player.speed
            self.player.speed = 1.0
            self.player.loop = None
            self.player.prepare_studio()
        else:
            self.player.close()
            self.player.silent = False
            self.player.speed = self.saved_speed
            self.player.loop = self.loop
        self.timeline.update()
        self.stage.update()

    def follow_studio(self):
        message = self.studio_clock.read()
        status, playing, ms = studio.target(message, self.map["track"], self.offset.value(), time.time())
        p = self.player
        if playing:
            origin = time.monotonic() - ms/1000
            if p.studio_origin is None or abs(origin-p.studio_origin) > .002:
                p.studio_origin = origin
                p.pos = ms*p.sr/1000
            p.play()
            if p.silent:
                status = "No audio device"
        elif p.playing or p.studio_origin is not None or p.position_ms() != int(ms):
            p.pause()
            p.studio_origin = None
            p.seek(ms)
            self.timeline.update()
            self.stage.update()
        self.sync_status.setText(status)

    def set_volume(self, percent):
        self.player.volume = percent / 100
        self.volume.setToolTip(f"Volume: {percent}%. Only what you hear here; the preset does not change.")
        QSettings("Baltyk Group", "Cooker Room Song Analyzer").setValue("volume", percent)

    def toggle(self):
        if self.studio_test.isChecked():
            return
        self.player.pause() if self.player.playing else self.player.play()

    def stop(self):
        self.player.stop()
        self.timeline.update(), self.stage.update()

    def restart(self):
        self.player.stop()
        self.player.play()

    def seek(self, ms):
        if self.studio_test.isChecked():
            return
        self.player.seek(ms)
        self.timeline.update(), self.stage.update()

    def set_loop(self, on):
        self.loop = None
        if on and self.map:
            chosen = self.chosen()
            if chosen:
                self.loop = (min(e["t"] for e in chosen), max(e["t"] + max(e.get("dur", 0), 2000) for e in chosen))
            else:
                t = self.player.position_ms()
                self.loop = next(((s["start"], s["end"]) for s in self.map["sections"] if s["start"] <= t < s["end"]), None)
        self.player.loop = self.loop
        self.timeline.update()

    def _tick(self):
        if self.studio_test.isChecked() and self.map:
            self.follow_studio()
        t = self.player.position_ms()
        self.clock.setText(fmt(t))
        if self.map:
            bpm = 60000 / timing.period(self.map, t)
            section = next((s["type"] for s in self.map["sections"] if s["start"] <= t < s["end"]), "end")
            pinned = self.compare.isChecked()
            self.compare.setText("View edit" if pinned else "View A")
            import bisect
            grid=self.map["beats_ms"]
            downs=self.map["downbeats_ms"]
            first=bisect.bisect_left(grid,downs[0]) if downs else 0
            k=bisect.bisect_right(grid,t)-1
            meter=self.map["tempo"].get("beats_per_bar",4)
            cue=next((x for x in reversed(self.reference[0] if pinned else self.preview_events())
                      if x["time"]<=t/1000 and x["type"] in ("reset","lasers")),{})
            figure=cue.get("stage",cue.get("value","off"))
            pos=(k-first)%meter+1 if k>=0 else "–"
            self.live.setText(f"{'A' if pinned else 'LIVE'}  {bpm:.1f} BPM · {pos}/{meter} · {section.upper()} · {figure}")
        if self.player.playing:
            tl = self.timeline
            if t > tl.start + tl.span * 0.92 or t < tl.start:
                tl.set_view(t - tl.span * 0.1, tl.span)
            tl.update()
            self.stage.update()
        elif self._preview is None:
            self.stage.update()

    def _sync_scroll(self):
        tl = self.timeline
        self.scroll.blockSignals(True)
        self.scroll.setRange(0, max(0, int(tl.duration() - tl.span)))
        self.scroll.setPageStep(int(tl.span))
        self.scroll.setValue(int(tl.start))
        self.scroll.blockSignals(False)

    # ---------- files ----------
    def project_data(self):
        return {"format": "COOKER_PROJECT", "version": 1, "audio": self.audio_path, "map": self.map, "events": self.events,
                "removed": sorted(self.removed), "settings": self.settings, "corrections": self.corrections}

    def save_project(self):
        if not self.map:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save project", self.map["track"]["name"] + ".cooker.json", "Cooker project (*.json)")
        if path:
            Path(path).write_text(json.dumps(self.project_data()), encoding="utf-8")
            self.dirty = False
            self._title()
            self.statusBar().showMessage("Project saved.", 8000)

    def open_project(self):
        if self.busy() or not self.confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Open project", "", "Cooker project (*.json)")
        if not path:
            return
        try:
            project = json.loads(Path(path).read_text(encoding="utf-8"))
            assert project["format"] == "COOKER_PROJECT"
        except Exception:
            return QMessageBox.warning(self, "Project", "This is not a Cooker project file.")
        audio = project["audio"]
        if not Path(audio).exists():
            audio, _ = QFileDialog.getOpenFileName(self, f"Locate {Path(audio).name}", "", "Audio (*.mp3 *.wav *.flac *.ogg)")
        if audio:
            self.analyse(audio, project)

    def import_preset(self):
        if not self.map:
            return self.statusBar().showMessage("Open the track first, then import its preset.")
        path, _ = QFileDialog.getOpenFileName(self, "Import preset", "", "Preset (*.json *.txt)")
        if path:
            self.load_preset(Path(path).read_text(encoding="utf-8"))

    def load_preset(self, text):
        try:
            imported, events = preset.import_preset(text)
            beats = imported.get("track", {}).get("beatSeconds", [])
            if beats and (not isinstance(beats,list) or not 2 <= len(beats) <= 4000 or
                          any(not 0 <= t <= self.map["track"]["duration_ms"]/1000 for t in beats)
                          or any(b-a < .15 for a,b in zip(beats,beats[1:]))):
                raise ValueError("Check beatSeconds and the length of the loaded audio.")
        except Exception as error:
            return QMessageBox.warning(self, "Import", str(error))
        self.snapshot()
        self.settings["import_beats"] = beats
        self.events = []
        for e in events:
            self._new(e)
        self.settings["mode"] = "manual"
        self.sync_combos()
        self.changed()
        self.statusBar().showMessage(f"Imported {len(events)} events. Manual assisted mode keeps them as they are.")

    def export_report(self):
        data = preset.export(self.map, self.events, self.settings)
        errors, warnings = preset.validate(data, self.settings)
        suggested = sum(bool(e.get("suggested")) for e in self.events)
        lines = [f"{len(data['events'])} events, {len(preset.dumps(data)) // 1000} KB, format version {data['version']}"]
        lines += [f"ERROR: {x}" for x in errors] + [f"Warning: {x}" for x in warnings]
        if suggested:
            lines.append(f"{suggested} suggestions are not kept and will not be exported.")
        if not errors and not warnings:
            lines.append("No problems found.")
        if any(e["type"] in ("strobe", "flash") for e in data["events"]):
            lines.append("This show flashes. Warn visitors about photosensitivity before they see it.")
        return data, errors, "\n".join(lines)

    def export_preset(self):
        if not self.map:
            return
        data, errors, report = self.export_report()
        dialog = QDialog(self)
        dialog.setWindowTitle("Validation report")
        dialog.resize(620, 360)
        layout = QVBoxLayout(dialog)
        layout.addWidget(QTextEdit(report, readOnly=True))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        if not errors:
            copy_button = buttons.addButton("Copy for the game", QDialogButtonBox.ButtonRole.AcceptRole)
            copy_button.clicked.connect(lambda: (QApplication.clipboard().setText(preset.dumps(data)), self.statusBar().showMessage("Copied. Paste it into Control → Music sync."), dialog.accept()))
            save = buttons.addButton("Save to file", QDialogButtonBox.ButtonRole.ActionRole)

            def write():
                path, _ = QFileDialog.getSaveFileName(dialog, "Save preset", self.map["track"]["name"] + ".preset.txt", "Preset (*.txt *.json)")
                if path:
                    Path(path).write_text(preset.dumps(data), encoding="utf-8")
                    dialog.accept()
            save.clicked.connect(write)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.exec()

    def export_map(self):
        if not self.map:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export Musical Map", self.map["track"]["name"] + ".map.json", "JSON (*.json)")
        if path:
            pipeline.save_map(self.map, path)

    def compare_map(self):
        if not self.map:
            return
        path, _ = QFileDialog.getOpenFileName(self, "Compare with another Musical Map", "", "JSON (*.json)")
        if not path:
            return
        try:
            other = pipeline.load_map(path)
        except Exception as error:
            return QMessageBox.warning(self, "Compare", str(error))
        lines = ["", f"--- compared with {Path(path).name} ---"]
        for label, fn in (("BPM", lambda m: m["tempo"]["bpm"]), ("Models", lambda m: ", ".join(m["analysis"]["models"]) or "none"),
                          ("Kicks", lambda m: sum(h["type"] == "kick" for h in m["drums"])), ("Vocal regions", lambda m: len(m["vocals"])),
                          ("Sections", lambda m: " ".join(f"{s['start'] // 1000}:{s['type']}" for s in m["sections"]))):
            lines.append(f"{label}\n  this:  {fn(self.map)}\n  other: {fn(other)}")
        self.map_text.append("\n".join(lines))

    def closeEvent(self, event):
        if not self.confirm_discard():
            event.ignore()
            return
        self.cancel()
        if self.worker:
            self.worker.wait(20000)
        self.studio_clock.close()
        self.player.close()
        super().closeEvent(event)


def with_busy(window, message, work):
    """Short jobs on the interface thread: show a wait cursor and say what is happening."""
    window.statusBar().showMessage(message)
    QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
    QApplication.processEvents()
    try:
        work()
    finally:
        QApplication.restoreOverrideCursor()
    window.statusBar().showMessage("Done.", 4000)


def main():
    app = QApplication.instance() or QApplication(sys.argv)
    if sys.platform == "win32":  # otherwise the taskbar shows the Python icon
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("BaltykGroup.CookerAnalyzer")
    load_fonts()
    app.setStyleSheet(STYLE)
    app.setDesktopFileName("cooker-analyzer")
    app.setWindowIcon(app_icon())
    window = Window()
    window.showMaximized()  # the timeline and its scroll bar need the whole screen
    if len(sys.argv) > 1 and Path(sys.argv[1]).exists():
        window.analyse(sys.argv[1])
    elif getattr(sys, "frozen", False) and window.missing_models():
        QTimer.singleShot(300, window.offer_models)  # a downloaded program has no setup script to run
    elif not tutorial_seen():
        QTimer.singleShot(400, lambda: window.show_tutorial(offer=True))
    sys.exit(app.exec())
