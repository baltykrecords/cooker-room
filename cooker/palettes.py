"""Your own palettes, kept between sessions (next to the analysis cache, on this computer only)."""
import json
import re

from .pipeline import cache_dir

_HEX = re.compile(r"#[0-9A-Fa-f]{6}")


def _path():
    return cache_dir() / "palettes.json"


def valid(colors):
    return isinstance(colors, list) and len(colors) == 6 and all(isinstance(c, str) and _HEX.fullmatch(c) for c in colors)


def load():
    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
        return {str(name): [c.upper() for c in colors] for name, colors in data.items() if valid(colors)}
    except (OSError, ValueError, AttributeError):
        return {}


def save(palettes):
    try:
        _path().write_text(json.dumps(palettes, indent=1), encoding="utf-8")
        return True
    except OSError:
        return False
