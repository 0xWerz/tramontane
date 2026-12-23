"""The air of the valley for each season, hour and weather: wind in bare branches, wind over open winter ground, rain outside and on the roof, crickets, owls, robins and crows.
Wind and rain must never be mistaken for each other. Rain and dry leaves are hiss (a third of their sound is above 2 kHz); wind in bare trees and over grass is a low rush (almost nothing is), so each bed is checked for that here.
usage: uv run --with numpy --with scipy tools/audio/weather.py"""
exec(open("tools/audio/world.py").read().split('print("tyres")')[0]) # the same cutting, filtering, looping and saving
subprocess_run = subprocess.run
def run(a, **k): return subprocess_run(a, **({} if "input" in k else {"stdin": subprocess.DEVNULL}), **k)
subprocess.run = run; A2 = "art/source/audio2/"
def hiss(x): x = np.atleast_2d(x).mean(0); S = np.abs(np.fft.rfft(x)) ** 2; f = np.fft.rfftfreq(len(x), 1 / SR); return S[f > 2000].sum() / S[f > 60].sum() * 100
def bed(name, x, sec, xf, rms, least, most, note, kb=128): y = loop(x, sec, xf); h = hiss(y); assert least <= h <= most, f"{name}: {h:.0f}% hiss, wanted {least} to {most}"; save_loop(name, y, rms, kb, f"{h:4.1f}% above 2 kHz. {note}")
gusty = lambda x, sec, a, b: (lambda e, n: max(range(int(a * 4), int(b * 4) - n, 4), key=lambda i: e[i: i + n].std() / e[i: i + n].mean() - 2 * abs(e[i: i + 12].mean() - e[i + n - 12: i + n].mean()) / e[i: i + n].mean()) / 4)(env(x, 400)[:: SR // 4], int(sec * 4)) # the stretch whose gusts come and go most, and which ends as loud as it began
print("wind")
b = flt(load(A3 + "bare1.ogg")[0], 140, 5000); a = gusty(b, 41, 4, 150); bed("bare", cut(b, a, 41), 38, 3, -25, 0, 6, f"wind in bare branches, from {a:.0f}s")
g = np.array([flt(c, 110, 4000) for c in load(A3 + "bare_storm2.ogg", 2)]); a = gusty(g.mean(0), 47, 4, 280); bed("gale", cut(g, a, 47), 44, 3, -24, 0, 6, f"a storm through bare trees, force 7, in stereo, from {a:.0f}s", 160)
w = np.array([flt(c, 100, 3000) for c in load(A3 + "winterwind.ogg", 2)]); a = gusty(w.mean(0), 43, 3, 132); bed("air", cut(w, a, 43), 40, 3, -28, 0, 6, f"winter wind over open ground, in stereo, from {a:.0f}s", 160)
print("rain")
r = np.array([flt(c, 220, 12000) for c in load(A2 + "1019.ogg", 2)]); a = steady(r.mean(0), 5, 145, 33); bed("rain", cut(r, a, 33), 30, 3, -25, 15, 100, f"summer rain on a terrace, in stereo, from {a:.0f}s", 160)
r = flt(load(A2 + "1293.ogg")[0], 120, 9000); a = steady(r, 3, 105, 27); bed("roof", cut(r, a, 27), 25, 2, -24, 0, 30, f"rain on a car roof, heard from inside, from {a:.0f}s")
print("night and winter")
c = flt(load(A2 + "1880.ogg")[0], 1500, 9000); a = steady(c, 5, 145, 33); save_loop("crickets", loop(cut(c, a, 33), 30, 3), -36, note=f"field crickets on a May night, from {a:.0f}s")
for i, s in enumerate(("1763", "1764")): x = flt(load(A2 + s + ".ogg")[0], 300, 3000); e = env(x, 60); on = np.where(e > e.max() * .06)[0]; p = on[0] / SR; q = min(on[-1] / SR, p + 7.5); save_shot(f"owl{i}", cut(x, max(0, p - .1), q - p + .5), .5, f"a tawny owl, {q - p:.1f}s")
for i, s in enumerate(("1667", "1670", "1672")): x = flt(load(A2 + s + ".ogg")[0], 1500, 11000); e = env(x, 60); on = np.where(e > e.max() * .08)[0]; p = on[0] / SR; q = on[on < on[0] + 4 * SR][-1] / SR; save_shot(f"robin{i}", cut(x, max(0, p - .05), q - p + .3), .5, f"a robin, {q - p:.1f}s")
for i, s in enumerate(("3461", "3464")): x = flt(load(A2 + s + ".ogg")[0], 350, 7000); e = env(x, 60); on = np.where(e > e.max() * .08)[0]; p = on[0] / SR; q = on[on < on[0] + 4 * SR][-1] / SR; save_shot(f"crow{i}", cut(x, max(0, p - .05), q - p + .3), .5, f"a crow, {q - p:.1f}s")
json.dump(LEN, open(OUT + "index.json", "w")); print("done")
