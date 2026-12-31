"""Model registry, download with checksum verification, and conversion."""
import hashlib
import os
import sys
import tarfile
import urllib.request
from pathlib import Path

MODELS = {
    "beat_this": {
        "title": "Beat This! (beats and downbeats)",
        "url": "https://github.com/mosynthkey/beat_this_cpp/raw/main/onnx/beat_this.onnx",
        "sha256": "c5c1466e08abdb03fdeb50668a06f244b787d564c212490482231a9cfbe9ccbd",
        "size_mb": 83,
        "license": "MIT: code and published weights (CPJKU/beat_this); ONNX export MIT (mosynthkey/beat_this_cpp)",
        "files": ["beat_this.onnx"],
    },
    "spleeter5": {
        "title": "Spleeter 5-stem (vocals, piano, drums, bass, other)",
        "url": "https://github.com/deezer/spleeter/releases/download/v1.4.0/5stems.tar.gz",
        "sha256": "25a1e87eb5f75cc72a4d2d5467a0a50ac75f05611f877c278793742513cc7218",
        "size_mb": 183,
        "license": "Repository MIT (Deezer SA). The release does not state a separate license for the weights.",
        "files": [f"spleeter5/{s}.onnx" for s in ("vocals", "piano", "drums", "bass", "other")],
    },
    "musicnn": {
        "title": "musicnn (instrument and music tags, MagnaTagATune and Million Song Dataset)",
        "size_mb": 22,
        "license": "ISC: the whole repository, checkpoints included (Jordi Pons / MTG-UPF). Training audio has its own terms.",
        "files": ["musicnn/mtt.onnx", "musicnn/msd.onnx"],
    },
    "spleeter": {
        "title": "Spleeter 4-stem (vocals, drums, bass, other)",
        "url": "https://github.com/deezer/spleeter/releases/download/v1.4.0/4stems.tar.gz",
        "sha256": "3adb4a50ad4eb18c7c4d65fcf4cf2367a07d48408a5eb7d03cd20067429dfaa8",
        "size_mb": 146,
        "license": "Repository MIT (Deezer SA). The release does not state a separate license for the weights.",
        "files": ["spleeter/vocals.onnx", "spleeter/drums.onnx", "spleeter/bass.onnx", "spleeter/other.onnx"],
    },
}


def model_dir():
    if os.environ.get("COOKER_MODELS"):
        return Path(os.environ["COOKER_MODELS"])
    if getattr(sys, "frozen", False):
        beside = Path(sys.executable).parent / "models"
        if beside.exists() or sys.platform == "win32":
            return beside
        # macOS and Linux builds: a program must not write into itself, so the models go to the user's own data folder
        if sys.platform == "darwin":
            return Path.home() / "Library" / "Application Support" / "CookerAnalyzer" / "models"
        return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "CookerAnalyzer" / "models"
    return Path(__file__).resolve().parent.parent / "models"


MUSICNN_BASE = "https://raw.githubusercontent.com/jordipons/musicnn/516acb2a0ff5ef73f64547898e018e793152c506/musicnn/"
MUSICNN_FILES = {
    "mtt": ("MTT_musicnn", "041f3935e981a65cea739842d30c188d3a7d2adf4410955c8668eb3de4a5acab", "da2d7bb670b2b31e9bc441bb1bd75eca31b5b061f963cc1f9630c1aff3238f57"),
    "msd": ("MSD_musicnn", "8579734ee6388f799ed0def4bbd0d1fdcbeaf213ef2a9dc860917bd76a303de6", "87f3e0f3550c8d3bafc840374003e5c8af5eeb5ecf6add61af09a7822d3282c8"),
}
LEGACY = ("spleeter",)  # the 4-stem model from 3.0: still used if present, no longer offered


def installed(key):
    return all((model_dir() / f).exists() for f in MODELS[key]["files"])


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def install(key, progress=print):
    spec, root = MODELS[key], model_dir()
    if installed(key):
        return
    root.mkdir(parents=True, exist_ok=True)
    if key == "musicnn":
        return _install_musicnn(root, progress)
    target = root / spec["url"].rsplit("/", 1)[1]
    progress(f"Downloading {spec['title']} ({spec['size_mb']} MB)")
    urllib.request.urlretrieve(spec["url"], target)
    if _sha256(target) != spec["sha256"]:
        target.unlink()
        raise RuntimeError(f"Checksum mismatch for {spec['title']}. The download was not used.")
    if key.startswith("spleeter"):
        from .spleeter_convert import convert
        checkpoint = root / "_spleeter_checkpoint"
        with tarfile.open(target) as tar:
            tar.extractall(checkpoint, filter="data")
        progress("Converting Spleeter to ONNX")
        convert(checkpoint, root / key, five=key == "spleeter5")
        for f in checkpoint.iterdir():
            f.unlink()
        checkpoint.rmdir()
        target.unlink()


def _install_musicnn(root, progress):
    from .musicnn_convert import convert
    for name, (folder, data_sum, index_sum) in MUSICNN_FILES.items():
        work = root / "_musicnn_checkpoint"
        work.mkdir(exist_ok=True)
        progress(f"Downloading musicnn {name.upper()} (11 MB)")
        for remote, local, expected in ((".data-00000-of-00001", "model.data-00000-of-00001", data_sum), (".index", "model.index", index_sum)):
            urllib.request.urlretrieve(f"{MUSICNN_BASE}{folder}/{remote}", work / local)
            if _sha256(work / local) != expected:
                raise RuntimeError(f"Checksum mismatch for musicnn {name}. The download was not used.")
        progress("Converting musicnn to ONNX")
        convert(work, root / "musicnn" / f"{name}.onnx")
        for f in work.iterdir():
            f.unlink()
        work.rmdir()
