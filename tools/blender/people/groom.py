"""The hair, strand by strand: some twenty thousand on each head, every one rooted in the scalp, combed, bundled in locks, finer and sparser at the hairline. Reads <who>.npz; the shader gives each strand its thickness.
Returns points (strands, points, 3), the scalp's normal at each root, and per strand: tone, how deep it lies, how fine it is. `under` says how thick the hair is over a point of the skin, for the shade painted beneath it."""
import numpy as np; from scipy.spatial import cKDTree; from hair import unit, islands, spread, behind, capmid
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
class Head:
    def __init__(s, d, who, seed=4):
        s.old = who == 'older'; s.rng = rng = np.random.default_rng(seed); p, n, k, T, ao = d['p'], unit(d['n']), d['k'].astype(int), d['tris'].astype(int), d['ao']; H = T[k[T[:, 0]] == 4]; u, q, l = islands(p, H); top = np.argsort(-np.bincount(l))[:3]; size = lambda i: np.ptp(u[l == i], axis=0); cap = max(top, key=lambda i: size(i)[0] * size(i)[2])
        ct = H[l[q[:, 0]] == cap]; s.mid = (u[l == cap].max(0) + u[l == cap].min(0)) / 2; head = d['joint'][[str(b) for b in d['bones']].index('head')]; S = T[k[T[:, 0]] == 0]; S = S[p[S].mean(1)[:, 1] > head[1] - .06]
        s.sp, s.sn, s.sa = spread(p, n, S, 160000, rng, ao); s.skin = cKDTree(s.sp); s.cp, s.cn = spread(p, n, ct, 60000, rng); s.cn *= np.sign(np.sum(s.cn * (s.cp - s.mid), 1, keepdims=True)); s.cap = cKDTree(s.cp)
        cu, cq, _ = islands(p, ct); E = np.sort(np.concatenate([cq[:, [0, 1]], cq[:, [1, 2]], cq[:, [2, 0]]]), axis=1); e, c = np.unique(E, axis=0, return_counts=True); e = e[c == 1]; r = np.linspace(0, 1, 12)[:, None, None]; s.rim = cKDTree((cu[e[:, 0]] * (1 - r) + cu[e[:, 1]] * r).reshape(-1, 3))
        if not s.old: # the tail: its thick middle line, from the band down
            i = max((i for i in range(l.max() + 1) if i != cap), key=lambda i: (l == i).sum()); t = u[l == i]; s.tie = np.array([s.mid[0], u[l == cap][:, 1].max() - .055, u[l == cap][:, 2].min() + .012]); y = np.linspace(t[:, 1].max(), t[:, 1].min() + .004, 15); s.line, s.wide = [], []
            for a in y: w = np.exp(-((t[:, 1] - a) / .012) ** 2)[:, None]; m = (t * w).sum(0) / w.sum(); s.line.append([m[0], a, m[2]]); s.wide.append(np.sqrt((((t - m) ** 2) * w).sum(0) / w.sum()))
            s.line, s.wide = np.array(s.line), np.array(s.wide); print('tail', s.line[0].round(3) - s.mid.round(3), s.line[-1].round(3) - s.mid.round(3), 'half width', s.wide[:, 0].round(3)[::4], s.wide[:, 2].round(3)[::4])
        s.noise = [(rng.normal(size=3) * f, rng.random() * 6.28, unit(rng.normal(size=3))) for f in (30, 30, 70, 70, 140)]; raw = s.raw(s.sp); _, i = s.skin.query(s.sp, k=36); s.edge = raw[i].mean(1)
    def line_(s, x):
        """How far inside the hair a point of the skin is, metres; below zero outside it."""
        d, i = s.skin.query(x, k=6); w = 1 / (d + 3e-4); return (s.edge[i] * w).sum(1) / w.sum(1) + sum(np.sin(x @ (f * 3.1) + ph) for f, ph, _ in s.noise) * .0009
    def raw(s, x):
        if s.old: return behind(x, s.mid)
        dc, i = s.cap.query(x); v = x - s.cp[i]; side = np.linalg.norm(v - s.cn[i] * np.sum(v * s.cn[i], 1, keepdims=True), axis=1); r, _ = s.rim.query(x); d = np.where(side < .0012, np.sqrt(np.maximum(r ** 2 - np.sum(v * s.cn[i], 1) ** 2, 0)), -side); return np.where(dc < .03, d, -.03)
    def under(s, x): b = s.line_(x); return smooth(-.005, .015, b)
    def on(s, x): d, i = s.skin.query(x); return s.sp[i], s.sn[i], s.sa[i]
    def rise(s, x, n):
        """How high the hair stands over the scalp here: up to the made cap."""
        d, i = s.cap.query(x + n * .008, k=3); return np.clip(np.sum((s.cp[i].mean(1) - x) * n, 1), .0015, .022)
    def way(s, x, nn):
        r = x - s.mid; side = np.clip(np.abs(r[:, 0]) / .07, 0, 1) ** 2; low = np.clip((.03 - r[:, 1]) / .08, 0, 1)
        if s.old:
            w = unit(np.stack([(r[:, 0] - .028) * 3.2 * (1 - side) + .10, -.10 - .62 * np.maximum(side, low), np.full(len(x), -1.)], 1)); burn = np.clip((r[:, 2] - .016) / .010, 0, 1) * np.clip((.014 - r[:, 1]) / .012, 0, 1); w = w * (1 - burn[:, None]) + np.array([0, -1., -.12]) * burn[:, None]
            nape = np.clip((-.045 - r[:, 1]) / .03, 0, 1)[:, None]; w = w * (1 - nape) + np.array([0, -1., -.05]) * nape
        else: w = unit(s.tie - x)
        for f, ph, ax in s.noise: w = w + ax * (np.sin(x @ f + ph) * (.24 if s.old else .03))[:, None]
        return unit(w - nn * np.sum(w * nn, 1, keepdims=True))
