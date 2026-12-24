"""Real strands over the painted cap of hair: narrow cards laid along the way the hair is combed, a few loose ones, and fine short hairs over the edge where hair meets skin. The strands themselves are drawn by the shader, so they stay sharp however near one looks.
Reads <who>.npz, returns points, normals, across/along, tone and shade."""
import numpy as np; from scipy.spatial import cKDTree; from scipy.sparse.csgraph import connected_components; from scipy.sparse import coo_matrix
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def islands(p, t):
    ids = np.unique(t); u, inv = np.unique(np.round(p[ids], 5), axis=0, return_inverse=True); m = np.full(len(p), -1); m[ids] = inv.ravel(); q = m[t]; _, l = connected_components(coo_matrix((np.ones(len(q) * 2), (np.r_[q[:, 0], q[:, 1]], np.r_[q[:, 1], q[:, 2]])), (len(u), len(u))), directed=False); return u, q, l
def spread(p, n, t, count, rng, extra=None):
    a = p[t]; ar = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1); f = rng.choice(len(t), count, p=ar / ar.sum()); r = rng.random((count, 2)); s = np.sqrt(r[:, :1]); w = np.c_[1 - s, s * (1 - r[:, 1:]), s * r[:, 1:]]
    out = [np.einsum('ij,ijk->ik', w, a[f]), unit(np.einsum('ij,ijk->ik', w, n[t][f]))]; return out + ([np.einsum('ij,ij->i', w, extra[t][f])] if extra is not None else [])
LINE = np.array([[-.115, -.052], [-.100, -.046], [-.073, -.030], [-.040, -.016], [-.0365, -.012], [-.0335, .022], [-.013, .030], [-.003, .034], [.009, .047], [.024, .062], [.039, .073], [.055, .088], [.067, .104], [.080, .140]])
def behind(x, mid):
    """How far behind the hairline of short hair a point is, in metres: down the forehead's corners and the temple, a short sideburn, round the ear, down to the nape. The made cap runs to the corner of the eye, so it cannot be used for this."""
    y, z = x[:, 1] - mid[1], x[:, 2] - mid[2]; e = np.hypot((z - .004) / .025, (y + .030) / .036); return np.minimum(np.interp(y, LINE[:, 0], LINE[:, 1]) - z, (e - 1) * .025)
def capmid(d):
    p, k, T = d['p'], d['k'].astype(int), d['tris'].astype(int); u, q, l = islands(p, T[k[T[:, 0]] == 4]); s = lambda i: np.ptp(u[l == i], axis=0); c = max(np.argsort(-np.bincount(l))[:3], key=lambda i: s(i)[0] * s(i)[2]); return (u[l == c].max(0) + u[l == c].min(0)) / 2
def shave(d, by=.005):
    """Cuts the painted hair back to a little behind that line, so that skin shows between the first strands. Triangles across the line are divided until the cut is finer than a strand's width."""
    d = {k: d[k] for k in d.files}; mid = capmid(d); T = d['tris'].astype(int); hair = d['k'].astype(int)[T[:, 0]] == 4; keep, H = T[~hair], T[hair]; per = [k for k, v in d.items() if k != 'tris' and v.ndim and len(v) == len(d['p'])]
    for _ in range(4):
        b = behind(d['p'], mid)[H] - by; cross = (b.min(1) < 0) & (b.max(1) > 0); H = H[b.max(1) > 0]; cross = cross[b.max(1) > 0]; C = H[cross]; n = len(d['p']); ends = [(0, 1), (1, 2), (2, 0)]; new = []
        for a, c in ends:
            for k in per: d[k] = np.concatenate([d[k], d[k][C[:, a]] if d[k].dtype.kind in 'iub' else ((d[k][C[:, a]] + d[k][C[:, c]]) / 2).astype(d[k].dtype)])
            new.append(n + np.arange(len(C)) + len(new) * len(C))
        A, B, D = new; H = np.concatenate([H[~cross], np.stack([C[:, 0], A, D], 1), np.stack([A, C[:, 1], B], 1), np.stack([D, B, C[:, 2]], 1), np.stack([A, B, D], 1)])
    H = H[behind(d['p'][H].mean(1), mid) > by]; d['tris'] = np.concatenate([keep, H]).astype(d['tris'].dtype); return d
