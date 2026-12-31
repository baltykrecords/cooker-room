import multiprocessing
import os
import sys

if getattr(sys, "frozen", False):
    # a built program has no system certificate store of its own; without this the model download fails
    import certifi
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())


def selftest(track, report):
    """CookerAnalyzer --selftest track.mp3 report.txt : analyse, design and validate without opening the window."""
    import copy
    import traceback
    try:
        from cooker import design, pipeline, preset
        _, music_map = pipeline.analyze(track, {"device": "cpu"})
        settings = copy.deepcopy(design.DEFAULTS)
        data = preset.export(music_map, design.generate(music_map, settings), settings)
        errors, _ = preset.validate(data, settings)
        text = f"OK bpm={music_map['tempo']['bpm']} models={music_map['analysis']['models']} events={len(data['events'])} errors={errors}"
    except Exception:
        text = "FAILED\n" + traceback.format_exc()
    with open(report, "w", encoding="utf-8") as f:
        f.write(text)


def setup_models(report):
    """CookerAnalyzer --setup-models report.txt : download the AI models without opening the window."""
    import traceback
    try:
        from cooker import ml, models
        if not ml.available():
            raise RuntimeError("ONNX Runtime is missing")
        for key in models.MODELS:
            if key not in models.LEGACY:
                models.install(key)
        text = f"OK models in {models.model_dir()}"
    except Exception:
        text = "FAILED\n" + traceback.format_exc()
    with open(report, "w", encoding="utf-8") as f:
        f.write(text)


if __name__ == "__main__":
    multiprocessing.freeze_support()
    if len(sys.argv) == 4 and sys.argv[1] == "--selftest":
        selftest(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 3 and sys.argv[1] == "--setup-models":
        setup_models(sys.argv[2])
    else:
        from cooker.ui.main import main
        main()
