"""Finds every engine cycle (two turns of the crank) in a recording: first the repeat time by eye-checkable tracking, then each cycle's exact start by matching it against the cycle before."""
import subprocess, numpy as np
from scipy.signal import butter, sosfiltfilt
SR = 48000
def load(path, sr=SR): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float)
def band(x, lo, hi): return sosfiltfilt(butter(4, [lo / (SR / 2), hi / (SR / 2)], "band", output="sos"), x)
def repeat(x, hop=480, win=9600, tmin=1 / 150, tmax=1 / 13.5, n=260):
    """The shortest time after which the sound repeats (one bank of three cylinders firing: 1.5 times per turn), every hop samples. Returns times, repeat time in seconds, and how well it repeats."""
    b = band(x, 25, 1800); lag = tmin * (tmax / tmin) ** (np.arange(n) / (n - 1)); li = np.round(lag * SR).astype(int); T = (len(b) - win - li.max()) // hop; E = np.zeros((n, T))
    for j in range(T):
        a = b[j * hop: j * hop + win + li.max()]; s0 = a[:win]; e0 = (s0 * s0).sum() + 1e-12
        F = np.fft.rfft(a, 2 * len(a)); ac = np.fft.irfft(np.abs(F) ** 2)  # not exact per-lag energy, but close enough to rank lags
        c = ac[li] / ac[0]; E[:, j] = c - .10 * np.log2(lag / tmin)
    D = np.full_like(E, -1e9); B = np.zeros(E.shape, int); D[:, 0] = E[:, 0]; step = np.log(lag[1] / lag[0]); m = int(.035 / step) + 1
    for j in range(1, T):
        for d in range(-m, m + 1):
            a = np.roll(D[:, j - 1], d) - abs(d) * .02
            if d > 0: a[:d] = -1e9
            if d < 0: a[d:] = -1e9
            w = a > D[:, j]; D[w, j] = a[w]; B[w, j] = d
        D[:, j] += E[:, j]
    p = np.zeros(T, int); p[-1] = int(np.argmax(D[:, -1]))
    for j in range(T - 1, 0, -1): p[j - 1] = p[j] - B[p[j], j]
    return (np.arange(T) * hop + win / 2) / SR, lag[p], E[p, np.arange(T)] + .10 * np.log2(lag[p] / tmin)
def chain(x, t, rep, a, b, tol=.035):
    """Cycle starts between seconds a and b. Each cycle is three repeats long; its exact length is whatever makes it look most like the next one. Returns runs of start positions (a run ends where the engine changes too suddenly to follow)."""
    lp = band(x, 30, 1400); runs = []; cur = []; m = float(a * SR)
    while m < b * SR:
        L0 = 3 * np.interp(m / SR, t, rep) * SR; i = int(round(m)); W = int(L0); ref = lp[i: i + W]
        if i + int(2.2 * L0) >= len(lp): break
        cand = np.arange(int(L0 * (1 - tol)), int(L0 * (1 + tol)) + 1); best = -2; bl = L0; cs = []
        for L in cand: s = lp[i + L: i + L + W]; cs.append((ref * s).sum() / (np.sqrt((ref * ref).sum() * (s * s).sum()) + 1e-12))
        k = int(np.argmax(cs)); best = cs[k]; bl = float(cand[k])
        if 0 < k < len(cs) - 1: y0, y1, y2 = cs[k - 1], cs[k], cs[k + 1]; dn = y0 - 2 * y1 + y2; bl += .5 * (y0 - y2) / dn if abs(dn) > 1e-12 else 0
        if best < .55:
            if len(cur) > 3: runs.append(np.array(cur))
            cur = []; m += L0; continue
        if not cur: cur = [m]
        m += bl; cur.append(m)
    if len(cur) > 3: runs.append(np.array(cur))
    return runs
