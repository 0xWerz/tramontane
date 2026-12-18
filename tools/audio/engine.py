"""The engine, from one real car: a 3.2 litre six recorded at its exhaust (Evan Boyerman, CC BY 4.0).
Every engine cycle (two turns of the crank) in the recordings is found, lined up with all the others and stored at one fixed length, sorted into pulling (throttle open) and coasting (throttle shut).
The game plays real consecutive cycles picked at the current revs, so nothing is pitched far and nothing loops.
usage: uv run --with numpy --with scipy tools/audio/engine.py [check]"""
import os, sys, json, subprocess, numpy as np
from scipy.signal import resample_poly, butter, sosfiltfilt
sys.path.insert(0, "tools/audio"); from cycles import load, band, chain, SR; from pitch import track
N = 2048; A = "art/source/audio3/"; OUT = "public/assets/snd/"; WORK = "art/work/engine/"  # in-between results, for engine_sim.py
#        file      from   to     pulling  rough firing rate (time, Hz) where the tracker needs telling
SEG = [("v6fast", 7.15, 11.30, 1, None), ("v6fast", 11.55, 16.00, 1, None), ("v6fast", 16.25, 22.60, 1, None), ("v6fast", 4.65, 6.95, 1, None), ("v6fast", .25, 4.40, 1, None),
       ("v6town", 1.00, 3.70, 1, None), ("v6town", 4.70, 7.30, 1, None), ("v6town", 8.10, 11.00, 1, None),
       ("v6fast", 58.40, 77.50, 0, None), ("v6rev", 1.25, 4.30, 0, ((1.25, 250), (1.5, 232), (2.0, 196), (2.5, 165), (3.0, 128), (3.5, 100), (4.0, 75), (4.3, 62))),
       ("v6town", 3.75, 4.60, 0, None), ("v6town", 7.35, 7.95, 0, None), ("v6town", 27.80, 29.00, 0, None), ("v6idle", 2.0, 20.0, 2, None)]
cache = {}
def src(n):
    if n not in cache: cache[n] = load(A + n + ".ogg")
    return cache[n]
def cut(x, marks):
    """Each cycle between consecutive marks, stretched or squeezed to N samples."""
    a = int(marks[0]) - 64; b = int(marks[-1]) + 64; up = resample_poly(x[a: b], 4, 1); rows = []
    for m0, m1 in zip(marks[:-1], marks[1:]): pos = (m0 - a + (m1 - m0) * np.arange(N) / N) * 4; rows.append(np.interp(pos, np.arange(len(up)), up))
    return np.array(rows)
def runs_of(name, t0, t1, guide):
    x = src(name); pad = int(.4 * SR); i0 = max(0, int(t0 * SR) - pad); seg = x[i0: int(t1 * SR) + pad]
    if guide is None: t, f, _, _ = track(seg, lo=30.)
    else: g = np.array(guide); t = np.arange(0, len(seg) / SR, .01); f = np.interp(t + i0 / SR, g[:, 0], g[:, 1])
    rep = 2 / f  # one bank fires every second firing; chain() takes three of those as the cycle
    return x, [r for r in chain(x, t + i0 / SR, rep, t0, t1, tol=.035 if guide is None else .09)]
