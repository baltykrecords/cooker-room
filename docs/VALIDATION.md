# What has been measured, what has only been observed, and what is untested

## Measured
**Layer detection** (version 0.3.2, 29 December 2026) on an arrangement assembled from real recordings (`python -m tests.real_arrangement`):

| Layer | Precision | Recall | F1 |
|---|---|---|---|
| Drums | 1.00 | 1.00 | 1.00 |
| Bass | 1.00 | 0.77 | 0.87 |
| Piano | 1.00 | 1.00 | 1.00 |
| Vocals | 0.90 | 0.79 | 0.84 |
| Strings | 1.00 | 1.00 | 1.00 |

A piano faded in over 8 s was reported as a gradual entrance over 5.5 s. This test is small and easier than a commercial
mix, because clean sources separate well.

**Beats and kicks** (measured again with 0.5.0 on 2 January 2027, the same result) on synthetic tracks (`python -m tests.evaluate`): F1 about 0.99 for both; tempo within 0.5 BPM on 7 of 8
(the eighth changes tempo).

## Observed on real recordings (no annotations, judged from their descriptions)
- Solo piano: piano 100% of the track; some false kick and bass detections.
- String orchestra: strings 88%; a few false drum hits.
- Folk song: female voice and guitar found.
- Drum-and-bass excerpt: only drums and bass found (the tagger alone would have said guitar).

## Not tested
- No techno, industrial, house or melodic techno recording with annotations was available. The spec's main target genres are
  therefore **unverified**.
- Telling a synth melody from a piano melody, a synth lead from a pad, or a vocal from a synth layer: not measured.
- Chord and key estimates: not checked against any reference.
- GPU, and how accurately the lights meet the music inside a published game.

## Checked by running it
- The desktop window and the web version give the same show, step by step (automatic tests).
- In Roblox Studio on Windows: presets load and play without errors, all eight laser figures move, colours of fire and the mirror ball.
- Studio Test in the browser against a simulated game: the sound stayed within about 30 ms.
