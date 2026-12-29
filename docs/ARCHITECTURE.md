# Architecture

    audio.py      file -> 44.1 kHz stereo
    ml.py         ONNX sessions: Beat This!, Spleeter          (models.py: download, checksum, convert)
    dsp.py        spectrograms, onsets
    analysis.py   drums, bass, vocals, harmony
    instruments.py  ensemble of stems and tag models -> activity over time, arrangement, chords
    structure.py  bars, boundaries, section labels
    quality.py    evaluates and repairs a finished show
    pipeline.py   listen() runs models once and caches; interpret() builds the Musical Map
    design.py     Musical Map -> lighting events (never sees audio)
    preset.py     export / import / validate / playback model
    ui/           window, timeline, stage preview, player

Interfaces: `Signals` (audio, stems, beats) -> **Musical Map** (JSON-ready dict, integer milliseconds) -> events
(dicts, integer milliseconds) -> preset (JSON, seconds with millisecond decimals).

Model outputs are cached by audio fingerprint, so changing sensitivities, corrections or style never re-runs a model.
Analysis runs in a QThread with progress and cancellation (checked between model segments and stages).

## Musical Map fields
track, tempo (bpm, confidence, variable, local, beats_per_bar, feel, syncopation), beats_ms, downbeats_ms, bars,
sections (start, end, type, confidence, energy, density, elements, character, user), drums (type, t, dur, intensity,
confidence, alt), bass (level curve, sub_share, events), vocals (start, end, kind, intensity, confidence),
harmony (changes, activity, key, key_confidence, chords), instruments (step_ms, layers with intensity, confidence, segments with evidence), arrangement, energy, transitions, analysis (models, settings, corrections).
