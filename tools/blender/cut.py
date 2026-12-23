# Cuts a one-piece body into its panels. Every edge costs its length to cut, and next to nothing where the surface folds inward, so the cheapest closed line round a panel is the gap a real car has there.
# usage: uv run --no-project --with scipy --with numpy python cut.py <car> seams.npz panels.npz
import sys, numpy as np; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import maximum_flow, breadth_first_order
car, src, out = sys.argv[1:]; g = np.load(src); E, L, A, C, N = (g[k] for k in 'ELACN'); n = len(C); cap = np.maximum(1, np.round(L * np.where(A < -18, .012, np.where(A < -9, .12, 1.)) * 1e6)).astype(np.int32)
def box(x, y, z, d=None, k=.5): m = (C[:, 0] > x[0]) & (C[:, 0] < x[1]) & (C[:, 1] > y[0]) & (C[:, 1] < y[1]) & (C[:, 2] > z[0]) & (C[:, 2] < z[1]); return m if d is None else m & (N @ np.array(d, float) > k)
def pair(name, xc, x, y, z, d, k=.5): return {name + 'L': box((xc + x[0], xc + x[1]), y, z, d, k), name + 'R': box((xc - x[1], xc - x[0]), y, z, (-d[0], d[1], d[2]), k)}
def z240():
    X = 1.481; U = (0, 0, 1); O = (1, 0, 0); any_ = lambda *m: np.any(m, 0)
    return {'bonnet': box((1.25, 1.71), (-1.95, -1.25), (.86, 1.1), U, .6), 'cowl': box((1.3, 1.66), (-1.12, -1.03), (.95, 1.1), U, .6), 'hatch': box((1.25, 1.71), (.42, .56), (1., 1.2), U, .4), **pair('door', X, (.47, .62), (-.82, -.32), (.66, .97), O), **pair('wing', X, (.45, .62), (-1.32, -1.15), (.82, .95), O), **pair('lid', X, (.355, .405), (-1.26, -1.18), (.95, 1.1), U),
            **pair('bucket', X, (.36, .60), (-2.02, -1.90), (.70, .93), (0, -1, 0), .15), 'flap': box((1.985, 2.02), (.33, .41), (.94, .99), O),
            'shell': any_(box((1.2, 1.76), (-.6, -.1), (1.2, 1.35), U, .7), box((1.9, 2.1), (.1, .3), (.95, 1.1), O, .3), box((.85, 1.06), (.1, .3), (.95, 1.1), (-1, 0, 0), .3), box((1.94, 2.06), (-.9, -.2), (.55, .6)), box((.9, 1.02), (-.9, -.2), (.55, .6)), box((1.2, 1.76), (-2.2, -1.95), (.5, .64)))}
seed = {'z240': z240}[car](); lab = np.full(n, -1); names = list(seed); big = 2 ** 30; i, j = E.T
for q, k in enumerate(names):
    if k == 'shell' or not seed[k].any(): print(k, 'NO SEED' if k != 'shell' else 'is the rest'); continue
    a = np.where(seed[k])[0]; b = np.where(np.any([m for h, m in seed.items() if h != k], 0) & ~seed[k])[0]; s, t = n, n + 1; r = np.concatenate([i, j, np.full(len(a), s), b]); c = np.concatenate([j, i, a, np.full(len(b), t)]); w = np.concatenate([cap, cap, np.full(len(a) + len(b), big)]).astype(np.int32)
    G = coo_matrix((w, (r, c)), shape=(n + 2, n + 2)).tocsr(); R = G - maximum_flow(G, s, t).flow; R.eliminate_zeros(); seen = breadth_first_order(R, s, return_predecessors=False); seen = seen[seen < n]; lab[seen] = q
    line = np.isin(i, seen) != np.isin(j, seen); print(f'{k:8s} {len(a):5d} seeds {len(seen):6d} faces  line {L[line].sum():.2f}  of which not in a gap {L[line & (A >= -9)].sum() * 1000:.0f} mm')
lab[lab < 0] = names.index('shell'); np.savez(out, C=C, N=N, lab=lab, names=names)
