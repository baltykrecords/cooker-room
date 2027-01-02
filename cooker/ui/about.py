"""Help, version history and a few words about the app. The texts come from cooker/about.py (cooker/web/static/about.js)."""
from datetime import date
import re
from html import escape

from PySide6.QtWidgets import QDialog, QHBoxLayout, QPushButton, QTabWidget, QTextBrowser, QVBoxLayout

from .. import about

TABS = ("How to use", "All functions", "What changed", "About the app")
STYLE = "<style>h3{color:#ffb347;margin-top:16px;margin-bottom:4px} td{padding:3px 14px 3px 0} .day{color:#b59c8d;font-weight:normal;font-size:12px}</style>"


def pages():
    data = about.content(about.DESKTOP)
    text = lambda t: escape(t[0])
    help_ = "".join(f"<h3>{text(part['title'])}</h3><table>" + "".join(f"<tr><td width='170'><b>{text(name)}</b></td><td>{text(body)}</td></tr>" for name, body in part["rows"])
                    + "</table>" for part in data["help"])
    name = lambda n: escape(", ".join(n.split("|"))) if isinstance(n, str) else text(n)
    manual = "".join(f"<h3>{name(part['title'])}</h3><table>" + "".join(
        f"<tr><td width='190'><b>{name(n)}</b></td><td>{re.sub(r'{([^}]+)}', r'<b>\1</b>', text(body))}</td></tr>" for n, body in part["rows"]) + "</table>" for part in data["manual"])
    history = []
    for i, entry in enumerate(data["history"]):
        day = date.fromisoformat(entry["date"])
        now = "  ·  this version" if i == 0 else ""
        history.append(f"<h3>{entry['version']} <span class='day'>&nbsp; {day.day} {day:%B %Y}{now}</span></h3><ul>"
                       + "".join(f"<li>{text(item)}</li>" for item in entry["items"]) + "</ul>")
        if entry["version"] == data["first_web"]:
            history.append(f"<hr><p>{text(data['before_web'])}</p>")
    return STYLE + help_, STYLE + manual, STYLE + "".join(history), STYLE + "".join(f"<p>{text(t)}</p>" for t in data["about"])


class About(QDialog):
    def __init__(self, window, tab=0):
        super().__init__(window)
        self.setWindowTitle(f"Cooker Room Song Analyzer {about.__version__}")
        self.resize(720, min(680, window.height() - 40))
        layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        for name, page in zip(TABS, pages()):
            view = QTextBrowser()
            view.setHtml(page)
            self.tabs.addTab(view, name)
        self.tabs.setCurrentIndex(tab)
        layout.addWidget(self.tabs)
        row = QHBoxLayout()
        row.addStretch()
        tour, close = QPushButton("Start the tutorial"), QPushButton("Close")
        close.setObjectName("primary")
        close.setDefault(True)
        tour.clicked.connect(lambda: (self.accept(), window.show_tutorial()))
        close.clicked.connect(self.reject)
        row.addWidget(tour), row.addWidget(close)
        layout.addLayout(row)
