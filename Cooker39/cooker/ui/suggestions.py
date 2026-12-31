"""The "Special effects" tab: the big moments the app suggests for this song, each with its own switch."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from .. import moments
from .common import fmt


class Suggestions(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.rows = []
        layout = QVBoxLayout(self)
        note = QLabel("Moments this song is made for. Untick one to leave it out. Double-click a row to watch it in the preview.")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Time", "Effect", "Why here"])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        head = self.table.horizontalHeader()
        head.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        head.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        head.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.setWordWrap(True)
        self.table.itemChanged.connect(self._toggled)
        self.table.cellDoubleClicked.connect(lambda row, _c: self.play(row))
        layout.addWidget(self.table, 1)
        buttons = QHBoxLayout()
        for text, slot, tip in (("▶ Watch selected", lambda: self.play(self.table.currentRow()), "Plays the preview from just before this moment"),
                                ("Use all", lambda: self.set_all(True), "Tick every suggestion"),
                                ("Use none", lambda: self.set_all(False), "Untick every suggestion")):
            b = QPushButton(text)
            b.setToolTip(tip)
            b.clicked.connect(slot)
            buttons.addWidget(b)
        layout.addLayout(buttons)

    def refresh(self):
        app = self.app
        self.rows = moments.plan(app.map, app.settings) if app.map else []
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.rows))
        for i, m in enumerate(self.rows):
            available = app.settings["fx"].get(m["switch"]) and (m["kind"] != "mirrorball" or app.settings.get("auto_mirror", True))
            time = QTableWidgetItem(fmt(m["t"])[3:8])
            flags = Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsUserCheckable
            time.setFlags(flags | Qt.ItemFlag.ItemIsEnabled if available else flags)
            time.setCheckState(Qt.CheckState.Checked if moments.enabled(m, app.settings) else Qt.CheckState.Unchecked)
            self.table.setItem(i, 0, time)
            self.table.setItem(i, 1, QTableWidgetItem(m["title"]))
            why = m["why"][0].upper() + m["why"][1:] + ("" if available else " (switched off on the Effects tab)")
            item = QTableWidgetItem(why)
            item.setToolTip(why)
            self.table.setItem(i, 2, item)
        self.table.resizeRowsToContents()
        self.table.blockSignals(False)

    def _toggled(self, item):
        if item.column() == 0 and item.row() < len(self.rows):
            self.app.set_moments({self.rows[item.row()]["id"]: item.checkState() == Qt.CheckState.Checked})

    def set_all(self, on):
        if self.rows:
            self.app.set_moments({m["id"]: on for m in self.rows})

    def play(self, row):
        if 0 <= row < len(self.rows):
            self.app.seek(max(0, self.rows[row]["t"] - 3000))
            self.app.player.play()
