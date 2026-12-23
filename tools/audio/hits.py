"""Everything the car touches: stone, hedges, trees, metal, glass, landings, gear changes, starting up, and wheat brushing past. Layered from real CC0 recordings.
usage: uv run --with numpy --with scipy tools/audio/hits.py"""
import subprocess, json, sys, numpy as np
from scipy.signal import butter, sosfiltfilt
SR = 44100; OUT = "public/assets/snd/"; rng = np.random.default_rng(8); BAD = []
def load(n): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f"art/source/{n}.ogg", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float)
def flt(x, lo=None, hi=None, o=2):
    if lo: x = sosfiltfilt(butter(o, lo / (SR / 2), "high", output="sos"), x)
    if hi: x = sosfiltfilt(butter(o, hi / (SR / 2), output="sos"), x)
    return x
rate = lambda x, r: np.interp(np.arange(int(len(x) / r)) * r, np.arange(len(x)), x)
def cut(n, a, sec, r=1., lo=None, hi=None, fade=.04): x = flt(rate(load(n)[int(a * SR): int((a + sec * r) * SR)], r), lo, hi); x = x / (np.abs(x).max() + 1e-9); k = min(int(fade * SR), len(x) // 2); x[-k:] *= np.linspace(1, 0, k) ** 2; e = min(60, len(x)); x[:e] *= np.linspace(0, 1, e); return x
def mix(sec, *parts): # (clip, start in seconds, level)
    y = np.zeros(int(sec * SR))
    for x, at, g in parts: i = int(at * SR); n = min(len(x), len(y) - i); y[i: i + n] += x[:n] * g
    return y
def shot(name, x, peak, harsh=34):
    x = x[: np.nonzero(np.abs(x) > np.abs(x).max() * .003)[0][-1] + 1].copy(); n = min(len(x) // 4, int(.15 * SR)); x[-n:] *= np.linspace(1, 0, n) ** 2; x = np.tanh(x / np.abs(x).max() * 1.25); x = x / np.abs(x).max() * peak; f = np.fft.rfftfreq(len(x), 1 / SR); S = np.abs(np.fft.rfft(x)) ** 2; h = S[(f > 2000) & (f < 5000)].sum() / S.sum() * 100; c = (f * S).sum() / S.sum()
    if h > harsh: BAD.append((name, round(h)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "128k", OUT + name + ".mp3"], input=x.astype(np.float32).tobytes(), check=True); print(f"  {name:8} {len(x) / SR:4.2f}s  centre {c:5.0f} Hz  2-5k {h:4.1f}%")
A, B = "audio/", "audio2/"; low = lambda r=1.1, hi=220: cut(A + "boom_far2", 0, .7, r, 35, hi, .3); st = [(.18, .25), (1.70, .3), (4.65, .3), (6.22, .25), (8.29, .25), (10.09, .5), (11.68, .25), (13.22, .4)]
# a dry-stone wall: a deep blow, big stones knocking together, then loose ones settling
for k in range(2):
    s = [cut(B + "1022", *st[i], r=rng.uniform(.55, .8), lo=70, hi=3200) for i in rng.permutation(8)[:5]]; t = [cut(B + "1022", *st[i], r=rng.uniform(.95, 1.35), lo=150, hi=4200) for i in rng.integers(0, 8, 9)]
    shot(f"wall{k}", mix(1.5, (low(.9), 0, 1.0), (s[0], .0, .9), (s[1], .035, .8), (s[2], .08, .7), (s[3], .15, .55), (s[4], .24, .45), *[(q, .22 + .95 * (i / 9) ** .8 + rng.uniform(0, .06), .42 * (1 - i / 11)) for i, q in enumerate(t)]), .85)
# a hedge: twigs snapping inside a rush of leaves
for k in range(2): shot(f"hedge{k}", mix(1.0, (cut(B + "1843", [3.85, 2.1][k], .42, .72, 180, 2600, .2), 0, 1.), (cut(B + "2889", [.07, 2.36][k], .34, .6, 180, 2400, .2), .05, .5), (cut(B + "1301", [4.06, 8.56][k], .26, .7, 250, 4000), .02, .55), (cut(B + "1300", .17, .12, .62 + .2 * k, 250, 4000), .05, .5), (cut(B + "1299", 3.94, .12, .7, 250, 3800), .16, .3), (low(1.5, 160), 0, .42)), .6)
# metal: bodywork, not cutlery. Heavy ones get the weight of a door slamming, and glass
door = cut(B + "1276", 2.95, .30, .75, 40, 1800, .12); slam = cut(B + "0655", .20, .25, .8, 35, 500, .1)
shot("crash0", mix(1.0, (low(1.0), 0, .9), (slam, 0, .8), (door, .004, .9), (cut(B + "1776", .05, .5, .55, 120, 2600, .3), .01, .55), (cut(B + "1774", .10, .4, .6, 120, 2400, .25), .03, .4)), .9)
shot("crash1", mix(1.5, (low(.75), 0, 1.), (slam, 0, 1.), (door, .003, 1.), (cut(B + "1777", .06, .4, .45, 90, 2400, .3), .006, .8), (cut(B + "1774", .10, .5, .48, 100, 2200, .3), .05, .55), (cut(B + "0148", .03, .8, .85, 900, 6000, .4), .03, .22), (cut(B + "0771", 1.95, .35, .8, 700, 5200, .2), .28, .14)), .95)
shot("scrape", mix(.7, (cut(B + "1776", .08, .5, .42, 110, 2000, .3), 0, .8), (door, 0, .45), (low(1.3, 180), 0, .35)), .6)
shot("tree", mix(.9, (low(.85), 0, 1.), (cut(B + "0536", .17, .2, .42, 60, 2200, .1), 0, .9), (cut(B + "0536", 2.42, .2, .55, 80, 2600, .1), .02, .4), (cut(B + "1299", 1.12, .12, .5, 150, 3000), .05, .35), (cut(B + "1843", 6.0, .5, .65, 250, 3600, .3), .10, .35)), .9)
# a real crash: a recorded one, sheet metal folding with pieces raining down after it, over the weight of the blow. Then window glass going to crumbs
C = "audio3/"; shot("crunch0", mix(1.2, (low(1.0), 0, .8), (slam, 0, .7), (cut(C + "crash_debris", .98, .95, .92, 60, 6000, .4), 0, 1.), (cut(B + "1777", .06, .4, .6, 90, 2400, .3), .004, .45)), .85, 45)
shot("crunch1", mix(2.1, (low(.7), 0, 1.), (slam, 0, 1.), (door, .003, .8), (cut(C + "crash_debris", 5.28, 1.7, .80, 45, 6500, .8), 0, 1.), (cut(B + "1777", .06, .4, .45, 90, 2400, .3), .006, .6), (cut(C + "glass_axe", 0, 1.2, .9, 500, 7000, .6), .05, .20)), .95, 45)
shot("glass0", mix(1.1, (cut(C + "glass_car", 0, .85, .95, 350, 9000, .3), 0, 1.), (cut(C + "glass_axe", .1, .8, 1.1, 900, 9000, .5), .10, .35)), .7, 80); shot("glass1", mix(1.3, (cut(C + "glass_small", 1.28, 1.1, 1., 350, 9000, .5), 0, 1.), (cut(C + "glass_axe", .3, .7, 1., 900, 9000, .5), .16, .3)), .7, 80)
# landing: springs and earth
shot("land", mix(.7, (low(1.15, 170), 0, 1.), (cut(B + "1838", .86, .2, .6, 45, 1500, .1), 0, .7), (slam, .012, .6), (cut(B + "0971", .30, .2, .8, 60, 900, .1), .02, .35)), .85)
shot("shift", mix(.22, (cut(B + "0971", 4.40, .12, 1.25, 80, 1500, .05), 0, .9), (cut(B + "0540", 6.28, .04, .7, 300, 3000, .02), .004, .25)), .5)
shot("post", mix(.45, (cut(B + "0536", 4.72, .12, .8, 120, 2600, .06), 0, .9), (low(1.6, 200), 0, .7), (cut(B + "1774", .1, .2, .9, 200, 2400, .12), .01, .2)), .7)
for k in range(3): shot(f"clod{k}", cut(B + "0085", [.10, 1.24, 3.92][k], .24, .62, 90, 2000, .12), .5)
# nitro: gas rushing through a pipe, over a low push
hiss = cut(B + "0043", .10, .60, .55, 350, 4200, .4); shot("nitro", mix(1.5, (cut(A + "whoosh_5", 0, .5, .42, 60, 1800, .3), 0, 1.), (low(.8, 140), 0, .7), (hiss, .03, .35), (cut(A + "whoosh_9", 0, .36, .34, 50, 1200, .3), .05, .6)), .75)
# starting up: the starter motor turning, then the engine catching. Found by listening for the moment the level jumps after the cranking
x = load(B + "0872"); h = int(.05 * SR); e = np.array([np.sqrt(np.mean(x[i: i + h] ** 2)) for i in range(0, len(x) - h, h)]); a = int(9.4 / .05); g = e[a: a + 80]; print("  start: level every 0.1 s from 9.4 s:", (g[::2] / g.max()).round(2).tolist()); shot("start", cut(B + "0872", 9.50, 3.4, 1., 45, 3800, .9), .75)
# wheat and tall grass against the bodywork: short real swishes, scattered so thickly that they become one steady rush
w = [cut(B + n, a, s, r, 260, 4600, .12) for n, a, s in (("1843", 1.0, .43), ("1843", 2.1, .43), ("1843", 3.87, .41), ("1844", 6.2, .41), ("1844", 3.22, .24), ("1844", 5.66, .24)) for r in (.62, .8, 1.)]; N = int(5.6 * SR); y = np.zeros(N)
for i in range(150): q = w[rng.integers(len(w))] * rng.uniform(.4, 1.); n = len(q); q = q * np.hanning(n); np.add.at(y, (int(i / 150 * N + rng.uniform(0, 900)) + np.arange(n)) % N, q)
y = y * 10 ** (-24 / 20) / np.sqrt(np.mean(y ** 2)); z = np.concatenate([y, y]); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "128k", OUT + "wheat.mp3"], input=np.tanh(z).astype(np.float32).tobytes(), check=True); L = json.load(open(OUT + "index.json")); L["wheat"] = N / SR; json.dump(L, open(OUT + "index.json", "w")); print("  wheat    loop", round(N / SR, 2), "s"); print("too harsh:", BAD or "none"); sys.exit(1 if BAD else 0)
