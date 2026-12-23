# The sheet metal of the S15: takes the pieces of the source model (s15_read.py), joins the halves, rounds what was drawn with too few points, throws away what lies hidden behind the skin, cuts the doors out along their own gaps and makes the reflections run true.
# usage: uv run --with numpy --with scipy s15_shape.py <s15.npz> <out.npz>
import sys, numpy as np
sys.dont_write_bytecode = True; from fair import fair
Z = np.load(sys.argv[1], allow_pickle=False); P, N, U, M, K = (Z[k] for k in ('P', 'N', 'U', 'M', 'K')); names = [str(x) for x in Z['names']]; P = P.astype(float).reshape(-1, 3, 3); N = N.astype(float).reshape(-1, 3, 3); U = U.astype(float).reshape(-1, 3, 2); unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def ids(p, s=2e4): return np.unique(np.round(p.reshape(-1, 3) * s).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1, 3)
def pieces(mat): i = names.index(mat); return {int(k): (P[K == k], N[K == k], U[K == k]) for k in np.unique(K[M == i])}
def seam(p, n): # the two halves meet in the middle: there the metal faces straight up, back or forwards
    n = n.copy(); m = np.abs(p[..., 0]) < 1.2e-3; n[m] *= [0, 1, 1]; p = p.copy(); p[m] *= [0, 1, 1]; return p, unit(n)
def refine(p, n, u, tol=.00022, rounds=4, least=.006, hard=28., bend=42.):
    """Splits every edge whose curve strays from its chord. Smooth edges follow the surface (Vlachos' curved triangles); sharp and open edges follow a curve through their own chain of points, so a wheel arch becomes round."""
    for r in range(rounds):
        t = ids(p); k = t.max() + 1; E = np.stack([t, np.roll(t, -1, 1)], -1); lo, hi = E.min(-1), E.max(-1); key = lo * k + hi; uq, inv = np.unique(key, return_inverse=True); inv = inv.reshape(-1, 3); q = np.zeros((k, 3)); q[t.reshape(-1)] = p.reshape(-1, 3); a, b = uq // k, uq % k
        pa, pb, na, nb = p, np.roll(p, -1, 1), n, np.roll(n, -1, 1); d = pb - pa; D = -((d * na).sum(-1, keepdims=True) * na - (d * nb).sum(-1, keepdims=True) * nb) / 8; D[(na * nb).sum(-1) < .35] = 0
        cnt = np.bincount(inv.reshape(-1), minlength=len(uq)); S = np.zeros((len(uq), 3)); np.add.at(S, inv.reshape(-1), D.reshape(-1, 3)); S /= cnt[:, None]; mid = unit(na + nb); G = np.zeros((len(uq), 3)); np.add.at(G, inv.reshape(-1), mid.reshape(-1, 3)); sharp = (cnt == 1) | (np.linalg.norm(G, axis=1) / cnt < np.cos(np.radians(hard / 2)))
        e = np.where(sharp)[0]; deg = np.bincount(np.r_[a[e], b[e]], minlength=k); L = np.linalg.norm(q[b] - q[a], axis=1); nxt = [[] for _ in range(k)]
        for i in e: nxt[a[i]].append(b[i]); nxt[b[i]].append(a[i])
        T = np.zeros((k, 3)); T[:] = np.nan
        for v in np.where(deg == 2)[0]:
            x, y = nxt[v]; f, g = q[v] - q[x], q[y] - q[v]; lf, lg = np.linalg.norm(f), np.linalg.norm(g)
            if lf < 1e-6 or lg < 1e-6 or f @ g / lf / lg < np.cos(np.radians(bend)): continue
            T[v] = unit(f / lf * lg + g / lg * lf) # the tangent leans to the shorter side
        for i in e: # Hermite: where the chain turns a corner the chord itself is the tangent
            c = q[b[i]] - q[a[i]]; c1 = c / max(L[i], 1e-9); ta = T[a[i]]; tb = T[b[i]]; ta = c1 if np.isnan(ta[0]) else ta * np.sign(ta @ c1 or 1); tb = c1 if np.isnan(tb[0]) else tb * np.sign(tb @ c1 or 1); S[i] = (ta - tb) * L[i] / 8
        far = np.linalg.norm(S, axis=1); big = far > .16 * L; S[big] *= (.16 * L[big] / far[big])[:, None]; far = np.minimum(far, .16 * L); cut = (far > tol) & (L > least)
        if not cut.any(): break
        c3 = cut[inv]; m = (pa + pb) / 2 + S[inv] * c3[..., None]; dd = (d * d).sum(-1, keepdims=True); h = unit(na + nb - 2 * (d * (na + nb)).sum(-1, keepdims=True) / np.maximum(dd, 1e-12) * d); mn = unit((na + nb) / 4 + h / 2); mn = np.where(((na * nb).sum(-1) < .35)[..., None], unit(na + nb), mn); mu = (u + np.roll(u, -1, 1)) / 2; op, on, ou = [], [], []
        def add(f, *c): op.append(np.stack([x[0][f] for x in c], 1)); on.append(np.stack([x[1][f] for x in c], 1)); ou.append(np.stack([x[2][f] for x in c], 1))
        V = lambda j: (p[:, j % 3], n[:, j % 3], u[:, j % 3]); W = lambda j: (m[:, j % 3], mn[:, j % 3], mu[:, j % 3]); s = c3.sum(1); add(s == 0, V(0), V(1), V(2)); f = s == 3; add(f, V(0), W(0), W(2)); add(f, W(0), V(1), W(1)); add(f, W(2), W(1), V(2)); add(f, W(0), W(1), W(2))
        for j in range(3): f = (s == 1) & c3[:, j]; add(f, V(j), W(j), V(j + 2)); add(f, W(j), V(j + 1), V(j + 2)); f = (s == 2) & ~c3[:, j]; add(f, V(j), V(j + 1), W(j + 1)); add(f, V(j), W(j + 1), W(j + 2)); add(f, W(j + 2), W(j + 1), V(j + 2))
        p, n, u = map(np.concatenate, (op, on, ou))
    return p, n, u
