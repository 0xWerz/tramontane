"""Engine: cuts single firing strokes out of real recordings and lays them back at fixed pitches, so each loop is seamless and never repeats a stroke in order.
Everything else: filtered, looped field recordings. Writes public/assets/snd/*.mp3 and fails if anything is harsh.
Superseded on 2026-12-17: the engine now comes from engine.py and the road, ground, birds, pops and starter from world.py. If this is ever run again, run those two after it."""
import subprocess, os, glob, sys, numpy as np
from scipy.signal import butter, sosfiltfilt, lfilter
SR = 44100; A = "art/source/audio/"; OUT = "public/assets/snd/"; os.makedirs(OUT, exist_ok=True); rng = np.random.default_rng(3); BAD, LEN = [], {}
def load(n, ch=1): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f"{A}{n}.ogg", "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float).reshape(-1, ch).T
def flt(x, lo=None, hi=None, o=2):
    if lo: x = sosfiltfilt(butter(o, lo / (SR / 2), "high", output="sos"), x)
    if hi: x = sosfiltfilt(butter(o, min(hi, SR * .49) / (SR / 2), output="sos"), x)
    return x
def dip(x, f, db, q=.9): g = 10 ** (db / 40); w = 2 * np.pi * f / SR; al = np.sin(w) / 2 / q; return lfilter([1 + al * g, -2 * np.cos(w), 1 - al * g], [1 + al / g, -2 * np.cos(w), 1 - al / g], x)
def save(name, x, rms, kb=128):
    x = np.atleast_2d(x); x = x * 10 ** (rms / 20) / np.sqrt(np.mean(x ** 2)); pk = np.abs(x).max(); x = np.tanh(x / .92) * .92 if pk > .9 else x; f = np.fft.rfftfreq(x.shape[1], 1 / SR); S = np.abs(np.fft.rfft(x.mean(0))) ** 2 * np.where(f > 1500, 2.5, 1) * (f > 50); h = S[(f > 2000) & (f < 5000)].sum() / S.sum() * 100; c = (f * S).sum() / S.sum(); BAD.append((name, round(h))) if h > 30 and rms > -30 else None
    LEN[name] = x.shape[1] / SR
    # loops are written twice over, so the encoder's padding falls outside the part that is played
    y = np.concatenate([x, x], 1); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", str(x.shape[0]), "-i", "-", "-c:a", "libmp3lame", "-b:a", f"{kb}k", OUT + name + ".mp3"], input=y.T.astype(np.float32).tobytes(), check=True); print(f"  {name:9} {x.shape[1] / SR:5.2f}s loop  centre {c:5.0f} Hz  2-5k {h:4.1f}%")
