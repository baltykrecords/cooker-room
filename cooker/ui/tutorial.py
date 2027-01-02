"""A short tour for first-time users. It can be skipped, and opened again from Help and info.

Each step frames the part of the window it talks about."""
import json

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from ..pipeline import cache_dir

# title, text, the window attribute to frame (or None), the tab to open (or None)
STEPS = [
    ("What this app does",
     "You give it a song. It listens to it on this computer (nothing is uploaded), writes a light show for Cooker Room, "
     "lets you change anything, and gives you a text that you paste into the game. The game plays the lights, not the music.", None, None),
    ("1. Open a track",
     "Press <b>Open track</b>, or drop an MP3, WAV, FLAC or OGG file on the window. The first analysis of a song takes "
     "about a minute or a few; a progress card shows what is happening and you can cancel it.", "open_button", None),
    ("2. Check the parts of the song",
     "The app marks intro, verses, choruses, bridge and so on. The show depends on them, so fix a wrong one first: "
     "pick another type in the <b>Sections</b> tab, or drag its edge on the timeline.", "tabs", "Sections"),
    ("3. Watch it",
     "This is the club seen from above. Press <b>Space</b> to play or pause. Click the timeline to jump.", "stage", None),
    ("4. Choose the big moments",
     "<b>Special effects</b> lists where the app wants fire, confetti, sparks, the full-screen strobe and so on. "
     "Untick what you do not want, rainbow lasers too. Click a colour to change it, double-click a row to watch it.", "tabs", "Special effects"),
    ("5. Change the look",
     "At the top: palette, density and energy. In the tabs: <b>Design</b> (how lights move), <b>Effects</b> (which machines "
     "may be used) and <b>Colours</b>.", "tabs", "Design"),
    ("6. Fine-tune on the timeline",
     "Every block is one command for the lights. Click it to edit it in the <b>Inspector</b>, drag it to move it, "
     "or add your own with <b>Add event</b>. When blocks overlap, click again to take the next one. Your own changes are kept when the show is rebuilt. Ctrl+Z undoes.", "timeline_box", "Inspector"),
    ("7. Send it to the game",
     "Press <b>Export preset</b>, then <b>Copy for the game</b>. In the game open the Control panel → <b>Music sync</b>, "
     "paste, press Import preset, start the song yourself and press Play at the same moment.", "export_button", None),
    ("8. Save your work",
     "<b>Save project</b> keeps the show and your changes in a file. <b>Help and info</b> at the top has shortcuts, answers to "
     "common problems and what changed in each version.", "save_button", None),
    ("Before you show it to people",
     "Strobes and flashing lights can trigger seizures. The app never flashes more than 3 times a second, but that does not "
     "make them safe for everyone. Warn visitors; in game they can turn <b>Reduce Flash</b> on.", None, None),
]


def _flag():
    return cache_dir() / "ui.json"


def seen():
    try:
        return bool(json.loads(_flag().read_text(encoding="utf-8")).get("tutorial_seen"))
    except (OSError, ValueError, AttributeError):
        return False


def remember():
    try:
        _flag().write_text(json.dumps({"tutorial_seen": True}), encoding="utf-8")
    except OSError:
        pass  # it will just be offered again next time


class _Frame(QWidget):
    def __init__(self, window):
        super().__init__(window)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.target = None

    def show_around(self, target):
        self.setGeometry(self.parentWidget().rect())
        self.target = None
        if target is not None:
            self.target = QRect(target.mapTo(self.parentWidget(), QPoint(0, 0)), target.size())
        self.show()
        self.raise_()
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        if self.target is None:
            return
        p.setPen(QPen(QColor("#ff4d00"), 4))
        p.drawRoundedRect(self.target.intersected(self.rect()).adjusted(2, 2, -3, -3), 6, 6)


class Tutorial(QDialog):
    def __init__(self, window, offer=False):
        super().__init__(window)
        self.window_, self.step = window, -1 if offer else 0
        self.setWindowTitle("Tutorial")
        self.setFixedWidth(430)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 14)
        self.title, self.text, self.count = QLabel(), QLabel(), QLabel()
        self.title.setStyleSheet("font-family:Michroma; font-size:15px; color:#ff4d00;")
        self.text.setWordWrap(True)
        self.text.setMinimumHeight(110)
        self.text.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.count.setStyleSheet("color:#b59c8d;")
        layout.addWidget(self.title), layout.addWidget(self.text)
        row = QHBoxLayout()
        row.addWidget(self.count)
        row.addStretch()
        self.skip, self.back, self.next = QPushButton(), QPushButton("Back"), QPushButton()
        self.next.setObjectName("primary")
        self.next.setDefault(True)
        self.skip.clicked.connect(self.reject)
        self.back.clicked.connect(lambda: self.go(-1))
        self.next.clicked.connect(lambda: self.go(1))
        for b in (self.skip, self.back, self.next):
            row.addWidget(b)
        layout.addLayout(row)
        self.frame = _Frame(window)
        self.finished.connect(self._done)
        self._render()

    def go(self, delta):
        if self.step + delta >= len(STEPS):
            return self.accept()
        self.step = max(0, self.step + delta)
        self._render()

    def _render(self):
        if self.step < 0:
            self.title.setText("First time here?")
            self.text.setText("A one-minute tour shows what each part of the window is for and how to get a show into the game. "
                              "You can open it later from <b>Help and info</b> at the top.")
            self.count.setText("")
            self.skip.setText("Skip")
            self.next.setText("Show me")
            self.back.hide()
            self.frame.hide()
            return
        title, text, target, tab = STEPS[self.step]
        self.title.setText(title)
        self.text.setText(text)
        self.count.setText(f"{self.step + 1} of {len(STEPS)}")
        self.skip.setText("Skip tour")
        self.back.show()
        self.back.setEnabled(self.step > 0)
        self.next.setText("Finish" if self.step == len(STEPS) - 1 else "Next")
        w = self.window_
        if tab:
            for i in range(w.tabs.count()):
                if w.tabs.tabText(i) == tab:
                    w.tabs.setCurrentIndex(i)
        widget = getattr(w, target) if target else None
        w.overlay.hide()  # the welcome card would cover what is being pointed at
        self.frame.show_around(widget)
        self._place(widget)
        self.adjustSize()

    def _place(self, widget):
        """Beside the framed part, so it does not cover it."""
        w = self.window_
        area = QRect(w.mapToGlobal(QPoint(0, 0)), w.size())
        x, y = area.center().x() - 215, area.center().y() - 110
        if widget is not None:
            box = QRect(widget.mapToGlobal(QPoint(0, 0)), widget.size())
            if box.right() + 450 <= area.right():
                x, y = box.right() + 12, box.top() + 20
            elif box.left() - 450 >= area.left():
                x, y = box.left() - 442, box.top() + 20
            elif box.center().y() > area.center().y():
                y = max(area.top(), box.top() - 270)
            else:
                y = min(area.bottom() - 270, box.bottom() + 40)
        self.move(x, max(0, y))

    def _done(self, _result):
        self.frame.hide()
        self.frame.deleteLater()
        remember()
        if self.window_.map is None and not self.window_.busy():
            self.window_.overlay.welcome()