def outer(p, res=.004, deep=.014): # which triangles of a side are seen from beside the car: a picture of how far out the skin is
    z0, y0 = p[..., 2].min(), p[..., 1].min(); W, H = int(np.ptp(p[..., 2]) / res) + 2, int(np.ptp(p[..., 1]) / res) + 2; far = np.full((H, W), -9.)
    for t in p:
        x = (t[:, 2] - z0) / res; y = (t[:, 1] - y0) / res; a, b, c, e = int(x.min()), int(x.max()) + 1, int(y.min()), int(y.max()) + 1; X, Y = np.meshgrid(np.arange(a, min(b + 1, W)), np.arange(c, min(e + 1, H))); D = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(D) < 1e-9: continue
        l0 = ((y[1] - y[2]) * (X - x[2]) + (x[2] - x[1]) * (Y - y[2])) / D; l1 = ((y[2] - y[0]) * (X - x[2]) + (x[0] - x[2]) * (Y - y[2])) / D; ok = (l0 >= 0) & (l1 >= 0) & (l0 + l1 <= 1); w = far[c:e + 1, a:b + 1]; d = l0 * t[0, 0] + l1 * t[1, 0] + (1 - l0 - l1) * t[2, 0]; w[ok] = np.maximum(w[ok], d[ok])
    c = np.stack([p.mean(1)] + [p.mean(1) * .4 + p[:, j] * .6 for j in range(3)], 1); i = np.clip(((c[..., 1] - y0) / res).astype(int), 0, H - 1); j = np.clip(((c[..., 2] - z0) / res).astype(int), 0, W - 1); return (c[..., 0] > far[i, j] - deep).sum(1) >= 2
