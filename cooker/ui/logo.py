"""The Cooker Room wave (the heating coil from the logo), drawn as a vector so it is sharp at every size.

Used for the window icon and the welcome card. `python -m cooker.ui.logo` writes the icon files that the
program builds use (packaging/icon.*).
"""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

ORANGE = QColor("#ff4d00")
STROKE = 40.0
# centre line of the coil, traced from the logo


def wave_path(tail=190):
    """`tail` is the length of the straight lead at each end."""
    p = QPainterPath()

    def arc(cx, cy, r, sweep):
        p.arcTo(QRectF(cx - r, cy - r, 2 * r, 2 * r), 180, sweep)

    p.moveTo(262 - tail, 260)
    p.lineTo(262, 260)
    p.quadTo(295, 260, 295, 225)
    arc(344, 190, 49, -180)        # first bump
    arc(439.5, 250, 46.5, 180)
    arc(534, 112, 48, -180)        # tallest bump
    arc(628, 250, 46, 180)
    arc(722, 148, 48, -180)
    arc(816, 250, 46, 180)
    arc(914, 180, 52, -180)
    p.lineTo(966, 225)
    p.quadTo(966, 260, 1001, 260)
    p.lineTo(1001 + tail, 260)
    return p


def paint_wave(painter, target, tail=190):
    """Draw the coil centred in `target`, keeping its proportions."""
    path = wave_path(tail)
    edge = STROKE * 1.1  # half the width of the glow
    box = path.boundingRect().adjusted(-edge, -edge, edge, edge)
    scale = min(target.width() / box.width(), target.height() / box.height())
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.translate(target.center())
    painter.scale(scale, scale)
    painter.translate(-box.center())
    for width, alpha in ((STROKE * 2.2, 28), (STROKE * 1.55, 55), (STROKE, 255)):  # soft glow, then the coil
        colour = QColor(ORANGE)
        colour.setAlpha(alpha)
        painter.strokePath(path, QPen(colour, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    painter.restore()


def wave_pixmap(width, height):
    pixmap = QPixmap(width, height)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    paint_wave(painter, QRectF(0, 0, width, height))
    painter.end()
    return pixmap


def icon_pixmap(size):
    """The coil on the dark rounded square used as the program icon."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#0b0605"))
    inset = size * 0.04
    painter.drawRoundedRect(QRectF(inset, inset, size - 2 * inset, size - 2 * inset), size * 0.2, size * 0.2)
    pad = size * (0.04 if size <= 48 else 0.1)  # small icons need every pixel
    paint_wave(painter, QRectF(pad, pad, size - 2 * pad, size - 2 * pad), tail=20 if size <= 48 else 70)
    painter.end()
    return pixmap


def app_icon():
    icon = QIcon()
    for size in (16, 24, 32, 48, 64, 128, 256, 512):
        icon.addPixmap(icon_pixmap(size))
    return icon


if __name__ == "__main__":
    from pathlib import Path

    from PySide6.QtGui import QGuiApplication

    app = QGuiApplication([])
    folder = Path(__file__).resolve().parents[2] / "packaging"
    icon_pixmap(1024).save(str(folder / "icon.png"))
    print("Wrote", folder / "icon.png")
