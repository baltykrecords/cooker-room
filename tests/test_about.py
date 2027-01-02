"""The version history and help: complete in every language, and the same versions as in the changelogs."""
import re
import unittest
from pathlib import Path

from cooker import __version__, about, manual

ROOT = Path(__file__).resolve().parent.parent


def texts(value):
    if isinstance(value, tuple) and value and all(isinstance(v, str) for v in value):
        yield value
    elif isinstance(value, (list, tuple, dict)):
        for v in (value.values() if isinstance(value, dict) else value):
            yield from texts(v)


class AboutTexts(unittest.TestCase):
    def test_newest_version_is_described(self):
        self.assertEqual(about.HISTORY[0][0], __version__)

    def test_same_versions_as_in_the_changelogs(self):
        versions = [v for v, _day, _items in about.HISTORY]
        for name in ("CHANGELOG.md", "CHANGELOG.pl.md"):
            self.assertEqual(re.findall(r"(?m)^## (\d\S+)", (ROOT / name).read_text(encoding="utf-8")), versions, name)
        self.assertIn(about.FIRST_WEB, versions)

    def test_three_languages_everywhere(self):
        for where in (about.WEB, about.DESKTOP):
            found = list(texts(about.content(where)))
            self.assertGreater(len(found), 60)
            for text in found:
                self.assertEqual(len(text), 3, text)
                self.assertTrue(all(text), text)

    def test_every_tab_is_described(self):
        page = (ROOT / "cooker/web/static/panels.js").read_text(encoding="utf-8")
        tabs = re.findall(r'"([^"]+)"', re.search(r"TABS = \[(.*?)\]", page)[1])
        self.assertEqual(len(tabs), 11)
        self.assertLessEqual(set(tabs), {title for title, _rows in manual.CHAPTERS if isinstance(title, str)})
        for _title, rows in manual.CHAPTERS:
            for row in rows:
                marks = [re.findall(r"\{[^}]*\}", text) for text in row[1]]
                self.assertEqual(sorted(marks[0]), sorted(marks[2]), row[0])

    def test_no_link_to_the_source(self):
        self.assertNotIn("github", str(about.content(about.WEB)).lower())


if __name__ == "__main__":
    unittest.main()
