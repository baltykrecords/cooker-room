"""The card over the editor: welcome, progress, finished and failed. One place that always says what is going on."""
import time

from PySide6.QtCore import QEvent, Qt, QTimer, Signal
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QProgressBar, QPushButton, QVBoxLayout, QWidget

from ..editing import STEPS, Progress, duration_words
from . import logo

class Overlay(QWidget):
    cancel = Signal()
    open_requested = Signal()
    action = Signal(str)

    def __init__(self, window, target):
        super().__init__(window)  # a child of the window, laid over the editor area (a splitter would adopt it)
        self.target = target
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setObjectName("overlay")
        self.setStyleSheet("#overlay { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(0,0,0,235), stop:0.6 rgba(0,0,0,235), stop:1 rgba(84,25,0,235)); }"
                           "#card { background:#000000; border:1px solid #ff4d00; border-radius:20px; }"
                           "#card QLabel { background:transparent; font-size:13px; }"
                           "#card QLabel#title { font-family:Michroma; font-size:17px; color:#ff4d00; }"
                           "#card QPushButton { padding:10px 18px; border-radius:18px; font-size:12px; }"
                           "#card QProgressBar { min-height:22px; font-size:12px; border-radius:4px; }")
        outer = QVBoxLayout(self)
        outer.addStretch()
        row = QHBoxLayout()
        row.addStretch()
        self.card = QFrame()
        self.card.setObjectName("card")
        self.card.setFixedWidth(560)
        row.addWidget(self.card)
        row.addStretch()
        outer.addLayout(row)
        outer.addStretch()
        lay = QVBoxLayout(self.card)
        lay.setContentsMargins(28, 24, 28, 24)
        lay.setSpacing(10)
        self.title, self.body, self.steps, self.detail = QLabel(), QLabel(), QLabel(), QLabel()
        self.title.setObjectName("title")
        for w in (self.title, self.body, self.steps, self.detail):
            w.setWordWrap(True)
        self.steps.setTextFormat(Qt.TextFormat.RichText)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setAccessibleName("Analysis progress")
        self.wave = QLabel()
        self.wave.setPixmap(logo.wave_pixmap(300, 84))
        self.wave.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.wave.setAccessibleName("Cooker Room")
        for w in (self.wave, self.title, self.body, self.steps, self.bar, self.detail):
            lay.addWidget(w)
        self.buttons = QGridLayout()
        lay.addLayout(self.buttons)
        self.progress, self.started, self.state = Progress(), 0.0, "hidden"
        self.timer = QTimer(self, interval=250, timeout=self._tick)  # the clock keeps moving even when a step is slow
        target.installEventFilter(self)
        self.hide()

    def eventFilter(self, obj, event):
        if event.type() in (QEvent.Type.Resize, QEvent.Type.Move):
            self.setGeometry(obj.geometry())
        return False

    def _show(self, state, title, body, buttons):
        self.state = state
        self.wave.setVisible(state == "welcome")
        self.title.setText(title)
        self.body.setText(body)
        for w in (self.steps, self.bar, self.detail):
            w.setVisible(state == "working")
        while self.buttons.count():
            item = self.buttons.takeAt(0)
            if item.widget():
                item.widget().hide()
                item.widget().deleteLater()
        first = None
        per_row = 2 if len(buttons) > 2 else max(1, len(buttons))  # more than two side by side would cut their labels
        for n, (text, slot, primary) in enumerate(buttons):
            b = QPushButton(text)
            if primary:
                b.setObjectName("primary")
                b.setDefault(True)
                first = b
            b.clicked.connect(slot)
            self.buttons.addWidget(b, n // per_row, n % per_row)
        self.setGeometry(self.target.geometry())
        self.show()
        self.raise_()
        if first:
            first.setFocus()

    # ----- states -----
    def welcome(self):
        self.timer.stop()
        self._show("welcome", "Make a light show from a track",
                   "Drop an audio file anywhere in this window, or choose one.\n\n"
                   "1.  The app listens to the track on your computer. Nothing is uploaded.\n"
                   "2.  It drafts a show you can watch, listen to and change.\n"
                   "3.  You copy it into the Cooker Room control panel.\n\n"
                   "MP3, WAV, FLAC or OGG, up to 15 minutes.", [("Open a track…  (Ctrl+O)", self.open_requested.emit, True)])

    def ask(self, title, body, buttons):
        self.timer.stop()
        self._show("ask", title, body, buttons)

    def working(self, name, note=""):
        self.progress, self.started = Progress(), time.monotonic()
        self._show("working", f"Analyzing “{name}”",
                   note or "This takes a few minutes for a new track on most computers. You can switch to other windows; the taskbar will flash when it is ready.",
                   [("Cancel", self.cancel.emit, False)])
        self.timer.start()
        self._tick()

    def update_progress(self, stage, fraction):
        self.progress.update(stage, fraction)
        self._tick()

    def _tick(self):
        if self.state != "working":
            return
        p, elapsed = self.progress, time.monotonic() - self.started
        lines = []
        for i, (_key, label, _names, _share) in enumerate(STEPS):
            if i < p.step:
                lines.append(f"<span style='color:#8fd08f'>✓</span>&nbsp; {label}")
            elif i == p.step:
                lines.append(f"<b style='color:#ff4d00'>▶&nbsp; {label}…</b>")
            else:
                lines.append(f"<span style='color:#776055'>○&nbsp; {label}</span>")
        self.steps.setText("<br>".join(lines))
        self.bar.setValue(int(p.value * 1000))
        self.bar.setFormat(f"{int(p.value * 100)}%")
        left = ""
        if p.value > 0.08 and elapsed > 6:
            estimate = elapsed * (1 - p.value) / p.value
            left = "  ·  almost done" if estimate < 8 else f"  ·  about {duration_words(5 * round(estimate / 5))} left"
        self.detail.setText(f"Step {p.step + 1} of {len(STEPS)}  ·  {duration_words(elapsed)} so far{left}")

    def finished(self, title, body, buttons):
        self.timer.stop()
        self._show("done", title, body, buttons)

    def failed(self, message):
        self.timer.stop()
        self._show("failed", "The analysis did not finish", message + "\n\nNothing you had open was changed.",
                   [("Close", self.dismiss, False), ("Choose a track…", self.open_requested.emit, True)])

    def dismiss(self):
        self.timer.stop()
        self.state = "hidden"
        self.hide()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            if self.state == "working":
                self.cancel.emit()
            elif self.state in ("done", "failed"):
                self.dismiss()