OUT = []
def give(part, m, p, n, u=None): OUT.append((part, m, p.reshape(-1, 3).astype(np.float32), n.reshape(-1, 3).astype(np.float32), (np.zeros((len(p) * 3, 2)) if u is None else u.reshape(-1, 2)).astype(np.float32)))
mirror = lambda p, n, u: (p[:, ::-1] * [-1, 1, 1], n[:, ::-1] * [-1, 1, 1], u[:, ::-1])
def smooth(p, n, reach=.030): return fair(p.reshape(-1, 3), n.reshape(-1, 3), reach).reshape(-1, 3, 3)
if __name__ == '__main__':
    # doors: their outline seen from the side (z, y), read off the gap drawn in the model
    DOOR = np.array([(.565, .748), (.600, .727), (.640, .698), (.660, .672), (.671, .650), (.677, .600), (.682, .550), (.6835, .505), (.681, .450), (.677, .380), (.671, .325), (.660, .270), (.650, .240), (.635, .215), (.612, .199), (.560, .1965), (.0, .1955), (-.400, .1975), (-.440, .203), (-.470, .215), (-.490, .232), (-.515, .266), (-.5475, .350), (-.572, .440), (-.594, .530), (-.6085, .600), (-.6165, .660), (-.6175, .700), (-.614, .745), (-.604, .785), (-.594, .803)])
    B = pieces('BODY1'); shell = B[772]; p, n = seam(*shell[:2]); u = shell[2]; c = p.mean(1); see = outer(p); roof = (c[:, 1] > .83) & (c[:, 2] < .72); inner = ~see & ~roof & (c[:, 2] > -.75); print('shell', len(p), 'hidden', inner.sum()); p, n, u = p[~inner], n[~inner], u[~inner]
    p, n, u = refine(p, n, u); print('shell refined', len(p)); n = smooth(p, n); np.savez(sys.argv[2].replace('.npz', '_door.npz'), DOOR=DOOR); give('shell', 'paint', p, n, u); give('shell', 'paint', *mirror(p, n, u))
    def both(part, m, k, **o): # a piece on the left and its twin
        p, n = seam(*src[k][:2]); u = src[k][2]; p, n, u = refine(p, n, u, **o); fine = m == 'paint' or m == 'bonnet'; n = smooth(p, n) if fine else n; print(part, m, len(src[k][0]), '->', len(p)); give(part + ('L' if part[-1] == '_' else ''), m, p, n, u); give(part + ('R' if part[-1] == '_' else ''), m, *mirror(p, n, u))
    src = B; both('boot', 'paint', 749); both('bumperR', 'paint', 218); both('bumperF', 'paint', 750); both('wing_', 'paint', 377); both('flare_', 'paint', 764); [both('wing_', 'weave', k, rounds=1) for k in (359, 360, 361, 362)]; [both('flare_', 'weave', k, rounds=1) for k in (802, 803, 804, 805)]
    src = pieces('material_29'); both('bonnet', 'paint', 762)
    src = pieces('material_13'); both('splitter', 'weave', 730); both('canard_', 'weave', 731); both('fin_', 'weave', 7); both('mirror_', 'weave', 788); both('sill_', 'weave', 818, rounds=1)
    src = pieces('side_metal'); both('sill_', 'weave', 819, rounds=1); src = pieces('DECK2'); both('spoiler', 'weave', 10); both('spoiler', 'weave', 868)
    src = pieces('POSTS'); [both('spoiler', 'alloyb', k, rounds=2) for k in (47, 784, 785, 786, 787, 783)]; src = pieces('POSTS1'); [both('spoiler', 'alloyb', k, rounds=1) for k in (781, 782)]
    for g, part, m, ks in (('diff', 'diffuser', 'weave', (8, 9)), ('diff_sup', 'diffuser', 'weave', (835, 851)), ('hlmat', 'lamp_', 'bowl', (815,)), ('hlgl', 'lamp_', 'cover', (811,)), ('tlgl', 'tail_', 'redcover', (791,)), ('revgl', 'tail_', 'cover', (790,)), ('revgl', 'lamp_', 'side', (812,)), ('material_36', 'tail_', 'bowl', (792,)), ('material_37', 'tail_', 'bowl', (793,)), ('under', 'arch', 'under', (11, 763)), ('under', 'tray', 'under', (12,)), ('under', 'hood', 'under', (755,)), ('under', 'lining', 'under', (778,)), ('under', 'tailbox', 'under', (795,)), ('rbpr', 'tailbar', 'black', (157, 776)), ('rbprpnl', 'tailbar', 'black', (158,)), ('frbpr', 'nosebar', 'black', (728, 729)), ('trimbl', 'seals', 'rubber', (777,)), ('window', 'side_', 'glass', (780,)), ('window', 'quarter_', 'glass', (779,)), ('glass_bl', 'side_', 'rubber', (774,)), ('glass_bl', 'quarter_', 'rubber', (775,)), ('glass_bl', 'rear', 'rubber', (773,)), ('material_32', 'banner', 'banner', (766,))): src = pieces(g); [both(part, m, k, rounds=2) for k in ks]
    W = pieces('window'); T = pieces('trimbl')
    for k, part, m, s in ((276, 'windscreen', 'glass', W), (277, 'rearGlass', 'glass', W), (594, 'windscreen', 'rubber', T), (595, 'rearGlass', 'rubber', T)): p, n = seam(*s[k][:2]); give(part, m, *refine(p, n, s[k][2], rounds=3))
    # small things kept from the source: seats, steering wheel, exhaust, tow straps, pins, stays, bolts. They already come in pairs
    for g, part, m, r in (('seat2', 'seat', 'gloss', 2), ('seatcen', 'seat', 'seatc', 2), ('seatacc1', 'seat', 'seatc', 1), ('seatcarb1', 'seat', 'weave', 1), ('seatacc2', 'seat', 'alloyb', 1), ('S15_ST_RS', 'steer', 'alloyb', 1), ('LEATHERS13TSSTER', 'steer', 'suede', 1), ('exh1', 'exhaust', 'alloy', 2), ('exh2', 'exhaust', 'alloy', 2), ('burnt', 'exhaust', 'burnt', 3), ('exh4', 'exhaust', 'soot', 2), ('weld', 'exhaust', 'burnt', 1), ('bar_1', 'crashbar', 'cagep', 1), ('hook1', 'tow', 'accent', 2), ('strap', 'tow', 'accent', 1), ('strap2', 'tow', 'alloyb', 1), ('hw0123', 'pins', 'alloy', 1), ('material_44', 'pins', 'zinc', 0), ('material_10', 'spoiler', 'accent', 1), ('material', 'spoiler', 'accent', 1), ('Tex_0957_9_dds', 'stays', 'alloy', 1), ('bolt', 'studs', 'zinc', 0), ('material_8', 'mounts', 'zinc', 1)):
        for k, (p, n, u) in pieces(g).items(): give(part, m, *(refine(p, n, u, rounds=r) if r else (p, n, u)))
    for k in (241, 752, 397, 449, 521, 593): p, n, u = pieces('side_metal')[k]; give('mounts', 'alloyb', p, n, u)
    under = pieces('under')[13]; give('floor', 'under', *under)
    tag = np.array([f'{a}|{m}' for a, m, *_ in OUT]); size = np.array([len(q[2]) for q in OUT]); np.savez(sys.argv[2], tag=tag, size=size, P=np.concatenate([q[2] for q in OUT]), N=np.concatenate([q[3] for q in OUT]), U=np.concatenate([q[4] for q in OUT])); print('total', size.sum() // 3)
