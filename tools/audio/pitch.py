"""Follows the firing rate of an engine recording through time and draws it over the recording's spectrum, to check the tracking by eye.
usage: uv run --with numpy --with scipy --with matplotlib tools/audio/pitch.py name [lo hi]"""
import os, sys, subprocess, numpy as np
from scipy.signal import stft
SR = 48000
def load(path, sr=SR): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float)
def track(x, lo=38., hi=330., hop=480, win=8192, jump=.06):
    """Firing rate every hop samples. Scores each candidate by the energy on its own harmonics and half-harmonics, then takes the smoothest path through the best scores."""
    f, t, Z = stft(x, SR, nperseg=win, noverlap=win - hop, nfft=win * 2, boundary=None, padded=False); P = np.abs(Z) ** .5; df = f[1]; c = lo * (hi / lo) ** (np.arange(240) / 239); S = np.zeros((len(c), P.shape[1]))
    for i, q in enumerate(c):
        for h, w in ((1, 1.), (2, .8), (3, .6), (4, .5), (.5, .35), (1.5, .35), (5, .4), (6, .3)):
            k = int(round(q * h / df))
            if 0 < k < len(f) - 1: S[i] += w * (P[k] - .5 * (P[max(k - int(round(q * .25 / df)), 0)] + P[min(k + int(round(q * .25 / df)), len(f) - 1)]))
    lev = P.sum(0); S = S / (lev + 1e-9); n = S.shape[1]; step = np.log(c[1] / c[0]); m = int(jump / step) + 1; D = np.full_like(S, -1e9); B = np.zeros(S.shape, int); D[:, 0] = S[:, 0]
    for j in range(1, n):
        for d in range(-m, m + 1):
            a = np.roll(D[:, j - 1], d) - abs(d) * .012; a[:d] = -1e9 if d > 0 else a[:d]; 
            if d < 0: a[d:] = -1e9
            better = a > D[:, j]; D[better, j] = a[better]; B[better, j] = d
        D[:, j] += S[:, j]
    p = np.zeros(n, int); p[-1] = int(np.argmax(D[:, -1]))
    for j in range(n - 1, 0, -1): p[j - 1] = p[j] - B[p[j], j]
    return t, c[p], S[p, np.arange(n)], 20 * np.log10(np.sqrt(np.convolve(x ** 2, np.ones(win) / win, "same"))[(t * SR).astype(int).clip(0, len(x) - 1)] + 1e-9)
if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[0].endswith("pitch.py"):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    name = sys.argv[1]; x = load(f"art/source/audio3/{name}.ogg"); t, f0, conf, lev = track(x, *(map(float, sys.argv[2:4]) if len(sys.argv) > 3 else ()))
    fig, ax = plt.subplots(2, 1, figsize=(20, 9), sharex=True, gridspec_kw={"height_ratios": [3, 1]}); ax[0].specgram(x, NFFT=4096, Fs=SR, noverlap=3072, cmap="magma", vmin=-110, vmax=-30); ax[0].set_ylim(30, 1500); ax[0].set_yscale("log"); ax[0].plot(t, f0, "c", lw=1); ax[0].plot(t, f0 * .5, "c:", lw=.6); ax[0].set_yticks([40, 60, 80, 100, 150, 200, 300, 400, 600, 800, 1200]); ax[0].set_yticklabels([40, 60, 80, 100, 150, 200, 300, 400, 600, 800, 1200]); ax[0].grid(alpha=.25)
    ax[1].plot(t, lev, "k"); ax[1].set_ylabel("level dB"); a2 = ax[1].twinx(); a2.plot(t, f0 * 20, "r", lw=.8); a2.set_ylabel("rpm"); ax[1].set_xticks(np.arange(0, t[-1], 2)); ax[1].grid(alpha=.3); plt.tight_layout(); os.makedirs("art/work/engine", exist_ok=True); out = f"art/work/engine/{name}.png"; plt.savefig(out, dpi=70); print(out, "rpm", int(f0.min() * 20), "to", int(f0.max() * 20))
