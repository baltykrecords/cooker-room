"""One-time model setup. After this the application works without internet."""
import sys

from cooker import ml, models


def main():
    if not ml.available():
        print("\nThe AI models cannot run with this Python version (no ONNX Runtime for it yet).")
        print("The app will work without them: no vocal detection, rougher drum and bass analysis.")
        print("For the full version use Python 3.12, 3.13 or 3.14.")
        return
    for key, spec in models.MODELS.items():
        if key in models.LEGACY:
            continue
        print(f"\n{spec['title']}\n  License: {spec['license']}\n  Download: {spec['size_mb']} MB from {spec.get('url', models.MUSICNN_BASE)}")
        if models.installed(key):
            print("  Already installed.")
            continue
        if "--yes" not in sys.argv:
            if input("  Install? [y/N] ").strip().lower() != "y":
                print("  Skipped. The app will use signal processing instead.")
                continue
        models.install(key, progress=lambda m: print("  " + m))
        print("  Installed.")
    print(f"\nModels folder: {models.model_dir()}")


if __name__ == "__main__":
    main()
