"""Show-quality view: which fixture groups are lit over time, and how full the room is."""
from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

from ..design import LABELS

LEFT = 96


class Activation(QWidget):
    seek = Signal(int)

    def __init__(self, title=""):
        super().__init__()
        self.data, self.sections, self.title = None, [], title
        self.setMinimumHeight(300)

    def show_data(self, timeline, sections):
        self.data, self.sections = timeline, sections
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#000000"))
        if not self.data or not self.data["t"]:
            return
        groups = self.data["groups"]
        count = len(self.data["t"])
        w, row = self.width() - LEFT, max(8, (self.height() - 90) / len(groups))
        font = p.font()
        font.setPixelSize(10)
        p.setFont(font)
        columns = max(1, min(count, int(w)))
        for n, (name, values) in enumerate(groups.items()):
            y = 16 + n * row
            p.setPen(QColor("#b59c8d"))
            p.drawText(4, int(y + row - 2), LABELS[name])
            for c in range(columns):
                a, b = c * count // columns, max(c * count // columns + 1, (c + 1) * count // columns)
                v = sum(values[a:b]) / (b - a)
                p.fillRect(QRectF(LEFT + c * w / columns, y, w / columns + 0.6, row - 1), QColor(255, 122, 20, int(255 * min(1, v))))
        base = self.height() - 6
        p.setPen(QColor("#f4e6d0"))
        p.drawText(4, base - 30, "Room fullness")
        p.setPen(QPen(QColor("#ff4d00"), 1.2))
        previous = None
        for c in range(columns):
            v = self.data["density"][c * count // columns]
            point = (LEFT + c * w / columns, base - v * 62)
            if previous:
                p.drawLine(int(previous[0]), int(previous[1]), int(point[0]), int(point[1]))
            previous = point
        total = self.data["t"][-1] or 1
        for s in self.sections:
            x = LEFT + s["start"] / 1000 / total * w
            p.setPen(QColor(255, 255, 255, 90))
            p.drawLine(int(x), 0, int(x), self.height())
            p.setPen(QColor("#ffffff"))
            p.drawText(int(x) + 2, 11, s["name"])

    def mousePressEvent(self, ev):
        if self.data and ev.position().x() > LEFT:
            self.seek.emit(int((ev.position().x() - LEFT) / (self.width() - LEFT) * self.data["t"][-1] * 1000))