def bundle(P, root, rng, many, pull):
    """Hair keeps together in locks: each strand leans towards the one its lock is named after, more and more towards the tip."""
    lead = rng.choice(len(root), many, replace=False); _, i = cKDTree(root[lead]).query(root); G = P[lead[i]] - root[lead[i]][:, None] ; t = np.linspace(0, 1, P.shape[1])[None, :, None]; off = (root - root[lead[i]])[:, None]; aim = root[lead[i]][:, None] + G + off * (1 - .75 * t); return P + (aim - P) * (t ** 1.3 * (pull * rng.uniform(.4, 1., len(root)))[:, None, None])
def grow(d, who, N=24000):
    h = Head(d, who); rng = h.rng; pts = 7 if h.old else 11; x = h.sp; b = h.line_(x); r = x - h.mid
    if h.old: # cut short at the sides and the neck, longer on top
        up = np.clip((r[:, 1] - .004) / .050, 0, 1); long = (.010 + .040 * smooth(0, 1, up)) * (.60 + .40 * np.clip(b / .015, 0, 1)); dens = smooth(-.0015, .009, b) / (long / .02) ** .55
    else: long = np.maximum(np.linalg.norm(h.tie - x, axis=1) * 1.02, .01); dens = smooth(-.001, .007, b) * (.4 + .6 * np.clip(long / .10, 0, 1))
    n0 = int(N * (.93 if h.old else .80)); i = rng.choice(len(x), n0, p=dens / dens.sum(), replace=False); root, nn, a, L = x[i], h.sn[i], h.sa[i], long[i] * rng.uniform(.72, 1.12, n0) if h.old else long[i]; bi = b[i]; top = h.rise(root, nn)
    if not h.old: loose = rng.random(n0) < .06; L = np.where(loose, L * rng.uniform(.25, .7, n0), L)
    level = rng.random(n0) ** .6; crest = up[i] if h.old else 0; flat = np.clip(bi / .012, .25, 1); P = [root - nn * .0006]; s = root.copy(); n = nn.copy(); D = [np.zeros(n0)]
    for j in range(1, pts):
        t = j / (pts - 1); s, n, _ = h.on(s + h.way(s, n) * (L / (pts - 1))[:, None]); g = h.rise(s, n); lift = (g * level * flat * smooth(0, .45 if h.old else .16, t)) if not h.old else L * (.16 + .26 * level) * (.45 + .55 * flat) * np.sin(np.pi * min(t * .72, .5 + (t * .72 - .5) * .6 if t * .72 > .5 else 1)) * (.55 + .45 * crest); P.append(s + n * (lift + .0004)[:, None]); D.append(level * smooth(0, .3, t))
    P = np.stack(P, 1); fine = rng.normal(0, 1, (n0, pts, 3)); fine[:, 0] = 0; fine = np.cumsum(fine, 1); P += fine * (.00022 if h.old else .00028); P = bundle(P, root, rng, 520 if h.old else 420, .74 if h.old else .30); wild = rng.random(n0) < (.05 if h.old else .035); P[wild] += np.cumsum(np.where(np.arange(pts)[None, :, None] > 0, 1, 0) * (nn[wild] * rng.uniform(.2, 1, (wild.sum(), 1)) + rng.normal(0, .5, (wild.sum(), 3)))[:, None] * .0011, 1)
    out = [(P, nn, rng.random(n0), .30 + .70 * np.stack(D, 1), .75 + .25 * np.clip(bi / .010, 0, 1) if h.old else .7 + .3 * np.clip(bi / .010, 0, 1))]
    m = N - n0
    if h.old: # the fine short hair before the hairline and the neck's down
        e = np.flatnonzero((b > -.0045) & (b < .003)); i = rng.choice(e, m); root, nn = x[i], h.sn[i]; w = h.way(root, nn); w = unit(w + rng.normal(0, .35, (m, 3))); L = rng.uniform(.003, .009, m); t = np.linspace(0, 1, pts)[None, :, None]; P = root[:, None] - nn[:, None] * .0004 + (w[:, None] * t + nn[:, None] * (.35 * t * (1 - .6 * t))) * L[:, None, None]; out.append((P, nn, rng.random(m), np.ones((m, pts)), np.full(m, .45)))
    else:
        m1 = 900; e = np.flatnonzero((b > -.006) & (b < .003) & (r[:, 1] > -.05)); i = rng.choice(e, m1); root, nn = x[i], h.sn[i]; w = unit(h.way(root, nn) + rng.normal(0, .30, (m1, 3))); L = rng.uniform(.006, .022, m1); t = np.linspace(0, 1, pts)[None, :, None]; P = root[:, None] - nn[:, None] * .0004 + (w[:, None] * t + nn[:, None] * (.30 * t * (1 - .5 * t))) * L[:, None, None]; out.append((P, nn, rng.random(m1), np.ones((m1, pts)), np.full(m1, .45)))
        m2 = 12; c = np.array([[sx * .064, .040, .050] for sx in (-1, 1) for _ in range(m2 // 2)]) + rng.normal(0, .006, (m2, 3)); root, nn, _ = h.on(h.mid + c); L = rng.uniform(.05, .12, m2); t = np.linspace(0, 1, pts)[None, :, None]; side = np.sign(root[:, 0] - h.mid[0]); P = root[:, None] + (np.stack([side * .05, np.full(m2, -.97), np.full(m2, .06)], 1)[:, None] * t + (nn * .07)[:, None] * np.sin(np.pi * np.minimum(t * 1.3, 1)) + rng.normal(0, .09, (m2, 1, 3)) * t ** 2) * L[:, None, None]; out.append((P, nn, rng.random(m2), np.ones((m2, pts)), np.full(m2, .6)))
        m3 = m - m1 - m2; ph, rad = rng.random(m3) * 6.283, np.sqrt(rng.random(m3)) * 1.75; end = rng.uniform(.62, 1., m3); u = np.linspace(0, 1, pts)[None] * end[:, None] * (len(h.line) - 1); f = np.floor(u).astype(int).clip(0, len(h.line) - 2); g = (u - f)[..., None]; C = h.line[f] * (1 - g) + h.line[f + 1] * g; W = h.wide[f] * (1 - g) + h.wide[f + 1] * g; tie = smooth(0, .12, u / (len(h.line) - 1))[..., None]; o = np.stack([np.cos(ph), np.zeros(m3), np.sin(ph)], 1); P = C + o[:, None] * rad[:, None, None] * W * (.45 + .55 * tie); P[:, 0] = h.line[0] + (P[:, 0] - h.line[0]) * .6; P += np.cumsum(rng.normal(0, .0005, P.shape), 1); P = bundle(P, P[:, 3], rng, 60, .45); out.append((P, unit(o + [0, .2, 0]), rng.random(m3), np.clip(.25 + .5 * rad, 0, 1)[:, None] * np.ones((1, pts)), np.full(m3, .9)))
    P, nn, tone, deep, thin = (np.concatenate([o[k] for o in out]) for k in range(5)); o = rng.permutation(len(P)); return P[o], nn[o], tone[o], deep[o], thin[o], h
if __name__ == '__main__':
    import time
    for w in ('older', 'younger'): t = time.time(); P, nn, tone, deep, thin, h = grow(np.load(w + '.npz'), w); L = np.linalg.norm(np.diff(P, axis=1), axis=2); print(w, P.shape, 'length mm', (L.sum(1) * 1000).mean().round(1), 'longest step mm', (L.max() * 1000).round(1), 'nan', np.isnan(P).sum(), 'box', (P.min((0, 1)) - h.mid).round(3), (P.max((0, 1)) - h.mid).round(3), round(time.time() - t, 1), 's')
