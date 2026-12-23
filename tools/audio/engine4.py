"""The Lancia's engine, from a real four-cylinder: a Peugeot 308 recorded at its tailpipe (Nox_Sound, Freesound 522221, CC0). The same idea as engine.py: every engine cycle (two turns of the crank, four firings) is found,
lined up with all the others and stored at one length. Revs going up are the pull, revs falling with the throttle shut are the coast; the tick-over is another four-cylinder at its exhaust (Dan_AudioFile, Freesound 592404, CC BY 4.0), because the Peugeot's is lost in the noise of the street. Also cuts the turbo's flutter out of a real car driving past (EwanPenman11, Freesound 659544, CC0).
usage: uv run --with numpy --with scipy tools/audio/engine4.py [check]"""
import os, sys, json, subprocess, numpy as np
from scipy.signal import resample_poly, butter, sosfiltfilt
sys.path.insert(0, "tools/audio"); from cycles import load, band, chain, SR
N = 2048; C = 4; A = "art/source/audio4/"; OUT = "public/assets/snd/"; x = load(A + "p308.ogg")
#       from   top    to     firing rate at the top, Hz (read off the spectrum: the lowest strong line; the sound repeats after four of its periods)
REV = [(1.25, 2.42, 4.30, 165), (7.30, 9.95, 11.70, 105), (14.45, 15.75, 17.70, 167), (23.40, 24.65, 26.70, 137), (30.80, 35.30, 36.60, 89), (41.20, 42.45, 44.80, 168), (49.30, 51.45, 53.50, 121), (55.90, 56.90, 58.50, 105)]
HOP = 240; WIN = np.hanning(6144); t = (np.arange((len(x) - 6144) // HOP) * HOP + 3072) / SR; f = np.arange(1024) * SR / 32768 # up to 1500 Hz is all that is looked at, one moment at a time: the whole spectrum of the recording is 6 GB
def spec(j, seen={}):
    if j not in seen: seen[j] = np.log(np.abs(np.fft.rfft(x[j * HOP: j * HOP + 6144] * WIN, 32768)[:1024]) + 1e-7)
    return seen[j]
def follow(a, m, b, top):
    """The firing rate through one rev, followed outwards from its top: at each step the nearby rate whose first harmonics together are strongest."""
    out = {}
    for way in (-1, 1):
        q = top; j = int(np.argmin(np.abs(t - m))); v = 0.
        while a <= t[j] <= b:
            c = q * np.exp(v) * np.exp(np.linspace(-.022, .022, 45)); s = sum(w * np.interp(c * h, f, spec(j)) for h, w in ((1, 1.), (2, 1.), (3, .7), (4, .6), (.5, .4), (1.5, .4), (2.5, .4))) - np.linspace(-1, 1, 45) ** 2 * .5; n = c[int(np.argmax(s))]; v += .25 * (np.log(n / q) - v); q = n; out[j] = q; j += way
            if not 0 <= j < len(t): break
    k = sorted(out); return t[k], np.array([out[i] for i in k])
def cut(marks, x=x):
    a = int(marks[0]) - 64; b = int(marks[-1]) + 64; up = resample_poly(x[a: b], 4, 1); return np.array([np.interp((m0 - a + (m1 - m0) * np.arange(N) / N) * 4, np.arange(len(up)), up) for m0, m1 in zip(marks[:-1], marks[1:])])
def anchor(marks, x=x):
    marks = marks.copy() # every cycle starts at the same point of the firing note's swing; only the slow drift is taken out, single cycles really do wander
    for _ in range(3):
        L = np.diff(marks); ph = np.unwrap(np.angle(np.fft.rfft(cut(marks, x), axis=1)[:, C])); ph -= 2 * np.pi * np.round(np.median(ph[:5]) / (2 * np.pi)); w = min(len(ph) // 2 * 2 - 1, 9); k = np.hanning(w + 2)[1:-1]; ph = np.convolve(np.pad(ph, w // 2, mode="edge"), k / k.sum(), "valid") if w >= 3 else ph; d = -ph / (2 * np.pi * C); marks[:-1] += d * L; marks[-1] += d[-1] * L[-1]
    return marks
def which(rows, rpm, pool, prpm):
    """Which of the four firings a run starts on: the one that makes it most like the rest at the same revs."""
    sc = np.zeros(C)
    for i in range(len(rows)):
        F = np.fft.rfft(rows[i])
        for j in np.argsort(np.abs(np.log(prpm / rpm[i])))[:5]: c = np.fft.irfft(np.fft.rfft(pool[j]) * np.conj(F), N) / (np.linalg.norm(rows[i]) * np.linalg.norm(pool[j]) + 1e-12); sc += [max(c[(q * N // C + o) % N] for o in (-2, 0, 2)) for q in range(C)]
    sc /= len(rows) * 5; o = np.argsort(sc)[::-1]; return int(o[0]), sc[o[0]], sc[o[0]] - sc[o[1]]
tab = {1: [], 0: []}; pool = prpm = None
for a, m, b, top in sorted(REV, key=lambda r: r[0] != 30.80): # the longest rev first: the others are lined up with it
    T, F = follow(a, m, b, top); peak = T[int(np.argmax(F))]
    for kind, t0, t1 in ((1, a, peak), (0, peak, b)):
        for marks in chain(x, T, 4 / 3 / F, t0, t1, tol=.055):
            marks = anchor(marks); L = np.diff(marks); rpm = 120 * SR / L; rows = cut(marks); s = 0; q = gap = 1.
            if pool is not None:
                s, q, gap = which(rows, rpm, pool, prpm)
                if s: mk = marks[:-1] + s / C * L; marks = anchor(np.append(mk, mk[-1] + L[-1])); L = np.diff(marks); rpm = 120 * SR / L; rows = cut(marks)
            adj = np.mean([np.corrcoef(rows[i], rows[i + 1])[0, 1] for i in range(len(rows) - 1)]) if len(rows) > 1 else 0
            print(f"  top {m:5.2f} {'pull' if kind else 'coast'} {t0:5.2f}-{t1:5.2f}  {len(rows):3d} cycles  {rpm.min():5.0f}-{rpm.max():5.0f} rpm  neighbours alike {adj:.2f}  like the rest {q:.2f} (next best {gap:.2f} worse)")
            if len(rows) < 5 or q < .25: print("      left out: too short, or it would fight with the rest"); continue
            pool = rows if pool is None else np.concatenate([pool, rows]); prpm = rpm if prpm is None else np.concatenate([prpm, rpm]); tab[kind].append((rows, rpm))
def hiss(rows, rpm):
    F = np.abs(np.fft.rfft(rows, axis=1)) ** 2; hz = np.arange(F.shape[1]) * rpm[:, None] / 120; return 10 * np.log10(((F * (hz > 5000)).sum(1) + 1e-15) / F.sum(1)), 10 * np.log10(((F * (hz < rpm[:, None] / 120 * 1.5)).sum(1) + 1e-15) / F.sum(1))
for k in (1, 0): # wind on the microphone: a cycle much hissier or more rumbling than the others at its revs is left out, and the run is cut there
    aq = np.concatenate([q for _, q in tab[k]]); ah, al = (np.concatenate([hiss(r, q)[i] for r, q in tab[k]]) for i in (0, 1)); new = []; gone = 0
    for r, q in tab[k]:
        h, l = hiss(r, q); mid = lambda v, c: np.array([np.percentile(v[np.argsort(np.abs(np.log(aq / z)))[:41]], 40) for z in c]); good = (h < mid(ah, q) + 5) & (l < mid(al, q) + 9); i = 0; gone += int((~good).sum())
        while i < len(q):
            j = i
            while j < len(q) and good[j]: j += 1
            if j - i >= 4: new.append((r[i:j], q[i:j]))
            i = j + 1
    tab[k] = new; print(f"  windy cycles left out of the {'pull' if k else 'coast'}: {gone}")
y = load(A + "exhaust_rev.ogg"); T = np.arange(0, len(y) / SR, .01); idle = []
for a, b in ((12.2, 18.), (25.8, 31.), (38.5, 43.)):
    for marks in chain(y, T, np.full(len(T), .1470 / 3), a, b, tol=.05):
        if len(marks) < 12: continue
        marks = anchor(marks, y); L = np.diff(marks); rows = cut(marks, y); s, q, gap = which(rows, np.full(len(rows), 1700.), pool, prpm); print(f"  idle {a}-{b}: {len(rows)} cycles, {120 * SR / L.mean():.0f} rpm, neighbours alike {np.mean([np.corrcoef(rows[i], rows[i + 1])[0, 1] for i in range(len(rows) - 1)]):.2f}, like the rest {q:.2f}"); idle.append(rows)
for i, k in ((0, 0), (1, 1), (2, 0)): # filed just under the slowest real cycles, so it is what plays at rest
    if i < len(idle): tab[k].append((idle[i], np.full(len(idle[i]), 1100.)))
level = lambda r: np.sqrt((r ** 2).mean(1)); law = lambda q: 10 ** ((-14 + 2.5 * np.log2(np.clip(q, 1000, 6000) / 3000)) / 20) # the same loudness as the other car's, which hardly changes with revs, and a little more bite at the top
out = {}; pcm = []; at = 0
for k, nm in ((1, "pull"), (0, "coast")):
    R = np.concatenate([r for r, _ in tab[k]]); Q = np.concatenate([q for _, q in tab[k]]); E = np.concatenate([np.r_[np.ones(len(q) - 1, int), 0] for _, q in tab[k]]); R = R - R.mean(1, keepdims=True); R = R / level(R)[:, None]
    if k: R = np.tanh(R * .75) / .62 # the car was only revved, not worked: under load the pulses leave the pipe steeper, and this is that much steeper and no more
    R = R * (law(Q) * (1 if k else .45))[:, None]; out[nm] = {"at": at, "n": len(R), "rpm": [int(round(q)) for q in Q], "next": "".join(map(str, E))}; pcm.append(R); at += len(R); print(f"{nm}: {len(R)} cycles, {Q.min():.0f}-{Q.max():.0f} rpm; at 1.5k, 2.5k, 3.5k, 4.5k rpm there are", [int((np.abs(np.log(Q / c)) < .06).sum()) for c in (1500, 2500, 3500, 4500)])
P = np.concatenate(pcm); print(f'loudest point {np.abs(P).max():.2f}'); P = P * min(1, .97 / np.abs(P).max()); out["n"] = N; out["rate"] = SR
if len(sys.argv) < 2:
    put = lambda y, args, path: subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", *args, path], input=y.astype(np.float32).tobytes(), check=True)
    put(P.ravel(), ["-c:a", "flac", "-sample_fmt", "s16", "-compression_level", "8"], OUT + "engine-delta.flac"); json.dump(out, open(OUT + "engine-delta.json", "w")); print(f"engine-delta.flac {os.path.getsize(OUT + 'engine-delta.flac') / 1e6:.1f} MB")
    y = load(A + "f659544.mp3")[int(.86 * SR): int(1.62 * SR)]; y = sosfiltfilt(butter(4, 2300 / (SR / 2), "high", output="sos"), y); n = len(y); y *= np.minimum(1, np.arange(n) / (.004 * SR)) * np.minimum(1, (n - np.arange(n)) / (.30 * SR)); put(y / np.abs(y).max() * .8, ["-c:a", "libmp3lame", "-q:a", "3"], OUT + "flutter.mp3"); print("flutter.mp3", os.path.getsize(OUT + "flutter.mp3"))
