import multiprocessing
import sys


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


if __name__ == "__main__":
    multiprocessing.freeze_support()
    if len(sys.argv) == 4 and sys.argv[1] == "--selftest":
        selftest(sys.argv[2], sys.argv[3])
    else:
        from cooker.ui.main import main
        main()
