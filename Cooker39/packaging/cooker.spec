# PyInstaller build recipe:  pyinstaller packaging/cooker.spec
from PyInstaller.utils.hooks import collect_all, collect_submodules

datas, binaries, hidden = [], [], []
for package in ("librosa", "soundfile", "sounddevice", "onnxruntime", "onnx"):
    d, b, h = collect_all(package)
    datas += d
    binaries += b
    hidden += h
hidden += collect_submodules("cooker") + collect_submodules("scipy")

a = Analysis(["../run.py"], pathex=[".."], binaries=binaries, datas=datas + [("../THIRD_PARTY_LICENSES.md", "."), ("../README.md", "."), ("../README.pl.md", ".")],
             hiddenimports=hidden, excludes=["tkinter", "matplotlib", "torch", "tensorflow", "PyQt5", "PyQt6"])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="CookerAnalyzer", console=False)
coll = COLLECT(exe, a.binaries, a.datas, name="CookerAnalyzer")
