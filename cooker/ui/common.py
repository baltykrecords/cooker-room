"""Time formatting and small widgets shared by the interface."""
import re

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QColorDialog, QLineEdit, QPushButton


def fmt(ms):
    ms = max(0, int(round(ms)))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d}.{ms % 1000:03d}"


def parse_time(text):
    """'00:01:23.450', '1:23.45' or plain seconds -> milliseconds, or None."""
    parts = str(text).strip().replace(",", ".").split(":")
    if not 1 <= len(parts) <= 3 or not all(re.fullmatch(r"\d+(\.\d*)?", p) for p in parts):
        return None
    total = 0.0
    for p in parts:
        total = total * 60 + float(p)
    return int(round(total * 1000))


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
        self.setStyleSheet(f"background:{color or '#28100d'};color:{ink};padding:4px 8px;")

    def _pick(self):
        chosen = QColorDialog.getColor(QColor(self.color or "#FF6A00"), self, "Colour", QColorDialog.ColorDialogOption.DontUseNativeDialog)
        if chosen.isValid():
            self.set_color(chosen.name().upper())
            self.on_change(self.color)


STYLE = """
QWidget { background:#120c0a; color:#f4e6d0; font-size:13px; }
QPushButton:focus, QComboBox:focus, QLineEdit:focus, QCheckBox:focus, QDoubleSpinBox:focus { border:1px solid #ffc94d; }
QToolTip { background:#2a1812; color:#f4e6d0; border:1px solid #ff9c32; padding:4px; }
QMainWindow, QToolBar { background:#090909; border:0; spacing:6px; }
QPushButton, QToolButton { background:#28100d; border:1px solid #4a2418; border-radius:4px; padding:5px 10px; }
QPushButton:hover, QToolButton:hover { border-color:#ff9c32; }
QPushButton:disabled, QToolButton:disabled { color:#776055; }
QPushButton#primary { background:#f05a24; color:#160603; font-weight:bold; }
QPushButton#primary:disabled { background:#5a2a18; color:#a08070; }
QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox, QTableWidget, QListWidget, QTextEdit { background:#1a110f; border:1px solid #4a2418; border-radius:3px; padding:3px; selection-background-color:#a83218; }
QHeaderView::section { background:#1a110f; border:0; padding:4px; color:#b59c8d; }
QTabBar::tab { background:#1a110f; padding:6px 10px; margin-right:2px; }
QTabBar::tab:selected { background:#a83218; }
QTabWidget::pane { border:1px solid #3a1f18; }
QGroupBox { border:1px solid #3a1f18; margin-top:14px; padding-top:6px; }
QGroupBox::title { subcontrol-origin:margin; left:8px; color:#ff9c32; }
QProgressBar { border:1px solid #4a2418; text-align:center; }
QProgressBar::chunk { background:#f05a24; }
QSlider::groove:horizontal { height:4px; background:#4a2418; }
QSlider::handle:horizontal { width:12px; margin:-5px 0; border-radius:6px; background:#f4e6d0; }
"""
ALIGN = Qt.AlignmentFlag
