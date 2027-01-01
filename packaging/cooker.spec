# PyInstaller build recipe:  pyinstaller packaging/cooker.spec
import sys

from PyInstaller.utils.hooks import collect_all, collect_submodules

sys.path.insert(0, SPECPATH + "/..")
from cooker import __version__

datas, binaries, hidden = [], [], []
for package in ("librosa", "soundfile", "sounddevice", "onnxruntime", "onnx", "certifi"):
    d, b, h = collect_all(package)
    datas += d
    binaries += b
    hidden += h
hidden += collect_submodules("cooker") + collect_submodules("scipy")

a = Analysis(["../run.py"], pathex=[".."], binaries=binaries, datas=datas + [("../THIRD_PARTY_LICENSES.md", "."), ("../README.md", "."), ("../README.pl.md", "."), ("../CHANGELOG.md", "."), ("../CHANGELOG.pl.md", "."), ("../docs", "docs"), ("../cooker/ui/fonts", "cooker/ui/fonts")],
             hiddenimports=hidden, excludes=["tkinter", "matplotlib", "torch", "tensorflow", "PyQt5", "PyQt6"])
pyz = PYZ(a.pure)
# icons: the wave from the logo, written by `python -m cooker.ui.logo`
icon = {"win32": "icon.ico", "darwin": "icon.icns"}.get(sys.platform)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="CookerAnalyzer", console=False, icon=icon)
coll = COLLECT(exe, a.binaries, a.datas, name="CookerAnalyzer")
if sys.platform == "darwin":
    app = BUNDLE(coll, name="Cooker Room Analyzer.app", icon="icon.icns", bundle_identifier="pl.baltyk.cookeranalyzer",
                 info_plist={"CFBundleShortVersionString": __version__, "NSHighResolutionCapable": True})
