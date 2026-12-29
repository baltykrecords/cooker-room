"""Local ONNX inference: execution providers, Beat This! and Spleeter."""
import numpy as np

from .models import installed, model_dir

_sessions = {}


class Cancelled(Exception):
    pass


def available():
    """False when ONNX Runtime does not exist for this Python or cannot load on this computer."""
    try:
        import onnxruntime  # noqa: F401
        return True
    except Exception:
        return False


def check(cancel):
    if cancel and cancel():
        raise Cancelled()


def providers(device="auto"):
    import onnxruntime as ort
    available = ort.get_available_providers()
    gpu = [p for p in ("CUDAExecutionProvider", "DmlExecutionProvider", "CoreMLExecutionProvider") if p in available]
    if device == "cpu" or not gpu:
        return ["CPUExecutionProvider"]
    return gpu[:1] + ["CPUExecutionProvider"]


def session(relative, device="auto", low_memory=False):
    import onnxruntime as ort
    key = (relative, device, low_memory)
    if key not in _sessions:
        options = ort.SessionOptions()
        options.enable_cpu_mem_arena = False  # otherwise every model keeps its working memory after use
        if low_memory:
            options.enable_mem_pattern = False
        path = str(model_dir() / relative)
        try:
            _sessions[key] = ort.InferenceSession(path, options, providers=providers(device))
        except Exception as error:
            if device != "cpu":
                return session(relative, "cpu", low_memory)
            raise RuntimeError(f"Could not load the model {relative}: {error}") from error
    return _sessions[key]


def release():
    _sessions.clear()


