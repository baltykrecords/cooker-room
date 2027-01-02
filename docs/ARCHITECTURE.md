# Architecture

    listening
      audio.py        file -> 44.1 kHz stereo
      ml.py           ONNX sessions: Beat This!, Spleeter, musicnn   (models.py: download, checksum; *_convert.py: conversion)
      dsp.py          spectrograms, onsets
      analysis.py     drums, bass, vocals, harmony
      expression.py   single notes, sung syllables, stops and swells
      instruments.py  stems and tag models -> activity over time, arrangement, chords
      structure.py    bars, boundaries, section labels
      timing.py       local length of a beat, start of the bar, odd gaps
      pipeline.py     listen() runs the models once and caches; interpret() builds the Musical Map
    designing
      design.py       Musical Map -> lighting events (never sees audio)
      chorus.py       eight choreographies for choruses, the palette picked for the song
      follow.py       lights that answer notes and syllables
      about.py        help, version history and "about", in three languages, for both apps
      moments.py      fire, confetti, strobe and the other big moments, each with its own switch and colour
      stagefx.py      the figures of lasers, moving heads and accents
      quality.py      evaluates and repairs a finished show
      rig.py          where the lights hang and how the game numbers them
    exchanging
      preset.py       export / import / validate / the playback model of the game
      studio.py       the clock of a Roblox Studio session, from its log (Windows)
    showing
      editing.py      names, limits and helpers shared by both editors (no Qt)
      palettes.py     your own palettes
      ui/             desktop window (PySide6)
      web/            the same editor in a browser: app.py (server), session.py (one open editor), static/ (the page)

Interfaces: `Signals` (audio, stems, beats) -> **Musical Map** (JSON-ready dict, integer milliseconds) -> events
(dicts, integer milliseconds) -> preset (JSON, seconds with millisecond decimals).

Model outputs are cached by audio fingerprint, so changing sensitivities, corrections or style never re-runs a model.
On the desktop the analysis runs in a QThread, on the server in a queue, one track at a time. Both can be cancelled.

The desktop window and the web version must give the same show. `web/session.py` repeats the operations of `ui/main.py`, and
`static/playback.js` repeats the playback model of `preset.py`; `tests/test_web_parity.py` and `tests/test_web_playback.py`
compare them step by step. Change both sides together.

## Musical Map fields
track, tempo (bpm, confidence, variable, local, beats_per_bar, feel, syncopation), beats_ms, downbeats_ms, bars,
sections (start, end, type, confidence, energy, density, elements, character, user; optional palette, colors, lasers), drums (type, t, dur, intensity,
confidence, alt), bass (level curve, sub_share, events), vocals (start, end, kind, intensity, confidence),
harmony (changes, activity, key, key_confidence, chords), instruments (step_ms, layers with intensity, confidence, segments with evidence), arrangement, energy, transitions, analysis (models, settings, corrections).
