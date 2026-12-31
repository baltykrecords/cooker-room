"""Signal processing shared by the analysis layers: 50 frames per second."""
import numpy as np
from scipy.ndimage import uniform_filter1d

SR, N, HOP = 22050, 1024, 441
FPS = SR / HOP


def spectrogram(x):
    x = np.pad(x.astype(np.float32), N // 2)
    count = 1 + (len(x) - N) // HOP
    window = np.hanning(N + 1)[:-1].astype(np.float32)
    out = np.empty((count, N // 2 + 1), np.float32)
    for start in range(0, count, 3000):
        index = np.arange(N) + HOP * np.arange(start, min(count, start + 3000))[:, None]
        out[start:start + len(index)] = np.abs(np.fft.rfft(x[index] * window, axis=1))
    return out / (N / 4)


def band(spec, lo, hi):
    a, b = int(lo * N / SR), max(int(lo * N / SR) + 1, int(hi * N / SR))
    return spec[:, a:b].mean(axis=1)


def flux(spec, lo, hi):
    a, b = int(lo * N / SR), max(int(lo * N / SR) + 1, int(hi * N / SR))
    part = np.log1p(100 * spec[:, a:b])
    diff = np.zeros(len(spec), np.float32)
    diff[2:] = np.maximum(0, part[2:] - part[:-2]).mean(axis=1)
    return diff


def peaks(values, gap_s, sensitivity=1.0, floor=0.16):
    """Adaptive peak picking. Returns [(frame, strength 0..1)]."""
    if not len(values) or values.max() <= 0:
        return []
    top = float(np.percentile(values, 99)) or float(values.max())
    mean = uniform_filter1d(values, 51)
    k = 1 / min(2.0, max(0.4, sensitivity))
    threshold = mean * (1 + 0.6 * k) + top * floor * k
    local = values.copy()
    for shift in (1, 2):
        local = np.maximum(local, np.roll(values, shift))
        local = np.maximum(local, np.roll(values, -shift))
    out, last = [], -10 ** 9
    for i in np.nonzero((values > threshold) & (values >= local))[0]:
        strength = min(1.0, float(values[i]) / top)
        if i - last >= gap_s * FPS:
            out.append((int(i), strength))
            last = i
        elif out and strength > out[-1][1]:
            out[-1] = (int(i), strength)
            last = i
    return out


def frame_ms(i):
    return max(0, int(round(i * 1000 / FPS)))


def frame(ms):
    return int(round(ms * FPS / 1000))


def mean_between(curve, a_ms, b_ms):
    a = min(len(curve) - 1, frame(a_ms))
    b = min(len(curve), max(a + 1, frame(b_ms)))
    return float(np.mean(curve[a:b]))
