"""Plays the engine table the way the game does, along a made-up drive, and writes it out with its spectrum so the result can be inspected. The same steps, line for line, run in the game's audio thread.
usage: uv run --with numpy --with scipy --with matplotlib tools/audio/engine_sim.py out.wav"""
import sys, json, subprocess, numpy as np
S = "art/work/engine/"; T = np.append(np.load(S + "table.npy").astype(float).reshape(-1), np.zeros(8)); M = json.load(open(S + "table.json")); N = M["n"]; SR = 48000; K = .85; rng = np.random.default_rng(1)
class Layer:
    def __init__(s, m): s.at = m["at"]; s.rpm = np.array(m["rpm"], float); s.next = np.array([c == "1" for c in m["next"]]); s.run = np.concatenate([[0], np.cumsum(~s.next)[:-1]]); s.order = np.argsort(s.rpm); s.sorted = s.rpm[s.order]; s.lo = s.sorted[2]; s.hi = s.sorted[-3]; s.c = s.j = int(next(q for q in s.order if s.next[q])); s.left = 3; s.fades = 0; s.rho = []
    def row(s, i): return T[(s.at + i) * N: (s.at + i + 1) * N + 3]
    def pick(s, t):
        k = int(np.searchsorted(s.sorted, t)); a = max(0, k - 40); b = min(len(s.sorted), k + 40); ok = lambda q: s.next[q] and q != s.c and q != s.c + 1
        cand = [int(q) for q in s.order[a:b] if ok(q) and abs(np.log(s.rpm[q] / t)) < .035] or [int(q) for q in s.order[max(0, k - 6): k + 6] if ok(q)]
        cand = list(rng.choice(cand, min(8, len(cand)), replace=False)); A = s.row(s.c)[:N]; na = np.linalg.norm(A) + 1e-9
        sc = [np.dot(A, s.row(q)[:N]) / (np.linalg.norm(s.row(q)[:N]) + 1e-9) / na + (.2 if s.run[q] == s.run[s.c] else 0) - 2.5 * abs(np.log(s.rpm[q] / t)) for q in cand]; b = int(np.argmax(sc)); s.rho.append(np.dot(A, s.row(cand[b])[:N]) / (np.linalg.norm(s.row(cand[b])[:N]) + 1e-9) / na); return cand[b]
    def wrap(s, target):
        t = min(max(target, s.lo), s.hi); s.c = s.j + 1 if s.j >= 0 else s.c + 1; s.j = -1; s.left -= 1
        if not s.next[s.c] or s.left <= 0 or abs(np.log(s.rpm[s.c] / t)) > .03: s.j = s.pick(t); s.left = int(rng.integers(2, 6)); s.fades += 1
    def cycle(s, ph):
        def rd(r): i = np.floor(ph * N).astype(int); f = ph * N - i; return r[i] * (1 - f) + r[i + 1] * f
        return rd(s.row(s.c)) if s.j < 0 else (1 - ph) * rd(s.row(s.c)) + ph * rd(s.row(s.j))
def drive(t):
    """Game revs and throttle against time: tick-over, a blip, two full pulls with a gear change, lifting off, tick-over again."""
    pts = [(0, 900, 0), (2.5, 900, 0), (2.9, 3600, 1), (3.0, 3700, 0), (4.6, 900, 0), (6, 1500, 1), (9.5, 7400, 1), (9.62, 4900, .1), (9.7, 4900, 1), (14.5, 7450, 1), (14.6, 7300, 0), (20, 2400, 0), (21, 950, 0), (23, 900, 0), (23.01, 3000, .35), (27, 3000, .35), (27.01, 5500, .5), (31, 5500, .5)]; p = np.array(pts); return np.interp(t, p[:, 0], p[:, 1]), np.interp(t, p[:, 0], p[:, 2])
n = int(31 * SR); t = np.arange(n) / SR; rpm, load = drive(t); ph = np.cumsum(rpm * K / 120 / SR); cyc = np.floor(ph).astype(int); edges = np.flatnonzero(np.diff(cyc)) + 1; edges = np.concatenate([[0], edges, [n]]); out = np.zeros(n); P = Layer(M["pull"]); C = Layer(M["coast"]); sm = 0.
for a, b in zip(edges[:-1], edges[1:]):
    tg = rpm[a] * K; P.wrap(tg); C.wrap(tg); f = ph[a:b] - cyc[a]; L = load[a:b]; gp = np.sqrt(L); gc = np.sqrt(1 - L); out[a:b] = gp * P.cycle(f) + gc * C.cycle(f)
print(f"pull: {P.fades} joins, alike {np.mean(P.rho):.2f} on average, {np.percentile(P.rho, 10):.2f} at worst   coast: {C.fades} joins, alike {np.mean(C.rho):.2f}, worst {np.percentile(C.rho, 10):.2f}")
o = sys.argv[1]; subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", o], input=out.astype(np.float32).tobytes(), check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", o, "-lavfi", "showspectrumpic=s=1900x700:legend=1:scale=log:fscale=log:start=25:stop=12000:drange=80", o.replace(".wav", ".png")], check=True); print(o)
