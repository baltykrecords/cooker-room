"""Make or change a palette of your own: a name and six colours."""
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QFormLayout, QLabel, QLineEdit, QVBoxLayout

from .. import design
from .common import ColorButton

# what each of the six colours is used for
SLOTS = (("Main", "floor, heating coils, walls"), ("Second", "ceiling, moving heads, tubes"), ("Accent", "DJ booth, hits, lasers"),
         ("Highlight", "fills and vocal touches"), ("Deep", "dark base in quiet parts"), ("Flash", "flashes and sparks"))


def pixmap(colors, width=72, height=12):
    image = QPixmap(width, height)
    painter = QPainter(image)
    for i, color in enumerate(colors):
        painter.fillRect(i * width // len(colors), 0, width // len(colors) + 1, height, QColor(color))
    painter.end()
    return image


def swatch(colors):
    return QIcon(pixmap(colors))


def fill(combo, settings, first=()):
    """The palettes, with a strip of their colours, after any `first` (value, text) entries."""
    combo.setIconSize(pixmap(["#000000"]).size())
    for value, text in first:
        combo.addItem(text, value)
    for name in [*design.PALETTES, *settings["custom_palettes"]]:
        combo.addItem(swatch(design.named_palette(name, settings)), name, name)


class PaletteEditor(QDialog):
    def __init__(self, parent, name, colors, taken):
        super().__init__(parent)
        self.setWindowTitle("Your palette")
        self.colors, self.taken = list(colors), set(taken)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)
        self.name = QLineEdit(name)
        self.name.setMaxLength(40)
        form.addRow("Name", self.name)
        for i, (slot, use) in enumerate(SLOTS):
            form.addRow(f"{slot}  ({use})", ColorButton(self.colors[i], lambda c, i=i: self._set(i, c)))
        self.strip = QLabel()
        layout.addWidget(self.strip)
        self.problem = QLabel()
        self.problem.setStyleSheet("color:#ffc94d;")
        layout.addWidget(self.problem)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self._show()

    def _set(self, index, color):
        self.colors[index] = color
        self._show()

    def _show(self):
        self.strip.setPixmap(pixmap(self.colors, 360, 28))

    def accept(self):
        name = self.name.text().strip()
        if not name:
            return self.problem.setText("Give the palette a name.")
        if name in design.PALETTES or name == design.SONG or name in self.taken:
            return self.problem.setText("A palette with this name already exists. Choose another name.")
        self.name.setText(name)
        super().accept()