def strokes(n, lo, hi): # pitch marks one firing period apart, found by following the waveform's own repetition
    x = flt(load(n)[0], 28, 7000); b = flt(x, 30, hi * 1.3); hop = int(.02 * SR); w = int(3.2 * SR / lo); out = []; prev = 0; t = w
    while t < len(x) - 2 * w:
        s = b[t - w // 2: t + w // 2]; s = s - s.mean(); F = np.fft.rfft(s * np.hanning(len(s)), 2 * len(s)); ac = np.fft.irfft(np.abs(F) ** 2)[: len(s)]; a0 = ac[0] + 1e-12; k0, k1 = int(SR / hi), min(int(SR / lo), len(ac) - 1); seg = ac[k0:k1] / a0; k = k0 + int(np.argmax(seg))
        if seg.max() < .42 or a0 < 1e-3: t += hop; prev = 0; continue
        p = k; m = t - p // 2 + int(np.argmax(b[t - p // 2: t + p // 2])); g = x[m - p: m + p]
        if len(g) == 2 * p and np.abs(g).max() > .02: out.append((SR / p, g / (np.sqrt(np.mean(g ** 2)) + 1e-9)))
        t = m + p
    return out
bank = [];
for n, lo, hi in (("muffler_acc", 34, 110), ("muffler_move1", 34, 120), ("engine2", 34, 170), ("motor1", 36, 150), ("aston", 90, 230)): s = strokes(n, lo, hi); bank += [(f, g, n) for f, g in s]; print(f"  {n}: {len(s)} strokes, {min((f for f, _ in s), default=0):.0f}-{max((f for f, _ in s), default=0):.0f} Hz")
F0 = np.array([b[0] for b in bank]); print("engine")
for i, T in enumerate((42, 58, 80, 110, 150, 205, 270, 345)):
    want = T if T <= 170 else 150 + (T - 170) * .15; near = np.argsort(np.abs(np.log(F0 / want)))[:260]; N = int(round(2.6 * T / 6) * 6); P = SR / T; L = int(round(N * P)); y = np.zeros(L); last = []
    cyl = 1 + rng.normal(0, .07, 6); off = rng.normal(0, .012, 6) # six cylinders that are not quite identical: that unevenness is the engine's voice
    for k in range(N):
        c = rng.choice([q for q in near[rng.integers(0, len(near), 12)] if q not in last] or near); last = (last + [c])[-30:]; g = bank[c][1]; m = int(round(2 * P)); e = np.interp(np.linspace(0, len(g) - 1, m), np.arange(len(g)), g) * np.hanning(m) * cyl[k % 6] * rng.normal(1, .045); at = int(round((k + off[k % 6]) * P)); np.add.at(y, (at + np.arange(m)) % L, e)
    z = np.tile(y, 3); z = flt(z, 34, 1500 + T * 13); z = dip(z, 2600, -4); z = z + .35 * flt(z, None, T * 1.6); save(f"e{i}", z[L: 2 * L], -17)
def loop(x, sec, xf=1.2): n, f = int(sec * SR), int(xf * SR); o = x[:, :n].copy(); t = np.linspace(0, np.pi / 2, f); o[:, :f] = x[:, :f] * np.sin(t) + x[:, n:n + f] * np.cos(t); return o
two = lambda n, a, sec, fn, gap=7.: np.array([fn(load(n)[0][int((a + d) * SR):][: int((sec + 2) * SR)]) for d in (0, gap)])
print("everything else"); save("road", loop(two("interior80", 6, 14, lambda x: flt(x, 45, 900)), 14), -22); save("wind", loop(two("wind_car", 4, 16, lambda x: dip(flt(x, 120, 2400), 1800, -3)), 16), -24); save("grass", loop(two("gravel", 2, 6, lambda x: flt(x, 140, 2600), 5.), 6), -24)
sq = flt(load("screech2")[0], 240, 3000); e = np.sqrt(np.convolve(sq ** 2, np.ones(2205) / 2205, "same")); a = int(np.argmax(np.convolve(e, np.ones(int(.8 * SR)), "valid"))); sq = sq[a: a + int(1.5 * SR)]; sq = sq / (np.sqrt(np.convolve(sq ** 2, np.ones(4410) / 4410, "same")) + .02); save("squeal", loop(dip(sq, 2400, -8)[None], .95, .35), -25)
save("birds", loop(two("country_a" if len(load("country_a")[0]) > 40 * SR else "birds_a", 2, 24, lambda x: dip(flt(x, 300, 9000), 3600, -5), 9.), 24, 2.), -33, 144); 
def shot(name, x, peak): # one-shots: trimmed, faded, never looped
    x = x[: np.nonzero(np.abs(x) > np.abs(x).max() * .004)[0][-1] + 1]; n = min(len(x) // 3, int(.12 * SR)); x[-n:] *= np.linspace(1, 0, n) ** 2; x = x / np.abs(x).max() * peak; subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "libmp3lame", "-b:a", "128k", OUT + name + ".mp3"], input=x.astype(np.float32).tobytes(), check=True); print(f"  {name:9} {len(x) / SR:5.2f}s once")
rate = lambda x, r: np.interp(np.arange(int(len(x) / r)) * r, np.arange(len(x)), x)
bm, far = load("boom")[0], load("boom_far2")[0]
for i, r in enumerate((1.9, 2.3, 2.8)): shot(f"pop{i}", flt(rate(bm, r), 90, 3400) + .4 * flt(rate(far, r * 1.2), 60, 900)[: len(rate(bm, r))] if len(rate(far, r * 1.2)) >= len(rate(bm, r)) else flt(rate(bm, r), 90, 3400), .7)
shot("thump", flt(rate(far, 1.25), 45, 1500), .8); shot("pass0", flt(load("whoosh_9")[0], 160, 2600), .6); shot("pass1", flt(load("whoosh_5")[0], 120, 2200), .6)
import json; json.dump(LEN, open(OUT + "index.json", "w")); print("too harsh:", BAD or "none"); sys.exit(1 if BAD else 0)
