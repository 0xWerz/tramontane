"""Tyres, ground, gear lever, handbrake, exhaust pops, the starter, wind in trees, birds, the church bell and the farms: all cut from real recordings (sources in art/source/audio3/sources.json and CREDITS.md).
Nothing is generated: each sound is a stretch of a recording, chosen by measurement (steadiest stretch for loops, sharpest moments for single sounds), filtered and levelled.
usage: uv run --with numpy --with scipy tools/audio/world.py"""
import subprocess, json, sys, numpy as np
from scipy.signal import butter, sosfiltfilt
SR = 44100; OUT = "public/assets/snd/"; A3 = "art/source/audio3/"; A1 = "art/source/audio/"; LEN = json.load(open(OUT + "index.json")); BAD = []
def load(p, ch=1): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float).reshape(-1, ch).T
def flt(x, lo=None, hi=None, o=2):
    if lo: x = sosfiltfilt(butter(o, lo / (SR / 2), "high", output="sos"), x)
    if hi: x = sosfiltfilt(butter(o, min(hi, SR * .49) / (SR / 2), output="sos"), x)
    return x
def env(x, ms=20): n = int(ms / 1000 * SR); return np.sqrt(np.convolve(np.atleast_2d(x).mean(0) ** 2, np.ones(n) / n, "same"))
def steady(x, a, b, sec):
    """Start of the steadiest stretch of the given length between a and b seconds: the one whose loudness wanders least and whose two halves sound most alike."""
    e = env(x, 250)[:: SR // 10]; n = int(sec * 10); best = None
    for i in range(int(a * 10), int(b * 10) - n, 5):
        w = 20 * np.log10(e[i: i + n] + 1e-9); s = w.std() + abs(w[: n // 4].mean() - w[-n // 4:].mean()) - .15 * (w.mean() - 20 * np.log10(np.median(e[int(a * 10): int(b * 10)]) + 1e-9))
        if best is None or s < best[0]: best = (s, i / 10)
    return best[1]
def loop(x, sec, xf):
    x = np.atleast_2d(x); n, f = int(sec * SR), int(xf * SR); o = x[:, :n].copy(); t = np.linspace(0, np.pi / 2, f); o[:, :f] = x[:, :f] * np.sin(t) + x[:, n: n + f] * np.cos(t); return o
def harsh(x): x = np.atleast_2d(x).mean(0); f = np.fft.rfftfreq(len(x), 1 / SR); S = np.abs(np.fft.rfft(x)) ** 2; return S[(f > 2000) & (f < 5000)].sum() / S.sum() * 100, (f * S).sum() / S.sum()
def mp3(name, x, kb=128): x = np.atleast_2d(x); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", str(x.shape[0]), "-i", "-", "-c:a", "libmp3lame", "-b:a", f"{kb}k", OUT + name + ".mp3"], input=x.T.astype(np.float32).tobytes(), check=True)
def save_loop(name, x, rms, kb=128, note=""):
    x = np.atleast_2d(x); x = x * 10 ** (rms / 20) / np.sqrt(np.mean(x ** 2)); x = np.tanh(x / .92) * .92 if np.abs(x).max() > .9 else x; h, c = harsh(x); LEN[name] = x.shape[1] / SR; mp3(name, np.concatenate([x, x], 1), kb); print(f"  {name:8} {x.shape[1] / SR:5.1f}s loop  centre {c:5.0f} Hz  2-5k {h:4.1f}%  {note}")
def save_shot(name, x, peak, note=""):
    x = np.atleast_2d(x).copy(); n = min(x.shape[1] // 4, int(.12 * SR)); x[:, -n:] *= np.linspace(1, 0, n) ** 2; e = min(80, x.shape[1]); x[:, :e] *= np.linspace(0, 1, e); x = x / np.abs(x).max() * peak; h, c = harsh(x); mp3(name, x); print(f"  {name:8} {x.shape[1] / SR:5.2f}s once  centre {c:5.0f} Hz  2-5k {h:4.1f}%  {note}")
def hits(x, n, gap, a=0., b=None, pre=.012):
    """The n sharpest separate moments between a and b seconds, at least gap seconds apart, in time order."""
    e = env(x, 6); b = b or len(e) / SR; e = e[int(a * SR): int(b * SR)].copy(); out = []
    for _ in range(n):
        i = int(np.argmax(e));
        if e[i] <= 0: break
        out.append(i / SR + a - pre); e[max(0, i - int(gap * SR)): i + int(gap * SR)] = 0
    return sorted(out)
cut = lambda x, a, sec: np.atleast_2d(x)[:, int(a * SR): int((a + sec) * SR)]
print("tyres")
sq = flt(load(A3 + "sq4.ogg")[0], 320, 7500); save_loop("slide", loop(cut(sq, 2.9, 11.2), 10.2, .8), -22, note="a real car held in a slide round the microphone")
parts = [cut(flt(load(A3 + n + ".ogg")[0], 300, 7000), a, s)[0] for n, a, s in (("hb1", 7.8, 1.65), ("hb3", 7.5, 1.55), ("hb4", 5.3, 1.8))]; parts = [p / np.sqrt(np.mean(p ** 2)) for p in parts]; f = int(.22 * SR); y = parts[0]
for p in parts[1:]: t = np.linspace(0, np.pi / 2, f); y = np.concatenate([y[:-f], y[-f:] * np.cos(t) + p[:f] * np.sin(t), p[f:]])
save_loop("howl", loop(y, len(y) / SR - .3, .28), -23, note="three handbrake turns end to end")
print("ground")
d = load(A3 + "dirt.ogg")[0]; a = steady(flt(d, 80, 6000), 6, 88, 13.5); save_loop("road", loop(cut(flt(d, 70, 5200), a, 13.5), 12, 1.2), -23, note=f"tyre on tarmac, microphone at the wheel, from {a:.0f}s")
a = steady(flt(d, 80, 6000), 110, 312, 10.5); save_loop("grass", loop(cut(flt(d, 90, 3600), a, 10.5), 9, 1.2), -23, note=f"tyre on a rough earth road, from {a:.0f}s")
print("air and trees")
w = flt(load(A1 + "wind_tree.ogg")[0], 180, 9000); p = flt(load(A3 + "poplar.ogg")[0], 900, 11000); p = p / np.sqrt(np.mean(p ** 2)) * np.sqrt(np.mean(w ** 2)); n = int(46 * SR); a0 = int(6 * SR); m = w[a0: a0 + n] + .45 * np.resize(p, n); save_loop("trees", loop(m, 42, 3), -26, note="wind gusting in a tree, with poplar leaves")
g = flt(load(A1 + "wind_grass.ogg")[0], 150, 6000); a = steady(g, 3, 82, 34); save_loop("air", loop(cut(g, a, 34), 31, 2.5), -30, note=f"wind over open grass, from {a:.0f}s")
b = load(A1 + "dawn.ogg", 2); b = np.array([flt(c, 1100, 11000) for c in b]); a = steady(b, 10, 360, 60); save_loop("birds", loop(cut(b, a, 60), 56, 3), -33, 160, note=f"birdsong in stereo, from {a:.0f}s")
print("farm and church")
h = flt(load(A3 + "hens.ogg")[0], 350, 8000); save_loop("hens", loop(cut(h, 1.4, 10), 8.6, 1.2), -30, note="hens")
dg = flt(load(A3 + "dog2.ogg")[0], 420, 6000); t = hits(dg, 2, 2.5); [save_shot(f"dog{i}", cut(dg, q - .08, 1.5), .6, f"barks at {q:.1f}s") for i, q in enumerate(t)]
bl = load(A3 + "bell2.ogg")[0]; t = hits(flt(bl, 300, 6000), 10, 1.2, 10, 40); last = t[-1]; save_shot("bell", cut(flt(bl, 180, 9000), last - .02, 9.5), .8, f"the last stroke of ten, at {last:.1f}s, with its whole ring; strokes {np.diff(t).mean():.2f}s apart")
print("car")
lv = flt(load(A3 + "lever.ogg")[0], 70, 7000); t = hits(lv, 14, .6, 2, 60); e = [np.abs(cut(lv, q, .3)).max() for q in t]; pick = [t[i] for i in np.argsort(e)[-8:-2]]; [save_shot(f"lever{i}", cut(lv, q - .01, .34), .55, f"at {q:.1f}s") for i, q in enumerate(sorted(pick)[:4])]
hb = flt(load(A3 + "handbrake.ogg")[0], 150, 9000); ev = env(hb, 120); t = hits(hb, 30, .12); grp = [[t[0]]]
for q in t[1:]: grp[-1].append(q) if q - grp[-1][-1] < .45 else grp.append([q])
pulls = [g for g in grp if len(g) >= 4]; clicks = [g for g in grp if len(g) <= 2]; g = max(pulls, key=len) if pulls else grp[0]; save_shot("hand0", cut(hb, g[0] - .03, g[-1] - g[0] + .3), .5, f"handbrake pulled: {len(g)} clicks of the ratchet at {g[0]:.1f}s"); c = clicks[len(clicks) // 2] if clicks else grp[-1]; save_shot("hand1", cut(hb, c[0] - .02, .3), .4, f"handbrake let go at {c[0]:.1f}s")
al = flt(load(A3 + "antilag.ogg")[0], 130, 8000); t = hits(al, 10, .09); e = [np.abs(cut(al, q, .1)).max() for q in t]; o = [t[i] for i in np.argsort(e)[::-1][:4]]; [save_shot(f"pop{i}", cut(al, q - .006, .17), .7, f"a real exhaust bang at {q:.2f}s") for i, q in enumerate(sorted(o)[:3])]
st = load(A3 + "v6start.ogg")[0]; e = env(st, 30); i0 = int(np.argmax(e > e.max() * .08)) / SR; x = cut(flt(st, 40, 6000), i0 - .05, 2.6).copy(); k = int(1.5 * SR); x[:, k:] *= np.linspace(1, 0, x.shape[1] - k) ** 1.5; save_shot("start", x, .75, f"this car's own starter, from {i0:.2f}s")
json.dump(LEN, open(OUT + "index.json", "w")); print("done")
