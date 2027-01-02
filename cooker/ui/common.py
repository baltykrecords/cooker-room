"""Time formatting and small widgets shared by the interface."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFontDatabase
from PySide6.QtWidgets import QColorDialog, QLabel, QLineEdit, QPushButton

from ..editing import fmt, parse_time


class TimeEdit(QLineEdit):
    def __init__(self, ms, on_change):
        super().__init__(fmt(ms))
        self.ms, self.on_change = ms, on_change
        self.editingFinished.connect(self._done)
        self.setMinimumWidth(105)

    def _done(self):
        value = parse_time(self.text())
        if value is None:
            self.setText(fmt(self.ms))
        elif value != self.ms:
            self.ms = value
            self.on_change(value)


class ColorButton(QPushButton):
    def __init__(self, color, on_change, empty="default"):
        super().__init__()
        self.on_change, self.empty = on_change, empty
        self.set_color(color)
        self.clicked.connect(self._pick)

    def set_color(self, color):
        self.color = color
        self.setText(color or self.empty)
        ink = "#000" if color and QColor(color).lightness() > 120 else "#f4e6d0"
        self.setStyleSheet(f"background:{color or '#120806'};color:{ink};border-radius:11px;padding:4px 10px;")

    def _pick(self):
        chosen = QColorDialog.getColor(QColor(self.color or "#FF6A00"), self, "Colour", QColorDialog.ColorDialogOption.DontUseNativeDialog)
        if chosen.isValid():
            self.set_color(chosen.name().upper())
            self.on_change(self.color)


RAINBOW = ["#ff3030", "#ffb000", "#ffee30", "#30e060", "#30c8ff", "#5060ff", "#d050ff"]


def paint(look):
    """A style sheet background for one colour, several, "multi" or "rainbow"."""
    many = RAINBOW if look == "rainbow" else ["#ff3b6b", "#ffe838", "#3df58a", "#4f7bff", "#b45cff"] if look == "multi" else look if isinstance(look, list) else None
    if not many:
        return look
    last = max(1, len(many) - 1)
    return "qlineargradient(x1:0,y1:0,x2:1,y2:0," + ",".join(f"stop:{i / last:.3f} {c}" for i, c in enumerate(many)) + ")"


def chip(look):
    label = QLabel()
    label.setFixedSize(46, 16)
    label.setStyleSheet(f"background:{paint(look)};border:1px solid #5a2008;border-radius:7px;")
    return label


def load_fonts():
    """Michroma, the lettering of the club's intro screen (SIL Open Font License, see cooker/ui/fonts)."""
    for path in (Path(__file__).parent / "fonts").glob("*.ttf"):
        QFontDatabase.addApplicationFont(str(path))


# the look of the club's intro screen: black, one glowing orange, round buttons, Michroma lettering
STYLE = """
QWidget { background:#000000; color:#f4e6d0; font-size:13px; }
QPushButton:focus, QComboBox:focus, QLineEdit:focus, QCheckBox:focus, QDoubleSpinBox:focus { border:1px solid #ffb27a; }
QToolTip { background:#120806; color:#f4e6d0; border:1px solid #ff4d00; padding:4px; }
QMainWindow, QToolBar { background:#000000; border:0; spacing:6px; }
QPushButton, QToolButton { background:#120806; border:1px solid #7a2a08; border-radius:13px; padding:5px 12px; font-family:Michroma; font-size:11px; }
QPushButton:hover, QToolButton:hover { border-color:#ff4d00; }
QPushButton:pressed, QToolButton:pressed, QPushButton:checked { background:#ff4d00; color:#140400; }
QPushButton:disabled, QToolButton:disabled { color:#776055; border-color:#33150a; }
QPushButton#primary { background:#ff4d00; color:#140400; border-color:#ff4d00; }
QPushButton#primary:hover { background:#ff7a32; }
QPushButton#primary:disabled { background:#4a1a06; color:#a08070; border-color:#4a1a06; }
QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QTableWidget, QListWidget, QTextEdit { background:#120806; border:1px solid #5a2008; border-radius:7px; padding:3px 6px; selection-background-color:#ff4d00; selection-color:#140400; }
QComboBox QAbstractItemView { background:#120806; border:1px solid #ff4d00; selection-background-color:#ff4d00; selection-color:#140400; }
QHeaderView::section { background:#120806; border:0; padding:4px; color:#b59c8d; }
QTabBar::tab { background:#120806; border:1px solid #5a2008; border-radius:12px; padding:5px 8px; margin:1px; font-family:Michroma; font-size:9px; }
QTabBar::tab:selected { background:#ff4d00; border-color:#ff4d00; color:#140400; }
QTabWidget::pane { border:1px solid #5a2008; border-radius:12px; }
QGroupBox { border:1px solid #5a2008; border-radius:12px; margin-top:16px; padding-top:8px; }
QGroupBox::title { subcontrol-origin:margin; left:12px; color:#ff4d00; }
QProgressBar { border:1px solid #7a2a08; border-radius:8px; text-align:center; }
QProgressBar::chunk { background:#ff4d00; border-radius:7px; }
QCheckBox { spacing:6px; }
QCheckBox::indicator, QTableWidget::indicator, QListWidget::indicator { width:12px; height:12px; border:1px solid #b04a1a; border-radius:4px; background:#120806; }
QCheckBox::indicator:hover { border-color:#ffb27a; }
QCheckBox::indicator:checked, QTableWidget::indicator:checked, QListWidget::indicator:checked { background:#ff4d00; border-color:#ff4d00; }
QCheckBox::indicator:disabled { border-color:#33150a; }
QCheckBox::indicator:checked:disabled { background:#4a1a06; }
QScrollBar:vertical { background:#000000; width:12px; margin:0; }
QScrollBar:horizontal { background:#000000; height:12px; margin:0; }
QScrollBar::handle { background:#5a2008; border-radius:4px; margin:2px; }
QScrollBar::handle:vertical { min-height:28px; }
QScrollBar::handle:horizontal { min-width:28px; }
QScrollBar::handle:hover { background:#ff4d00; }
QScrollBar::add-line, QScrollBar::sub-line { width:0; height:0; }
QScrollBar::add-page, QScrollBar::sub-page { background:#000000; }
QSlider::groove:horizontal { height:4px; border-radius:2px; background:#4a1a06; }
QSlider::sub-page:horizontal { height:4px; border-radius:2px; background:#ff4d00; }
QSlider::handle:horizontal { width:14px; margin:-5px 0; border-radius:7px; background:#f4e6d0; }
"""
ALIGN = Qt.AlignmentFlag
