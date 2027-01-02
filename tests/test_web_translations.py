"""Every text of the web version has a Polish and a Portuguese translation."""
import ast
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "cooker" / "web" / "static"
NODE = """
globalThis.location = { search: "?lang=LANG" }; globalThis.addEventListener = () => {};
globalThis.document = { documentElement: {} }; globalThis.localStorage = { getItem() {}, setItem() {} };
const { tr, missing } = await import(process.argv[1]);
const texts = JSON.parse(await new Response(process.stdin).text());
console.log(JSON.stringify({ out: texts.map((t) => tr(t)), missing: [...missing] }));
"""
NAMES = {"https", "BPM", "OK", "CPU"}


def translate(lang, texts):
    done = subprocess.run(["node", "--input-type=module", "-e", NODE.replace("LANG", lang), (STATIC / "i18n.js").as_uri()],
                          input=json.dumps(texts), capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


def refusals():
    """Fixed messages the server can answer with."""
    out = set()
    for name in ("app.py", "session.py"):
        for node in ast.walk(ast.parse((ROOT / "cooker" / "web" / name).read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") in ("HTTPException", "Refused"):
                out |= {a.value for a in node.args if isinstance(a, ast.Constant) and isinstance(a.value, str)}
    return out


def written_in_the_page():
    """Plain strings given to the helpers that put text on the page."""
    out = set()
    for path in STATIC.glob("*.js"):
        if path.name in ("strings.js", "i18n.js", "playback.js"):
            continue
        source = path.read_text(encoding="utf-8")
        for found in re.finditer(r'(?:\btext: |\btitle: |placeholder: |button\(|check\(|confirm\(|alert\(|note\(|group\(|status\(|tr\()("(?:[^"\\\\]|\\\\.)*")', source):
            out.add(json.loads(found.group(1)))
    return {t for t in out if re.search("[a-zA-Z]", t)}


@unittest.skipUnless(shutil.which("node"), "needs node")
class Translations(unittest.TestCase):
    def test_nothing_is_left_in_english(self):
        from cooker.web.app import Config, meta
        from cooker import manual, moments
        m = meta(Config({"COOKER_PASSWORD": "0123456789"}))
        known = set(m["groups"] + m["patterns"] + m["moves"] + m["effects"] + m["fans"] + m["flames"] + m["laser_modes"] + m["fires"] + m["section_types"]
                    + m["templates"] + m["snaps"] + m["steps"] + m["light_lanes"] + m["effect_types"]) | {x for slot in m["palette_slots"] for x in slot}
        known |= {f for figures in m["figures"].values() for f in figures} | {"base", "auto", "front".title(), "Corners"}
        for key in ("labels", "laser_colours", "energy", "parts", "looks", "fx_names", "lane_names"):
            known |= set(m[key].values())
        texts = sorted(known | set(moments.TITLES.values()) | refusals() | manual.labels() | written_in_the_page())
        self.assertGreater(len(texts), 300)
        for lang in ("pl", "pt"):
            self.assertEqual([t for t in translate(lang, texts)["missing"] if t not in NAMES], [], lang)

    def test_texts_with_numbers_and_names(self):
        cases = [("1 analysis before yours", "1 analiza przed twoją"), ("3 analyses before yours", "3 analizy przed twoją"), ("12 analyses before yours", "12 analiz przed twoją"),
                 ("Bass.mp3  ·  03:20  ·  128 BPM  ·  12 sections  ·  402 lighting events", "Bass.mp3  ·  03:20  ·  128 BPM  ·  12 sekcji  ·  402 zdarzenia"),
                 ("Track: Verse  (00:03:20.000)\nBars of 4, rhythm straight, syncopation 0.1\n\nArrangement:\n  00:00-00:08  Kick, Bass",
                  "Utwór: Verse  (00:03:20.000)\nTakty po 4, rytm prosty, synkopy 0.1\n\nAranżacja:\n  00:00-00:08  Stopa, Bas"),
                 ("ERROR: Event 3 at 1.250s: smoke is 0 to 4", "BŁĄD: Zdarzenie 3 w 1.250 s: dym jest od 0 do 4"),
                 ("Final chorus keeps burning: a different flame or fire effect every bar (switched off on the Effects tab)",
                  "Ostatni refren cały w ogniu: co takt inny płomień lub ogień (wyłączone w zakładce Efekty)")]
        self.assertEqual(translate("pl", [a for a, _ in cases])["out"], [b for _, b in cases])


if __name__ == "__main__":
    unittest.main()