def grow(d, who, seed=4):
    rng = np.random.default_rng(seed); p, n, k, T, ao = d['p'], unit(d['n']), d['k'].astype(int), d['tris'].astype(int), d['ao']; H = T[k[T[:, 0]] == 4]; u, q, l = islands(p, H)
    # the cap: the piece that covers the head, not the tail or the loose locks
    top = [i for i in np.argsort(-np.bincount(l))[:3]]; size = lambda i: np.ptp(u[l == i], axis=0); cap = max(top, key=lambda i: size(i)[0] * size(i)[2]); ct = H[l[q[:, 0]] == cap]; S = T[k[T[:, 0]] == 0]; head = d['joint'][[str(b) for b in d['bones']].index('head')]; S = S[p[S].mean(1)[:, 1] > head[1] - .02]
    mid = (u[l == cap].max(0) + u[l == cap].min(0)) / 2; cp, cn, ca = spread(p, n, ct, 60000, rng, ao); cn *= np.sign(np.sum(cn * (cp - mid), 1, keepdims=True)); sp, sn, sa = spread(p, n, S, 60000, rng, ao); ctree, stree = cKDTree(cp), cKDTree(sp)
    def lay(x):
        dc, i = ctree.query(x); ds, j = stree.query(x); on = (dc < .004) | (dc < ds); return np.where(on[:, None], cp[i], sp[j]), np.where(on[:, None], cn[i], sn[j]), np.where(on, ca[i], sa[j])
    tail = None if who == 'older' else np.array([mid[0], u[l == cap][:, 1].max() - .055, u[l == cap][:, 2].min() + .012])
    noise = [(rng.normal(size=3) * f, rng.random() * 6.28, unit(rng.normal(size=3))) for f in (30, 30, 70, 70, 140)]
    def way(x, nn):
        r = x - mid; side = np.clip(np.abs(r[:, 0]) / .07, 0, 1) ** 2; low = np.clip((.03 - r[:, 1]) / .08, 0, 1)
        w = np.stack([np.sign(r[:, 0]) * .10 * (1 - side) + .16, -.10 - .42 * np.maximum(side, low), np.full(len(x), -1.)], 1) if tail is None else unit(tail - x)
        if tail is None: burn = np.clip((x[:, 2] - mid[2] - .016) / .010, 0, 1) * np.clip((.014 - r[:, 1]) / .012, 0, 1); w = unit(w) * (1 - burn[:, None]) + np.array([0, -1., -.12]) * burn[:, None]  # in front of the ear it lies downwards
        for f, ph, ax in noise: w = w + ax * (np.sin(x @ f + ph) * (.16 if tail is None else .035))[:, None]
        return unit(w - nn * np.sum(w * nn, 1, keepdims=True))
    out = {c: [] for c in ('p', 'n', 'uv', 'tone', 'ao')}; tris = []; base = 0
    def cards(root, long, wide, lift, seg, hold):
        """walks every card over the head from its root and writes its strip"""
        nonlocal base; m = len(root); x, nn, a = lay(root); tone = rng.random(m); keep = np.ones(m, bool); sidew = rng.normal(0, .35, m)
        for s in range(seg + 1):
            t = s / seg; f = way(x, nn); across = unit(np.cross(nn, f)); across = unit(across + nn * sidew[:, None]); wd = wide * (.75 + .5 * np.sin(np.pi * min(t + .25, 1)) ** 2) * .5; h = lift * np.sin(np.pi * np.clip(t * hold, 0, 1)) + .0005; c = x + nn * h[:, None]
            for e in (-1, 1): out['p'].append(c + across * (wd * e)[:, None]); out['n'].append(unit(nn + across * (.55 * e))); out['uv'].append(np.c_[np.full(m, (e + 1) / 2), np.full(m, t)]); out['tone'].append(tone); out['ao'].append(a)
            if s < seg:
                go, g2, a2 = lay(x + f * (long / seg)[:, None]); on = np.ones(m, bool) if tail is not None else behind(go, mid) > -.002; x, nn, a = np.where(on[:, None], go, x), np.where(on[:, None], g2, nn), np.where(on, a2, a)
        i = np.arange(m)
        for s in range(seg):
            A, B, C, D = (base + (2 * s + e) * m + i for e in (0, 1, 2, 3)); tris.append(np.stack([A, B, C], 1)); tris.append(np.stack([B, D, C], 1))
        base += (seg + 1) * 2 * m
    old = tail is None; N = 1500 if old else 1300; deep = behind(cp, mid) if old else None; own = cp if not old else cp[rng.random(len(cp)) < np.clip(deep / .008, 0, 1)]; root = own[rng.choice(len(own), N, replace=False)]; trim = np.clip((root[:, 1] - mid[1] - .002) / .050, .24, 1) * (.6 + .4 * np.clip(behind(root, mid) / .02, 0, 1)) if old else np.ones(N)  # cut short at the sides
    cards(root, trim * rng.uniform(.026, .050, N) if old else rng.uniform(.05, .10, N), rng.uniform(.006, .011, N), trim ** 2 * rng.uniform(.002, .007, N) if old else rng.uniform(.0006, .0022, N), 4, .62 if old else 1.)
    # the hairline: edges of the cap with a triangle on one side only; hairs start on the skin just outside and run into it
    cu, cq, _ = islands(p, ct); E = np.sort(np.concatenate([cq[:, [0, 1]], cq[:, [1, 2]], cq[:, [2, 0]]]), axis=1); e, c = np.unique(E, axis=0, return_counts=True); e = e[c == 1]; a, b = cu[e[:, 0]], cu[e[:, 1]]; up = (a[:, 1] > mid[1] - (.035 if tail is None else 9)); a, b, e = a[up], b[up], e[up]; ln = np.linalg.norm(b - a, axis=1); M = 900; f = rng.choice(len(e), M, p=ln / ln.sum()); r = rng.random((M, 1)); x = a[f] * (1 - r) + b[f] * r
    if old: both = np.concatenate([cp, sp]); db = behind(both, mid); pool = both[(db > .0) & (db < .011) & (np.abs(both[:, 0] - mid[0]) < .1)]; M = 1500; x = pool[rng.choice(len(pool), M, replace=False)]
    _, nn, _ = lay(x); w = way(x, nn); x = x - w * (rng.random((M, 1)) ** 1.5 * .012 - .002); w0 = len(out['p'])
    side = np.clip((x[:, 1] - mid[1] - .004) / .045, .28, 1) if old else 1.; cards(x, side * rng.uniform(.018, .034, M), rng.uniform(.004, .009, M), side * rng.uniform(.0004, .0016, M), 3, .8); edgefrom = w0
    if not old:  # a few that have come loose at the temples
        s = np.array([[sx * .062, .045, .055] for sx in (-1, 1) for _ in range(26)]) + rng.normal(0, .008, (52, 3)); x, nn, _ = lay(mid + s); keepway = way; way = lambda x, nn: unit(np.stack([np.zeros(len(x)), np.full(len(x), -1.), np.full(len(x), .15)], 1) - nn * 0); cards(x, rng.uniform(.05, .11, 52), rng.uniform(.002, .004, 52), rng.uniform(.004, .011, 52), 5, .7); way = keepway
    out['edge'] = [np.full(len(v), float(i >= edgefrom)) for i, v in enumerate(out['p'])]; g = {c: np.concatenate(v) for c, v in out.items()}; return g, np.concatenate(tris)
if __name__ == '__main__':
    import sys
    for w in ('older', 'younger'): g, t = grow(np.load(w + '.npz'), w); print(w, len(g['p']), len(t), np.isnan(g['p']).sum(), g['p'].min(0).round(3), g['p'].max(0).round(3))
