# Third-party licences

Checked December 2026. A record of what the sources state, not legal advice. Models are downloaded by
`setup_models.py`; none is shipped inside the source package.

## Models in use

### Beat This!
- Repository: github.com/CPJKU/beat_this. Version used: ONNX export from github.com/mosynthkey/beat_this_cpp (main; checksum pinned)
- Code: MIT. Weights: MIT (stated in the README). Export: MIT
- Commercial use: yes. Redistribution: yes, with the MIT notice
- Attribution: Foscarin, Schlüter, Widmer, "Beat this!", ISMIR 2024
- Hardware: CPU is enough (83 MB model)
- Limits: can lock half a beat late where only off-beat sounds play; the app corrects this on the grid. Authors note some
  training audio is copyrighted or CC-limited; assess for your use

### Spleeter 5-stem (the 4-stem model from 3.0 is used only if it is already installed)
- Repository: github.com/deezer/spleeter, release v1.4.0, `5stems.tar.gz` (checksum pinned), converted to ONNX on your computer
- Code: MIT. Weights: **no separate licence statement**; they are release assets of the MIT repository, trained on Deezer's data
- Commercial use / redistribution: likely under MIT but **not confirmed in writing**. Installation is opt-in
- Attribution: Hennequin et al., JOSS 5(50), 2020
- Hardware: CPU; about 700 MB of memory while separating
- Limits: stems bleed into each other; no guitar or synth stem; nothing above 11 kHz is modelled

### musicnn (MTT_musicnn and MSD_musicnn)
- Repository: github.com/jordipons/musicnn at commit 516acb2 (checksums pinned), converted to ONNX on your computer
  (conversion checked against the TensorFlow original: largest output difference below 0.0000002)
- Code: ISC. Weights: the checkpoints are files in the same ISC-licensed repository; no separate statement
- Commercial use and redistribution: permitted by ISC, keeping the copyright notice
- Note: MagnaTagATune audio is licensed non-commercially and the Million Song Dataset has its own terms. The authors license the
  trained checkpoints with the repository; whether training data terms matter for your use is your judgement
- Attribution: Pons and Serra, "musicnn: pre-trained convolutional neural networks for music audio tagging", 2019
- Hardware: CPU (3 MB each)
- Limits: fixed 3-second window; scores are not calibrated probabilities; on test recordings it reported "guitar" for a
  drum-and-bass track and for a solo trumpet, so the app requires energy in the matching stem. No electric piano, pad or
  drum-type labels

## Evaluated and not integrated
| Model | Licence as stated | Why not |
|---|---|---|
| MOSS-Music 8B Instruct / Thinking | Apache-2.0 | about 9 billion parameters; needs roughly 6-18 GB of GPU or unified memory depending on quantisation; official runtime is server-oriented; could not be downloaded or tested here |
| Bhaveen/Musical-Instrument-Classification | MIT (model card) | picks ONE of nine classes per 3 s clip; trained on 200 solo samples per class (hackathon project); one "keyboard" class, so it cannot separate piano from synth; not downloadable here |
| CED audio tagger | repository GPL-3.0 | weight licence could not be verified |
| Zipformer AudioSet tagger | code Apache-2.0 | weight licence could not be verified |
| madmom, ADTOF, Open-Unmix umxl, Essentia models | non-commercial | excluded by licence |

## Libraries
| Library | Licence |
|---|---|
| NumPy, SciPy | BSD-3-Clause |
| librosa | ISC |
| soundfile (libsndfile) | BSD-3-Clause (LGPL-2.1) |
| sounddevice (PortAudio) | MIT |
| ONNX, ONNX Runtime | Apache-2.0, MIT |
| PySide6 / Qt | LGPL-3.0: keep Qt as replaceable libraries and include the licence text |
| PyInstaller (build only) | GPL-2.0 with an exception that allows distributing built apps |
Run `pip-licenses` in the build environment for the full dependency list before distributing.

U-Net and musicnn layouts follow their authors' code (MIT © Deezer SA; ISC © MTG-UPF).

## Michroma (font)
Copyright 2011 The Michroma Project Authors, SIL Open Font License 1.1. The full text is in `cooker/ui/fonts/LICENSE-Michroma.txt`.