def anchor(x, marks):
    """Moves every cycle start so the firing note (six per cycle, the strongest thing in the sound) begins at the same point of its swing in every cycle. That is what lets any cycle fade into any other without the two fighting."""
    marks = marks.copy()
    for _ in range(3):
        L = np.diff(marks); ph = np.unwrap(np.angle(np.fft.rfft(cut(x, marks), axis=1)[:, 6])); ph -= 2 * np.pi * np.round(np.median(ph[:5]) / (2 * np.pi)); w = min(len(ph) // 2 * 2 - 1, 15); k = np.hanning(w + 2)[1:-1]; ph = np.convolve(np.pad(ph, w // 2, mode='edge'), k / k.sum(), 'valid') if w >= 3 else ph; d = -ph / (2 * np.pi * 6); marks[:-1] += d * L; marks[-1] += d[-1] * L[-1]  # only the slow drift is taken out: single cycles really do wander, and that is left alone
    return marks
def sixth(rows, rpm, pool, prpm):
    """Which of the six firings a run starts on: the one that makes its cycles most like the pool's at the same revs. Returns the choice, how alike, and how much better than the next best."""
    sc = np.zeros(6); idx = np.arange(0, len(rows), max(1, len(rows) // 80))
    for i in idx:
        k = np.argsort(np.abs(np.log(prpm / rpm[i])))[:5]; F = np.fft.rfft(rows[i])
        for j in k: c = np.fft.irfft(np.fft.rfft(pool[j]) * np.conj(F), N) / (np.linalg.norm(rows[i]) * np.linalg.norm(pool[j]) + 1e-12); sc += [max(c[int(round(q * N / 6)) % N], c[(int(round(q * N / 6)) + 1) % N], c[(int(round(q * N / 6)) - 1) % N]) for q in range(6)]
    sc /= len(idx) * 5; o = np.argsort(sc)[::-1]; return int(o[0]), sc[o[0]], sc[o[0]] - sc[o[1]]
tab = {1: [], 0: []}; pool = None; prpm = None; report = []
for name, t0, t1, kind, guide in SEG:
    x, runs = runs_of(name, t0, t1, guide)
    for marks in runs:
        marks = anchor(x, marks); marks = marks[marks + 9000 < len(x)]; L = np.diff(marks); rpm = 120 * SR / L; rows = cut(x, marks); q = gap = 1.
        if pool is not None:
            s, q, gap = sixth(rows, rpm, pool, prpm)
            if s: mk = marks[:-1] + s / 6 * L; marks = np.append(mk, mk[-1] + L[-1]); marks = anchor(x, marks); L = np.diff(marks); rpm = 120 * SR / L; rows = cut(x, marks)
        adj = np.mean([np.corrcoef(rows[i], rows[i + 1])[0, 1] for i in range(len(rows) - 1)])
        report.append(f"  {name:7} {t0:6.2f}-{t1:6.2f} {'pull' if kind == 1 else 'coast' if kind == 0 else 'idle'}  {len(rows):4d} cycles  {rpm.min():5.0f}-{rpm.max():5.0f} rpm  neighbours alike {adj:.2f}  like the rest {q:.2f} (next best choice {gap:.2f} worse)")
        if kind == 1 or pool is None: pool = rows if pool is None else np.concatenate([pool, rows]); prpm = rpm if prpm is None else np.concatenate([prpm, rpm])
        for k in ((1, 0) if kind == 2 else (kind,)): tab[k].append((rows, rpm, kind == 2))
print("\n".join(report))
def level(rows): return np.sqrt((rows ** 2).mean(1))
def bands(rows, rpm, edges):
    """Energy in each band of real frequency, cycles being all one length here."""
    F = np.abs(np.fft.rfft(rows, axis=1)) ** 2; e = np.zeros(len(edges) - 1)
    for f, q in zip(F, rpm): hz = np.arange(len(f)) * q / 120; e += np.histogram(hz, edges, weights=f)[0]
    return e / len(rows)
# the free rev was recorded with another microphone mix: it is given the tone of the exhaust microphone, measured where the two overlap, so coasting down does not change voice half way
edges = 25 * 2 ** (np.arange(0, 19) / 2); ref = tab[0][0]; m = ref[1] > 1880; want = bands(ref[0][m], ref[1][m], edges)
revs = [i for i, sg in enumerate(SEG) if 0]; ri = [i for i, (r, q, idle) in enumerate(tab[0]) if not idle and q.max() > 2600]; low = np.concatenate([tab[0][i][0][tab[0][i][1] < 2700] for i in ri]); lowq = np.concatenate([tab[0][i][1][tab[0][i][1] < 2700] for i in ri]); have = bands(low, lowq, edges)
g = np.sqrt((want + 1e-12) / (have + 1e-12)); g = np.clip(g / np.median(g[4:12]), 10 ** (-10 / 20), 10 ** (12 / 20)); g = np.convolve(np.pad(g, 1, mode="edge"), [.25, .5, .25], "valid"); mid = np.sqrt(edges[:-1] * edges[1:]); print("free rev matched to the exhaust microphone, dB per band from 30 Hz up:", " ".join(f"{20 * np.log10(v):+.0f}" for v in g))
for i in ri:
    rows, q, idle = tab[0][i]; F = np.fft.rfft(rows, axis=1)
    for k in range(len(rows)): F[k] *= np.interp(np.log(np.maximum(np.arange(F.shape[1]) * q[k] / 120, 1)), np.log(mid), g)
    tab[0][i] = (np.fft.irfft(F, N, axis=1), q, idle)
for k, nm in ((1, "pull"), (0, "coast")):
    v = []
    for a, (ra, qa, _) in enumerate(tab[k]):
        for b, (rb, qb, _) in enumerate(tab[k]):
            if a >= b: continue
            for i in range(0, len(ra), 3):
                j = int(np.argmin(np.abs(qb - qa[i])))
                if abs(qb[j] / qa[i] - 1) < .012: v.append(np.corrcoef(ra[i], rb[j])[0, 1])
    print(f"{nm}: cycles from different takes at the same revs are alike {np.mean(v):.2f} on average, {np.percentile(v, 15):.2f} at worst ({len(v)} pairs)")
# one loudness law for each table: how loud this engine really is at each speed, taken from the hard pulls and the long coast-down, so cycles from different takes sit at the same level
on = np.concatenate([r for r, _, i in tab[1] if not i]); onr = np.concatenate([q for _, q, i in tab[1] if not i]); fit = np.polyfit(np.log(onr[: sum(len(r) for r, _, _ in tab[1][:3])]), 20 * np.log10(level(on[: sum(len(r) for r, _, _ in tab[1][:3])])), 1); law = lambda q: 10 ** (np.polyval(fit, np.log(q)) / 20)
out = {}; pcm = []; at = 0
for k, nm in ((1, "pull"), (0, "coast")):
    R = []; Q = []; E = []
    for rows, rpm, idle in tab[k]:
        if idle: rows = rows[: 70 if k == 0 else 30]; rpm = np.full(len(rows), 1180. if k == 0 else 1300.)  # the tick-over is filed just under the slowest real cycles so it is what plays at rest
        want = law(rpm) * (1 if k == 1 else 10 ** (-(5 + 4 * np.clip((rpm - 1200) / 3000, 0, 1)) / 20)); g = (want / level(rows)) ** .85; R.append(rows * g[:, None]); Q.append(rpm); e = np.ones(len(rows), int); e[-1] = 0; E.append(e)
    R = np.concatenate(R); Q = np.concatenate(Q); E = np.concatenate(E); out[nm] = {"at": at, "n": len(R), "rpm": [int(round(q)) for q in Q], "next": "".join(map(str, E))}; pcm.append(R); at += len(R); print(f"{nm}: {len(R)} cycles, {Q.min():.0f}-{Q.max():.0f} rpm, level {20 * np.log10(level(R).min()):.0f} to {20 * np.log10(level(R).max()):.0f} dB")
P = np.concatenate(pcm); pk = np.abs(P).max(); P = P / pk * .89; out["n"] = N; out["rate"] = SR; os.makedirs(WORK, exist_ok=True); np.save(WORK + "table.npy", P.astype(np.float32)); json.dump(out, open(WORK + "table.json", "w"))
if len(sys.argv) < 2:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "flac", "-sample_fmt", "s16", "-compression_level", "8", OUT + "engine.flac"], input=P.astype(np.float32).tobytes(), check=True); json.dump(out, open(OUT + "engine.json", "w")); import os; print(f"engine.flac {os.path.getsize(OUT + 'engine.flac') / 1e6:.1f} MB, {len(P)} cycles")