# ---------- Beat This! ----------
def _mel_filters(sr=22050, n_fft=1024, n_mels=128, f_min=30.0, f_max=11000.0):
    def to_mel(f):
        return np.where(f < 1000, f / (200 / 3), 15 + np.log(np.maximum(f, 1000) / 1000) / (np.log(6.4) / 27))

    def to_hz(m):
        return np.where(m < 15, m * (200 / 3), 1000 * np.exp((np.log(6.4) / 27) * (m - 15)))

    freqs = np.linspace(0, sr / 2, n_fft // 2 + 1)
    points = to_hz(np.linspace(to_mel(f_min), to_mel(f_max), n_mels + 2))
    lower = (freqs[:, None] - points[:-2]) / (points[1:-1] - points[:-2])
    upper = (points[2:] - freqs[:, None]) / (points[2:] - points[1:-1])
    return np.maximum(0, np.minimum(lower, upper)).astype(np.float32)


def log_mel(mono22k):
    n, hop = 1024, 441
    x = np.pad(mono22k.astype(np.float32), n // 2, mode="reflect")
    window = (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(n) / n)).astype(np.float32)
    count = 1 + (len(x) - n) // hop
    fb = _mel_filters()
    out = np.empty((count, 128), np.float32)
    for start in range(0, count, 2000):
        index = np.arange(n) + hop * np.arange(start, min(count, start + 2000))[:, None]
        mag = np.abs(np.fft.rfft(x[index] * window, axis=1)).astype(np.float32) / np.sqrt(n)
        out[start:start + len(index)] = np.log1p(1000 * (mag @ fb))
    return out


def _peaks(logits):
    pad = np.pad(logits, 3, constant_values=-1000)
    local = np.lib.stride_tricks.sliding_window_view(pad, 7).max(axis=1)
    frames = np.nonzero((logits == local) & (logits > 0))[0]
    merged = []
    for f in frames:
        if merged and f - merged[-1] <= 1:
            merged[-1] = (merged[-1] + f) / 2
        else:
            merged.append(float(f))
    return np.array(merged)


def beats(mono22k, device="auto", progress=None, cancel=None):
    """Return (beat_ms, downbeat_ms, confidence per beat)."""
    spect = log_mel(mono22k)
    net = session("beat_this.onnx", device)
    chunk, border = 1500, 6
    starts = list(range(-border, len(spect) - border, chunk - 2 * border))
    if len(spect) > chunk - 2 * border:
        starts[-1] = len(spect) - (chunk - border)
    beat = np.full(len(spect), -1000.0, np.float32)
    down = beat.copy()
    for n, start in enumerate(reversed(starts)):
        check(cancel)
        part = spect[max(start, 0):min(start + chunk, len(spect))]
        left, right = max(0, -start), max(0, min(border, start + chunk - len(spect)))
        part = np.pad(part, ((left, right), (0, 0)))
        b, d = net.run(None, {"input_spectrogram": part[None].astype(np.float32)})
        a = start + border
        length = len(b[0]) - 2 * border
        beat[a:a + length] = b[0][border:-border][:max(0, len(beat) - a)]
        down[a:a + length] = d[0][border:-border][:max(0, len(down) - a)]
        if progress:
            progress((n + 1) / len(starts))
    frames, downs = _peaks(beat), _peaks(down)
    times = frames * 20.0
    confidence = 1 / (1 + np.exp(-beat[np.clip(frames.round().astype(int), 0, len(beat) - 1)]))
    snapped = sorted({int(round(times[np.argmin(np.abs(times - d * 20.0))])) for d in downs}) if len(times) else []
    return [int(round(t)) for t in times], snapped, [float(c) for c in confidence]


# ---------- Spleeter ----------
def stems(audio, device="auto", progress=None, cancel=None, low_memory=False):
    """Separate 44.1 kHz stereo into four mono stems at 22.05 kHz."""
    from scipy.signal import resample_poly
    five = installed("spleeter5")
    if not five and not installed("spleeter"):
        return None
    n, hop, F, T = 4096, 1024, 1024, 512
    x = np.concatenate([np.zeros((n, 2), np.float32), audio.stereo, np.zeros((n, 2), np.float32)])
    count = 1 + (len(x) - n) // hop
    window = (0.5 - 0.5 * np.cos(2 * np.pi * np.arange(n) / n)).astype(np.float32)
    names = ("vocals", "piano", "drums", "bass", "other") if five else ("vocals", "drums", "bass", "other")
    folder = "spleeter5" if five else "spleeter"
    out = {s: np.zeros(len(x), np.float32) for s in names}
    norm = np.zeros(len(x), np.float32)
    nets = {s: session(f"{folder}/{s}.onnx", device, low_memory) for s in names}
    segments = range(0, count, T)
    for number, first in enumerate(segments):
        check(cancel)
        frames = min(T, count - first)
        index = np.arange(n) + hop * np.arange(first, first + frames)[:, None]
        spec = np.fft.rfft(x[index] * window[:, None], axis=1).astype(np.complex64)  # (frames, bins, 2)
        mag = np.zeros((1, 2, T, F), np.float32)
        mag[0, :, :frames] = np.abs(spec[:, :F]).transpose(2, 0, 1)
        estimates = {}
        for s in names:
            check(cancel)
            estimates[s] = nets[s].run(None, {"x": mag})[0][0, :, :frames].transpose(1, 2, 0)
        if five:  # softmax U-Net: outputs are logits competing with each other
            peak = np.maximum.reduce(list(estimates.values()))
            for s in names:
                estimates[s] = np.exp(estimates[s] - peak) * mag[0, :, :frames].transpose(1, 2, 0)
        for s in names:
            estimates[s] = estimates[s] ** 2
        total = sum(estimates.values()) + 1e-10
        for s in names:
            mask = np.zeros((frames, n // 2 + 1, 2), np.float32)
            mask[:, :F] = (estimates[s] + 1e-10 / len(names)) / total
            wave = np.fft.irfft(spec * mask, n, axis=1).astype(np.float32).mean(axis=2) * window
            for i, row in enumerate(wave):
                a = hop * (first + i)
                out[s][a:a + n] += row
        for i in range(frames):
            a = hop * (first + i)
            norm[a:a + n] += window ** 2
        if progress:
            progress((number + 1) / len(segments))
    result = {}
    for s in names:
        wave = out[s] / np.maximum(norm, 1e-6)
        result[s] = resample_poly(wave[n:n + len(audio.stereo)], 1, 2).astype(np.float32)
    return result


# ---------- musicnn ----------
TAGS = {
    "mtt": ["guitar", "classical", "slow", "techno", "strings", "drums", "electronic", "rock", "fast", "piano", "ambient", "beat", "violin",
            "vocal", "synth", "female", "indian", "opera", "male", "singing", "vocals", "no vocals", "harpsichord", "loud", "quiet", "flute",
            "woman", "male vocal", "no vocal", "pop", "soft", "sitar", "solo", "man", "classic", "choir", "voice", "new age", "dance",
            "male voice", "female vocal", "beats", "harp", "cello", "no voice", "weird", "country", "metal", "female voice", "choral"],
    "msd": ["rock", "pop", "alternative", "indie", "electronic", "female vocalists", "dance", "00s", "alternative rock", "jazz", "beautiful",
            "metal", "chillout", "male vocalists", "classic rock", "soul", "indie rock", "Mellow", "electronica", "80s", "folk", "90s", "chill",
            "instrumental", "punk", "oldies", "blues", "hard rock", "ambient", "acoustic", "experimental", "female vocalist", "guitar",
            "Hip-Hop", "70s", "party", "country", "easy listening", "sexy", "catchy", "funk", "electro", "heavy metal", "Progressive rock",
            "60s", "rnb", "indie pop", "sad", "House", "happy"],
}
# how often the three-second analysis window is moved, and which tag models run
MODES = {"fast": {"hop": 1.5, "taggers": ["mtt"]}, "balanced": {"hop": 0.75, "taggers": ["mtt", "msd"]}, "detailed": {"hop": 0.25, "taggers": ["mtt", "msd"]}}
WINDOW_S = 187 * 256 / 16000  # fixed by the model


def tag_features(audio):
    """musicnn's input: log-mel at 16 kHz, padded so window centres cover the whole track."""
    import librosa
    x = audio.mono(16000)
    pad = int(WINDOW_S * 8000)
    x = np.pad(x, pad, mode="reflect" if len(x) > pad else "constant")
    mel = librosa.feature.melspectrogram(y=x, sr=16000, n_fft=512, hop_length=256, n_mels=96).T
    return np.log10(10000 * mel + 1).astype(np.float32)


def tag(features, model, hop_s, device="auto", progress=None, cancel=None):
    """Tag probabilities (windows, 50). Window i is centred on i * hop_s seconds."""
    net = session(f"musicnn/{model}.onnx", device)
    hop = max(1, int(round(hop_s * 16000 / 256)))
    starts = list(range(0, max(1, len(features) - 187 + 1), hop))
    out = []
    for i in range(0, len(starts), 8):
        check(cancel)
        batch = np.stack([np.pad(features[s:s + 187], ((0, max(0, 187 - len(features[s:s + 187]))), (0, 0))) for s in starts[i:i + 8]])
        out.append(net.run(None, {"x": batch})[0])
        if progress:
            progress(min(1.0, (i + 8) / len(starts)))
    return np.concatenate(out), hop * 256 / 16000
