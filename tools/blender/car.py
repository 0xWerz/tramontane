"""The car: an original low, wide modern grand tourer. The skin is a C2-smooth loft; openings, glass, trim and lamps are projected onto it.
Blender axes: x forward, y left, z up. Exported as X left, Y up, Z forward."""
import bpy, sys, os, math, json, glob
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT = sys.argv[sys.argv.index("--") + 1]
PAINT, GLASS, CHROME, BLACK, TYRE, ALLOY, LEATHER, DARK, LAMP, MIRROR, RED, AMBER, WOOD, GAUGE, DISC, PLATE = range(16); TRIM = DARK
FX, RX, WZ, WR, TRACK = 1.34, -1.26, .338, .338, .80
V, N, T, M, BO, MISS = [], [], [], [], [], []
def add(v, t, mat, bone=0, n=None):
    v = np.asarray(v, float).reshape(-1, 3); t = np.asarray(t, int).reshape(-1, 3)
    if n is None: f = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); n = np.zeros_like(v); [np.add.at(n, t[:, k], f) for k in range(3)]
    n = np.asarray(n, float); n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); o = sum(len(q) for q in V); V.append(v); N.append(n); T.append(t + o); M.append(np.full(len(v), mat)); BO.append(np.full(len(v), bone))
def spline(x, y): # natural cubic: continuous curvature, which is what reflections reveal
    x, y = np.asarray(x, float), np.asarray(y, float); n = len(x); h = np.diff(x); A = np.eye(n); r = np.zeros(n)
    for i in range(1, n - 1): A[i, i - 1:i + 2] = h[i - 1], 2 * (h[i - 1] + h[i]), h[i]; r[i] = 3 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    c = np.linalg.solve(A, r); b = np.diff(y) / h - h * (2 * c[:-1] + c[1:]) / 3; d = np.diff(c) / (3 * h)
    def f(q): q = np.asarray(q, float); i = np.clip(np.searchsorted(x, q) - 1, 0, n - 2); u = q - x[i]; return y[i] + u * (b[i] + u * (c[i] + u * d[i]))
    return f
XS = [-2.10, -1.90, -1.55, -1.25, -.80, -.30, .10, .45, .75, 1.05, 1.34, 1.70, 1.98, 2.20]
KEY = [([0] * 14, [.884, .868, .912, .984, 1.094, 1.168, 1.170, 1.078, .942, .848, .790, .712, .628, .545]),
 ([.26, .27, .30, .31, .33, .34, .34, .34, .34, .30, .26, .24, .22, .18], [.883, .866, .908, .977, 1.085, 1.157, 1.159, 1.069, .935, .843, .786, .708, .625, .543]),
 ([.50, .515, .54, .56, .58, .595, .600, .610, .625, .575, .51, .47, .42, .33], [.878, .858, .893, .950, 1.045, 1.110, 1.112, 1.035, .912, .830, .776, .698, .616, .536]),
 ([.66, .68, .70, .72, .735, .745, .745, .745, .74, .71, .68, .64, .57, .44], [.866, .846, .862, .872, .838, .800, .785, .790, .810, .799, .765, .689, .606, .526]),
 ([.79, .82, .86, .875, .83, .80, .79, .80, .82, .835, .83, .775, .68, .53], [.838, .826, .848, .858, .802, .752, .735, .745, .780, .800, .786, .706, .610, .511]),
 ([.855, .89, .935, .95, .90, .865, .855, .865, .895, .925, .925, .86, .755, .59], [.72, .71, .71, .70, .655, .625, .615, .62, .645, .665, .66, .61, .545, .474]),
 ([.85, .885, .935, .95, .905, .875, .87, .875, .90, .925, .925, .86, .755, .59], [.57, .52, .46, .44, .42, .41, .41, .41, .42, .43, .43, .43, .42, .405]),
 ([.80, .85, .90, .92, .90, .885, .88, .885, .895, .905, .90, .83, .71, .55], [.47, .39, .285, .235, .20, .19, .19, .19, .20, .21, .225, .25, .285, .330]),
 ([.70, .76, .82, .84, .82, .81, .80, .81, .82, .82, .81, .73, .60, .45], [.45, .36, .25, .195, .165, .155, .155, .155, .16, .165, .175, .195, .235, .295])]
KW = [spline(XS, k[0]) for k in KEY]; KH = [spline(XS, k[1]) for k in KEY]; HALF = 96
def section(x):
    w = np.array([f(x) for f in KW]); h = np.array([f(x) for f in KH]); w[0] = 0.; s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(w), np.diff(h)))]); sm = np.concatenate([-s[:0:-1], s]); wy = spline(sm, np.concatenate([-w[:0:-1], w])); hz = spline(sm, np.concatenate([h[:0:-1], h])); q = np.linspace(-s[-1], s[-1], 2 * HALF + 1); return np.stack([np.full(len(q), x), wy(q), hz(q)], 1)
rings = []; tail, nose = section(XS[0]), section(XS[-1])
def cap(sec, x0, depth, cz, p, n, rev): # superelliptic end cap
    o = []
    for k in range(1, n + 1): a = k / n * math.pi / 2; c, s = math.cos(a) ** (2 / p), math.sin(a) ** (2 / p); r = sec.copy(); r[:, 0] = x0 + depth * s; r[:, 1] *= max(c, .004); r[:, 2] = cz + (r[:, 2] - cz) * max(c, .004); o.append(r)
    return o[::-1] if rev else o
rings = cap(tail, XS[0], -.05, .475, 4.2, 34, True) + [section(x) for x in np.linspace(XS[0], XS[-1], 420)] + cap(nose, XS[-1], .095, .318, 2.7, 34, False)
G = np.array(rings); R, C = G.shape[:2]; ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); g0, g1 = np.gradient(G, axis=0), np.gradient(G, axis=1); n_ = np.cross(g1, g0); n_ /= np.maximum(np.linalg.norm(n_, axis=2, keepdims=True), 1e-12); n_ *= np.sign(n_[R // 2, C // 2, 2]); X_, Y_, Z_ = G[..., 0], np.abs(G[..., 1]), G[..., 2]; sd_ = ss(.45, .8, np.abs(n_[..., 1])); tp_ = ss(.55, .85, n_[..., 2])
zc = .668 + .075 * ss(1.3, -2.0, X_); env = ss(1.85, 1.2, X_) * ss(-2.12, -1.9, X_); D_ = sd_ * env * (.019 * np.exp(-np.abs(Z_ - zc) / .050) - .016 * np.exp(-((Z_ - zc + .155) / .085) ** 2) * ss(1.0, .6, X_) * ss(-1.0, -.55, X_)) # shoulder line with a hollow door below
for wx in (FX, RX): D_ += .024 * sd_ * ss(.52, .41, np.hypot(X_ - wx, Z_ - WZ)) # flared arches
D_ += .020 * sd_ * np.exp(-((Z_ - .235) / .045) ** 2) * ss(1.1, .8, X_) * ss(-1.0, -.7, X_) - .050 * sd_ * np.exp(-((X_ + .70) / .13) ** 2 - ((Z_ - .50) / .085) ** 2) # sill blade, side intake
yc = .44 - .13 * (X_ - .75) / 1.3; D_ += tp_ * ss(.70, .95, X_) * ss(2.15, 1.8, X_) * (.011 * np.exp(-np.abs(Y_ - yc) / .045) - .010 * np.exp(-(Y_ / .19) ** 2)) + .020 * tp_ * ss(-1.93, -2.09, X_) * ss(.80, .6, Y_) # bonnet creases, tail flick
G = G + n_ * D_[..., None]; back = ss(-2.095, -2.135, X_) * ss(.80, .74, Y_) * ss(.575, .60, Z_) * ss(.775, .75, Z_); G[..., 0] += back * .030 # recessed tail panel
du = np.gradient(G, axis=0); dv = np.gradient(G, axis=1); NG = np.cross(dv, du); NG /= np.maximum(np.linalg.norm(NG, axis=2, keepdims=True), 1e-12); NG *= np.sign(NG[R // 2, C // 2, 2])
P0, N0 = G.reshape(-1, 3), NG.reshape(-1, 3); idx = np.arange(R * C).reshape(R, C); a, b, c, d = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(); T0 = np.concatenate([np.stack([a, b, c], 1), np.stack([b, d, c], 1)])
q = len(T0) // 4; fn = np.cross(P0[T0[q, 1]] - P0[T0[q, 0]], P0[T0[q, 2]] - P0[T0[q, 0]]); T0 = T0 if np.dot(fn, N0[T0[q, 0]]) > 0 else T0[:, [0, 2, 1]]
bvh = BVHTree.FromPolygons([Vector(p) for p in P0], [tuple(t) for t in T0], epsilon=0.)
def hit(o, d): # ray onto the skin, with a smoothly interpolated normal
    p, n, i, _ = bvh.ray_cast(Vector(o), Vector(d))
    if p is None: return None
    A, B, Cc = (P0[k] for k in T0[i]); p = np.array(p); v0, v1, v2 = B - A, Cc - A, p - A; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01 or 1e-12; v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den; m = N0[T0[i][0]] * (1 - v - w) + N0[T0[i][1]] * v + N0[T0[i][2]] * w; return p, m / np.linalg.norm(m)
VIEW = {"side": lambda s, a, b: ((a, 3 * s, b), (0, -s, 0)), "front": lambda s, a, b: ((4, a, b), (-1, 0, 0)), "top": lambda s, a, b: ((a, b, 3), (0, 0, -1)), "back": lambda s, a, b: ((-4, a, b), (1, 0, 0))}
def proj(view, pts, s=1, off=0.):
    o = [];
    for a, b in pts:
        h = hit(*VIEW[view](s, a, b))
        if h is None or (view == 'front' and h[0][0] < .2) or (view == 'back' and h[0][0] > -.9): MISS.append((view, round(float(a), 3), round(float(b), 3))); o.append(o[-1] if o else (np.zeros(3), np.array([0, 0, 1.]))); continue
        o.append((h[0] + h[1] * off, h[1]))
    return np.array([p for p, _ in o]), np.array([n for _, n in o])
def rounded(poly, r, n=8, per=10): # closed polygon with filleted corners, evenly subdivided
    poly = [np.array(p, float) for p in poly]; o = []
    for i, p in enumerate(poly):
        a, c = poly[i - 1], poly[(i + 1) % len(poly)]; u, v = (a - p) / np.linalg.norm(a - p), (c - p) / np.linalg.norm(c - p); k = min(r, .45 * np.linalg.norm(a - p), .45 * np.linalg.norm(c - p)); s, e = p + u * k, p + v * k; o += [(1 - t) ** 2 * s + 2 * t * (1 - t) * p + t * t * e for t in np.linspace(0, 1, n)]; q = c + (p - c) / np.linalg.norm(p - c) * min(r, .45 * np.linalg.norm(c - p)); o += [e + (q - e) * t for t in np.linspace(0, 1, per + 2)[1:-1]]
    return np.array(o)
def inside(poly, P): x, y = P[:, 0], P[:, 1]; a = poly; b = np.roll(poly, -1, 0); r = np.zeros(len(P), bool); [np.logical_xor(r, ((p[1] > y) != (q[1] > y)) & (x < (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1] + 1e-15) + p[0]), out=r) for p, q in zip(a, b)]; return r
def tube(p, r, mat, bone=0, seg=8, closed=False, n=None, flat=1.):
    p = np.asarray(p, float); k = len(p); t = np.roll(p, -1, 0) - np.roll(p, 1, 0) if closed else np.gradient(p, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9); up = np.asarray(n, float) if n is not None else np.tile([.13, .21, 1.], (k, 1)); x = np.cross(t, up); x /= np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-9); y = np.cross(x, t); rr = np.broadcast_to(r, (k,))
    v = np.concatenate([p + (x * math.cos(a) + y * math.sin(a) * flat) * rr[:, None] for a in np.linspace(0, math.tau, seg, endpoint=False)]); f = []
    for s in range(seg):
        for i in range(k if closed else k - 1): j = (i + 1) % k; A, B, Cc, D = s * k + i, s * k + j, ((s + 1) % seg) * k + i, ((s + 1) % seg) * k + j; f += [(A, B, Cc), (B, D, Cc)]
    v = np.asarray(v); f = np.array(f); g = np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]]); add(v, f if g @ (v[f[0, 0]] - p[0]) > 0 else f[:, [0, 2, 1]], mat, bone)
    if not closed: [add(np.vstack([p[e], v[[s * k + (e % k) for s in range(seg)]]]), [(0, 1 + s, 1 + (s + 1) % seg) if (e == 0) ^ (g @ (v[f[0, 0]] - p[0]) > 0) else (0, 1 + (s + 1) % seg, 1 + s) for s in range(seg)], mat, bone) for e in (0, k - 1)]
def lathe(o, ax, pr, mat, bone=0, seg=48, up=(0, 0, 1)):
    ax = np.array(ax, float); ax /= np.linalg.norm(ax); up = np.array(up, float); x = np.cross(up, ax) if abs(up @ ax) < .9 else np.cross([1, 0, 0], ax); x /= np.linalg.norm(x); y = np.cross(ax, x); o = np.array(o, float); pr = np.array(pr, float); v, n, f = [], [], []
    d = np.gradient(pr, axis=0)
    for r, h in pr: v += [o + ax * h + (x * math.cos(a) + y * math.sin(a)) * r for a in np.linspace(0, math.tau, seg, endpoint=False)]
    for i in range(len(pr) - 1):
        for k in range(seg): A, B, Cc, D = i * seg + k, i * seg + (k + 1) % seg, (i + 1) * seg + k, (i + 1) * seg + (k + 1) % seg; f += [(A, B, Cc), (B, D, Cc)]
    add(v, f, mat, bone)
def box(c, h, mat, bone=0, bev=.2): # soft box as a superellipsoid grid
    c, h = np.array(c, float), np.array(h, float); a = np.linspace(-math.pi / 2, math.pi / 2, 18); b = np.linspace(-math.pi, math.pi, 37); e = bev; sg = lambda t, p: np.sign(t) * np.abs(t) ** p; A, Bb = np.meshgrid(a, b, indexing="ij"); v = np.stack([sg(np.cos(A), e) * sg(np.cos(Bb), e), sg(np.cos(A), e) * sg(np.sin(Bb), e), sg(np.sin(A), e)], -1).reshape(-1, 3) * h + c; i = np.arange(18 * 37).reshape(18, 37); p, q, r, s = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(); add(v, np.concatenate([np.stack([p, q, r], 1), np.stack([q, s, r], 1)]), mat, bone)
# ---- openings: vertices near a cut line are slid onto it, then everything inside is removed, so edges stay clean
P1, N1 = P0.copy(), N0.copy(); side = np.abs(P0[:, 1]) > .3; kill = np.zeros(len(T0), bool); cen = P0[T0].mean(1); cn = N0[T0].mean(1)
for wx in (FX, RX):
    ar = .378; dx, dz = P1[:, 0] - wx, P1[:, 2] - (WZ + .012); r = np.hypot(dx, dz); near = side & (np.abs(r - ar) < .0115) & (np.abs(N0[:, 1]) > .25)
    for i in np.nonzero(near)[0]: h = hit((wx + dx[i] / r[i] * ar, 3 * np.sign(P1[i, 1]), WZ + .012 + dz[i] / r[i] * ar), (0, -np.sign(P1[i, 1]), 0)); P1[i], N1[i] = h if h else (P1[i], N1[i])
    kill |= (np.hypot(cen[:, 0] - wx, cen[:, 2] - (WZ + .012)) < ar) & (np.abs(cen[:, 1]) > .3)
def lowest(view, ys, ok, start): # lowest height at which the bodywork still exists across a span, so trim can be fitted to it
    o = 0.
    for y in ys:
        z = start; assert (lambda h: h is not None and ok(h[0][0]))(hit(*VIEW[view](1, y, z))), f'{view} scan starts off the bodywork at y={y:.2f}'
        while z > .2 and (lambda h: h is not None and ok(h[0][0]))(hit(*VIEW[view](1, y, z))): z -= .004
        o = max(o, z + .004)
    return o
ZF, ZB = lowest("front", np.linspace(-.46, .46, 13), lambda x: x > 1.7, .47), lowest("back", np.linspace(-.78, .78, 17), lambda x: x < -1.95, .70); print(f"[car] bodywork ends at {ZF:.3f} m in front, {ZB:.3f} m behind"); assert .25 < ZF < .42 and .42 < ZB < .66, (ZF, ZB); MB, MT = ZF + .012, max(ZF + .10, .452); TB = ZB + .012
MO = np.array([(.50 * math.copysign(abs(math.cos(a)) ** .55, math.cos(a)), (MB + MT) / 2 + (MT - MB) / 2 * math.copysign(abs(math.sin(a)) ** .7, math.sin(a))) for a in np.linspace(0, math.tau, 96, endpoint=False)]); kill |= inside(MO, cen[:, 1:]) & (cen[:, 0] > 1.75)
WS = rounded([(.600, .928), (.545, 1.108), (-.545, 1.108), (-.600, .928)], .045); SW = rounded([(.60, .838), (.17, 1.076), (-.30, 1.098), (-.78, 1.040), (-1.04, .930), (-.96, .885), (-.30, .826)], .04); RW = rounded([(-.72, .45), (-.72, -.45), (-1.66, -.47), (-1.66, .47)], .08)
shrink = lambda p, k: p.mean(0) + (p - p.mean(0)) * k
kill |= inside(WS.mean(0) + (WS - WS.mean(0)) * [.965, .88], cen[:, 1:]) & (cen[:, 0] > -.1) & (cen[:, 0] < 1.0); kill |= inside(shrink(SW, .968), cen[:, [0, 2]]) & (np.abs(cen[:, 1]) > .42); kill |= inside(shrink(RW, .972), cen[:, :2]) & (cen[:, 2] > .80)
keep = T0[~kill]; used = np.unique(keep); rm = np.full(len(P0), -1); rm[used] = np.arange(len(used)); add(P1[used], rm[keep], PAINT, 0, N1[used]); inner = P1 - N1 * .012; add(inner[used], rm[keep][:, [0, 2, 1]], DARK, 0, -N1[used])
def pane(view, poly, s=1): # glass with a rubber gasket border and a bright outer trim
    F = [0, .25, .5, .68, .78, .83, .85, 1.] if view == 'front' else [0, .25, .5, .7, .82, .88, .918, 1.]; k = len(poly); pts, ns = proj(view, np.vstack([poly.mean(0)[None]] + [shrink(poly, f) for f in F[1:]]), s, .004); f = [(0, 1 + i, 1 + (i + 1) % k) for i in range(k)] + [t for r in range(len(F) - 2) for i in range(k) for t in ((1 + r * k + i, 1 + (r + 1) * k + i, 1 + r * k + (i + 1) % k), (1 + r * k + (i + 1) % k, 1 + (r + 1) * k + i, 1 + (r + 1) * k + (i + 1) % k))]; f = np.array(f); g = np.cross(pts[f[0, 1]] - pts[f[0, 0]], pts[f[0, 2]] - pts[f[0, 0]]); f = f if g @ ns[0] > 0 else f[:, [0, 2, 1]]; cut = k + 2 * k * 5
    bd = [proj(view, shrink(poly, q), s, -.019) for q in ((.915, .95, .985, 1.012) if view == 'side' else (.84, .90, .96, 1.01) if view == 'front' else (.915, .97, 1.02, 1.05))]; bp, bn = np.concatenate([q[0] for q in bd]), -np.concatenate([q[1] for q in bd]); bf = np.array([t for r in range(3) for i in range(k) for t in ((r * k + i, (r + 1) * k + i, r * k + (i + 1) % k), (r * k + (i + 1) % k, (r + 1) * k + i, (r + 1) * k + (i + 1) % k))]); add(bp, bf, TRIM, 0, bn) # cabin-side surround hides the cut metal
    add(pts, f[:cut], GLASS, 0, ns); add(pts + ns * .001, f[cut:], BLACK, 0, ns); p, n = proj(view, poly, s, .002); tube(p, .0045, CHROME, 0, 8, True, n, .6)
pane("front", WS); pane("top", RW); [pane("side", SW, s) for s in (1, -1)]
gap = lambda view, pts, s=1, w=.0021: (lambda q: tube(q[0], w, BLACK, 0, 5, False, q[1], .5))(proj(view, pts, s, -.0004)); dense = lambda p, n=26: np.concatenate([np.linspace(p[i], p[i + 1], n, endpoint=i == len(p) - 2) for i in range(len(p) - 1)])
curve = lambda p, n=70: (lambda t, q: np.stack([spline(t, q[:, 0])(np.linspace(0, t[-1], n)), spline(t, q[:, 1])(np.linspace(0, t[-1], n))], 1))(np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array(p, float), axis=0), axis=1))]), np.array(p, float))
slab = lambda view, poly, mat, off, s=1: (lambda q: (lambda t: add(q[0], t if np.cross(q[0][t[0, 1]] - q[0][t[0, 0]], q[0][t[0, 2]] - q[0][t[0, 0]]) @ q[1][0] > 0 else t[:, [0, 2, 1]], mat, 0, q[1]))(np.array([(0, 1 + i, 1 + (i + 1) % len(poly)) for i in range(len(poly))] + [t for r_ in range(5) for i in range(len(poly)) for t in ((1 + r_ * len(poly) + i, 1 + (r_ + 1) * len(poly) + i, 1 + r_ * len(poly) + (i + 1) % len(poly)), (1 + r_ * len(poly) + (i + 1) % len(poly), 1 + (r_ + 1) * len(poly) + i, 1 + (r_ + 1) * len(poly) + (i + 1) % len(poly)))])))(proj(view, np.vstack([poly.mean(0)[None]] + [shrink(poly, f) for f in (.2, .4, .6, .8, .93, 1.)]), s, off))
for s in (1, -1):
    gap("side", curve([(.62, .80), (.66, .64), (.65, .42), (.56, .235)]), s, .0026); gap("side", curve([(-.52, .820), (-.585, .66), (-.50, .42), (-.40, .235)]), s, .0026); gap("side", dense([(.56, .235), (-.40, .235)], 70), s, .0026)
    slab("side", rounded([(-.30, .712), (-.44, .716), (-.44, .694), (-.30, .690)], .010), CHROME, .0012, s) # flush handle
    slab("side", rounded([(-.60, .565), (-.83, .600), (-.80, .440), (-.64, .420)], .035), BLACK, .0016, s); [(lambda q: tube(q[0], .0035, CHROME, 0, 6, False, q[1]))(proj("side", [(-.615 - .01 * k, .545 - .035 * k), (-.815 + .004 * k, .575 - .035 * k)], s, .005)) for k in range(4)] # side intake
    p, n = proj("side", dense([(.95, .205), (-.86, .205)], 90), s, .004); tube(p, .016, CHROME, 0, 10, False, n, .8) # gloss sill blade
    for wx, ar in ((FX, .378), (RX, .378)):
        p, n = proj("side", [(wx + math.cos(a) * ar, WZ + .012 + math.sin(a) * ar) for a in np.linspace(-.18, math.pi + .18, 80)], s); tube(p - n * .003, .0085, PAINT, 0, 10, False, n)
        th = np.linspace(-.2, math.pi + .2, 60); e = proj("side", [(wx + math.cos(a) * (ar + .004), WZ + .012 + math.sin(a) * (ar + .004)) for a in th], s)[0]; lin = [q for i, a in enumerate(th) for q in ((wx + math.cos(a) * (ar + .014), s * .46, WZ + .012 + math.sin(a) * (ar + .014)), (e[i, 0], e[i, 1] - s * .004, e[i, 2]))] + [(wx, s * .46, WZ)]; f = [t for i in range(59) for t in ((2 * i, 2 * i + 1, 2 * i + 2), (2 * i + 1, 2 * i + 3, 2 * i + 2))] + [(120, 2 * i, 2 * i + 2) for i in range(59)]; add(lin, f + [t[::-1] for t in f], DARK)
    # headlamps: smoked lens swept along the wing, with a thin light blade and two projectors
    HL = rounded([(s * .44, .548), (s * .60, .590), (s * .815, .655), (s * .845, .622), (s * .70, .552), (s * .50, .512)], .018); slab("front", HL, CHROME, .0022); p, n = proj("front", curve([(s * .46, .543), (s * .60, .580), (s * .72, .616), (s * .825, .646)], 50), 1, .006); tube(p, .0042, LAMP, 0, 8, False, n)
    for yy, zz in ((.585, .556), (.685, .586)): h = hit((4, s * yy, zz), (-1, 0, 0)); lathe(h[0], h[1], [(.021, .003), (.020, .008), (.016, .009)], ALLOY, 0, 24); lathe(h[0], h[1], [(.016, .006), (.010, .009), (.0001, .010)], LAMP, 0, 20)
    slab("front", rounded([(s * .60, .440), (s * .73, .455), (s * .74, .345), (s * .63, .325)], .03), BLACK, .002); p, n = proj("front", [(s * .655, .435), (s * .670, .345)], 1, .008); tube(p, .004, CHROME, 0, 6, False, n)
    # tail: two light blades wrapping into the flanks
    for zz, w0, w1 in ((.712, .16, .735), (.668, .30, .735)): p, n = proj("back", [(s * q, zz + .010 * ((q - w0) / (w1 - w0)) ** 3) for q in np.linspace(w0, w1, 60)], 1, .004); tube(p, .0115, RED, 0, 10, False, n, .6)
    for yy in (.42, .55): lathe((-2.105, s * yy, .405), (-1, 0, 0), [(.040, -.16), (.045, 0), (.047, .030), (.043, .036), (.038, .030), (.036, -.14), (.0001, -.14)], ALLOY, 0, 34)
    b = hit((.50, 3 * s, .80), (0, -s, 0))[0]; tube([b, b + (-.005, s * .06, .030), b + (-.015, s * .10, .050)], [.013, .010, .012], CHROME, 0, 10, False, None, .6); box(b + np.array([-.01, s * .155, .075]), (.052, .082, .044), PAINT, 0, .62); add([b + np.array([-.0635, s * .155 + y, .075 + z]) for y in (-.066, .066) for z in (-.031, .031)], [(0, 1, 2), (1, 3, 2)], MIRROR, 0, [(-1, 0, 0)] * 4)
gap("top", curve([(.86, -.64), (1.2, -.60), (1.62, -.52), (1.93, -.36)], 70), 1, .0024); gap("top", curve([(.86, .64), (1.2, .60), (1.62, .52), (1.93, .36)], 70), 1, .0024); gap("top", curve([(1.93, -.36), (1.985, 0), (1.93, .36)], 50), 1, .0024); gap("top", dense([(-1.74, -.60), (-1.74, .60)], 60), 1, .0024); [gap("top", dense([(-1.74, .60 * q), (-2.06, .58 * q)], 20), 1, .0024) for q in (1, -1)]
for q in (1, -1): slab("top", rounded([(1.42, q * .16), (1.66, q * .15), (1.62, q * .27), (1.45, q * .30)], .025), BLACK, .0016) # bonnet vents
p, n = proj("front", MO, 1, .001); tube(p, .006, CHROME, 0, 10, True, n); add([(1.98, y, z) for y in (-.50, .50) for z in (MB - .01, MT + .004)], [(0, 1, 2), (1, 3, 2), (0, 2, 1), (1, 2, 3)], DARK)
for k in range(15): y = -.46 + k * .92 / 14; tube([(2.250 - .20 * abs(y / .5) ** 2.2, y, MB + .006), (2.257 - .20 * abs(y / .5) ** 2.2, y + .012, MT - .006)], .0032, CHROME, 0, 6)
for k in range(3): z = MB + (MT - MB) * (k + 1) / 4; tube([(2.262 - .20 * abs(y / .5) ** 2.2, y, z) for y in np.linspace(-.49, .49, 40)], .0032, CHROME, 0, 6)
y = np.linspace(-.80, .80, 70); spl = np.array([(2.335 - .52 * abs(q / .80) ** 2.6, q, .212 + .02 * abs(q / .8) ** 2) for q in y]); add(np.vstack([spl, spl - [.34, 0, -.012], spl - [0, 0, .016], spl - [.34, 0, .006]]), [t for i in range(69) for t in ((i, i + 1, 70 + i), (i + 1, 71 + i, 70 + i), (140 + i, 210 + i, 141 + i), (141 + i, 210 + i, 211 + i), (i, 140 + i, i + 1), (i + 1, 140 + i, 141 + i))], CHROME) # splitter
slab("back", rounded([(-.75, .612), (.75, .612), (.75, .748), (-.75, .748)], .022, 8, 24), BLACK, .0016)
# diffuser: one curved undertray rising out from beneath the car into the tail, closed at the sides, with fins standing in it
pf = curve([(-1.55, .170), (-1.80, .215), (-1.98, .300), (-2.085, .400), (-2.120, .500), (-2.112, ZB + .006)], 40); yy = np.linspace(-1, 1, 41); hwid = np.interp(pf[:, 0], [-2.12, -1.9, -1.55], [.755, .79, .80]); dv = np.array([(x, q * w, z + .020 * abs(q) ** 6) for (x, z), w in zip(pf, hwid) for q in yy]); dt_ = [t for i in range(39) for k in range(40) for t in ((i * 41 + k, i * 41 + k + 1, (i + 1) * 41 + k), (i * 41 + k + 1, (i + 1) * 41 + k + 1, (i + 1) * 41 + k))]; add(dv, dt_, CHROME)
for y in (-.66, -.28, -.095, .095, .28, .66):
    top = pf[6:34]; bot = np.stack([top[:, 0] - .012, np.maximum(top[:, 1] - .075 * np.sin(np.linspace(.35, math.pi * .93, len(top))), .135)], 1)
    for e_ in (-.0055, .0055): m_ = len(top); add([(x, y + e_, z) for x, z in np.vstack([top, bot])], [t for i in range(m_ - 1) for t in ((i, i + 1, m_ + i), (i + 1, m_ + i + 1, m_ + i))], CHROME)
    tube([(x, y, z) for x, z in bot], .0058, CHROME, 0, 8)
tube([(-2.126, q, .505 + .018 * abs(q / .74) ** 6) for q in np.linspace(-.74, .74, 60)], .009, CHROME, 0, 8)
# cabin and underfloor
ux = np.linspace(-1.90, 2.05, 60); uw = np.array([max(.02, float(KW[8](x)) - .04) for x in ux]); uz = np.array([float(KH[8](x)) + .012 for x in ux]); uf = [t for i in range(59) for t in ((2 * i, 2 * i + 2, 2 * i + 1), (2 * i + 1, 2 * i + 2, 2 * i + 3))]; add([(x, sg * w, z) for x, w, z in zip(ux, uw, uz) for sg in (-1, 1)], uf + [t[::-1] for t in uf], DARK)
add([(x, y, z) for x, z in ((.95, .30), (.55, .24), (-.75, .24), (-1.05, .42), (-1.55, .74)) for y in (-.62, .62)], [t for i in range(4) for t in ((2 * i, 2 * i + 2, 2 * i + 1), (2 * i + 1, 2 * i + 2, 2 * i + 3))] + [t[::-1] for i in range(4) for t in ((2 * i, 2 * i + 2, 2 * i + 1), (2 * i + 1, 2 * i + 2, 2 * i + 3))], DARK); box((.62, 0, .800), (.15, .70, .060), DARK, 0, .45); box((.50, 0, .838), (.035, .70, .020), LEATHER, 0, .5); box((-.15, 0, .36), (.62, .085, .12), DARK, 0, .4)
for s in (1, -1):
    box((-.16, s * .33, .405), (.245, .205, .075), LEATHER, 0, .42); box((-.455, s * .33, .640), (.072, .205, .270), LEATHER, 0, .45); [tube([(-.395 + .01 * math.sin(k), s * .33 + y, .44), (-.378, s * .33 + y, .66), (-.392, s * .33 + y, .86)], .016, LEATHER, 0, 8) for k, y in enumerate((-.12, -.06, 0, .06, .12))]; box((-.46, s * .33, .955), (.042, .115, .058), LEATHER, 0, .5); box((-.1, s * .745, .56), (.5, .022, .17), LEATHER, 0, .3)
for y in (.33 - .075, .33 + .075): lathe((.372, y, .805), (-1, 0, .12), [(.050, 0), (.051, .008), (.045, .011)], CHROME, 0, 30); lathe((.366, y, .806), (-1, 0, .12), [(.045, 0), (.0001, .001)], GAUGE, 0, 30)
[lathe((.372, y, .812), (-1, 0, .12), [(.026, 0), (.027, .006), (.022, .008), (.022, .003), (.0001, .003)], CHROME, 0, 22) for y in (.04, -.03, -.10)]; tube([(-.02, 0, .47), (-.035, 0, .60)], .006, CHROME); lathe((-.036, 0, .60), (0, 0, 1), [(.0001, -.004), (.016, .004), (.022, .020), (.016, .036), (.0001, .042)], WOOD, 0, 18)
sc, sa = np.array([.20, .33, .745]), np.array([-.94, 0, .34]); sa /= np.linalg.norm(sa); e1, e2 = np.array([0, 1., 0]), np.cross(sa, [0, 1., 0]); cir = lambda r, h=0: [sc + sa * h + (e1 * math.cos(a) + e2 * math.sin(a)) * r for a in np.linspace(0, math.tau, 64, endpoint=False)]; tube(cir(.185), .0125, WOOD, 5, 12, True); lathe(sc - sa * .035, sa, [(.034, 0), (.036, .012), (.024, .020), (.0001, .021)], ALLOY, 5, 26); [tube([sc - sa * .022 + (e1 * math.cos(a) + e2 * math.sin(a)) * .03, sc + (e1 * math.cos(a) + e2 * math.sin(a)) * .178], .0075, ALLOY, 5, 8, False, None, .45) for a in (math.pi * .5 + math.pi, .12, math.pi - .12)]; tube([sc - sa * .04, sc - sa * .30], .018, DARK)
# wheels: ten slim spokes in pairs, deep dish at the back, filling the arches
for b, (wx, s) in enumerate(((FX, 1), (FX, -1), (RX, 1), (RX, -1)), 1):
    hw = .122 if wx == FX else .150; o = np.array([wx, s * (.925 - hw - (.012 if wx == FX else -.008)), WZ]); A = (0, s, 0); RR = .262; pr = [(RR - .006, -hw * .90), (RR + .008, -hw * .99), (.305, -hw * 1.0), (.326, -hw * .93), (.3355, -hw * .80)]
    for g in np.linspace(-.62, .62, 4) * hw: pr += [(.338, g - .006), (.3305, g - .0045), (.3305, g + .0045), (.338, g + .006)]
    lathe(o, A, pr + [(.3355, hw * .80), (.326, hw * .93), (.305, hw * 1.0), (RR + .008, hw * .99), (RR - .006, hw * .90)], TYRE, b, 96); lathe(o, A, [(RR - .004, -hw * .88), (RR + .004, -hw * .95), (RR - .010, -hw * .86), (.236, -hw * .5), (.232, 0), (.238, hw * .55), (RR - .012, hw * .80), (RR + .006, hw * .955), (RR + .002, hw * .985), (RR - .012, hw * .90)], ALLOY, b, 96)
    lathe(o, A, [(.0001, hw * .10), (.062, hw * .10), (.064, hw * .42), (.052, hw * .50), (.030, hw * .52), (.028, hw * .47), (.0001, hw * .47)], ALLOY, b, 40); lathe(o - np.array([0, s * hw * .10, 0]), A, [(.07, -.016), (.188, -.016), (.188, .016), (.07, .016)], DISC, b, 72)
    for k in range(10):
        a0 = (k // 2) * math.tau / 5 + (.17 if k % 2 else -.17); u = lambda a, r_, h_: o + np.array([math.cos(a) * r_, s * h_, math.sin(a) * r_]); sp = np.array([u(a0 * 1. + (.10 if k % 2 == 0 else -.10) * (1 - q), .050 + (RR - .062) * q, hw * (.40 + .46 * q ** 1.7)) for q in np.linspace(0, 1, 9)]); tube(sp, [.0170 - .0045 * q for q in np.linspace(0, 1, 9)], ALLOY, b, 10, False, np.tile([0, s, 0.], (9, 1)), .62)
    for k in range(5): a0 = k * math.tau / 5 + math.pi / 5; q = o + np.array([math.cos(a0) * .041, s * hw * .46, math.sin(a0) * .041]); lathe(q, A, [(.0075, 0), (.0075, .010), (.0001, .011)], DISC, b, 10)
    ca = [(wx + .150 * math.cos(q) * (1 if wx == FX else -1), s * (o[1] * s - hw * .10), WZ + .150 * math.sin(q)) for q in np.linspace(-.55, .55, 9)]; tube(ca, .040, AMBER, 0, 12, False, np.tile([0, s, 0.], (9, 1)), .9) # caliper stays with the car
v, n, t, m, bo = np.concatenate(V), np.concatenate(N), np.concatenate(T), np.concatenate(M), np.concatenate(BO); print("[car] trim aimed at nothing:", sorted({(q[0], round(q[1], 1), round(q[2], 1)) for q in MISS}) or "none", len(MISS)); ar = np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1); t = t[ar > 1e-12]
ex = lambda a: a[:, [1, 2, 0]]; vb = np.zeros(len(v), np.dtype([("p", "<f4", 3), ("n", "<i2", 4), ("i", "u1", 4)])); vb["p"] = ex(v); vb["n"][:, :3] = np.round(ex(n) * 32767); vb["i"][:, 0] = bo; vb["i"][:, 1] = m
order = np.argsort(m[t[:, 0]] == GLASS, kind="stable"); t = t[order]; solid = int((m[t[:, 0]] != GLASS).sum()) * 3; hub = [[0, 0, 0]] + [[s * TRACK, WZ, wx] for wx, s in ((FX, 1), (FX, -1), (RX, 1), (RX, -1))] + [[sc[1], sc[2], sc[0]]]
hd = json.dumps({"vertices": len(v), "indices": int(t.size), "solid": solid, "stride": 24, "pivots": hub, "steerAxis": [float(sa[1]), float(sa[2]), float(sa[0])], "wheelRadius": WR}).encode(); hd += b" " * (-len(hd) % 4)
open(f"{ROOT}/public/assets/car.bin", "wb").write(np.uint32(len(hd)).tobytes() + hd + vb.tobytes() + t.astype("<u4").tobytes()); print(f"[car] {len(v)} verts, {len(t)} tris, length {np.ptp(v[:, 0]):.2f} width {np.ptp(v[:, 1]):.2f} height {v[:, 2].max():.2f} m, lowest {v[:, 2].min():.3f}, finite {bool(np.isfinite(v).all() and np.isfinite(n).all())}")
# ---- beauty check, lit by the real sky
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; me = bpy.data.meshes.new("car"); me.from_pydata(v.tolist(), [], t.tolist()); ob = bpy.data.objects.new("car", me); S.collection.objects.link(ob); me.shade_smooth(); me.normals_split_custom_set_from_vertices(n.tolist())
LOOK = {PAINT: ((.50, .095, .012), .55, .34, 1), GLASS: ((.9, .95, .93), 0, .0, 0), CHROME: ((.012, .012, .014), 0, .10, 1), BLACK: ((.012, .012, .012), 0, .6, 0), TYRE: ((.018, .018, .018), 0, .75, 0), ALLOY: ((.20, .20, .21), 1, .28, 0), LEATHER: ((.30, .13, .05), 0, .5, 0), DARK: ((.012, .012, .012), 0, .8, 0), LAMP: ((1, 1, 1), 0, .2, 0), MIRROR: ((.95, .95, .95), 1, .03, 0), RED: ((.8, .01, .01), 0, .1, 0), AMBER: ((.75, .42, .02), 0, .3, 1), WOOD: ((.22, .08, .025), 0, .25, 1), GAUGE: ((.02, .02, .02), 0, .2, 0), DISC: ((.4, .4, .4), 1, .35, 0), PLATE: ((.7, .68, .6), 0, .4, 0)}
for k in range(16):
    mt = bpy.data.materials.new(str(k)); mt.use_nodes = True; p = mt.node_tree.nodes["Principled BSDF"]; col, met, ro, cc = LOOK[k]; p.inputs["Base Color"].default_value = (*col, 1); p.inputs["Metallic"].default_value = met; p.inputs["Roughness"].default_value = ro; p.inputs["Coat Weight"].default_value = cc; p.inputs["Coat Roughness"].default_value = .02
    if k in (LAMP, RED): p.inputs["Emission Color"].default_value = (*col, 1); p.inputs["Emission Strength"].default_value = 6 if k == LAMP else 3
    if k == GLASS: p.inputs["Transmission Weight"].default_value = 1; p.inputs["IOR"].default_value = 1.05; p.inputs["Roughness"].default_value = 0; p.inputs["Coat Weight"].default_value = 1
    me.materials.append(mt)
me.polygons.foreach_set("material_index", m[t[:, 0]].astype(np.int32)); me.update(); bpy.ops.mesh.primitive_plane_add(size=200); g = bpy.context.object; gm = bpy.data.materials.new("g"); gm.use_nodes = True; gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.05, .05, .052, 1); gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .85; g.data.materials.append(gm)
W = bpy.data.worlds.new("w"); S.world = W; W.use_nodes = True; nt = W.node_tree; sky = glob.glob(f"{ROOT}/art/source/spaichingen_hill/*.hdr"); bg = nt.nodes["Background"]
if sky: e = nt.nodes.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(sky[0]); nt.links.new(e.outputs[0], bg.inputs[0]); mp = nt.nodes.new("ShaderNodeMapping"); tc = nt.nodes.new("ShaderNodeTexCoord"); mp.inputs["Rotation"].default_value[2] = 2.2; nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0])
else: bg.inputs[0].default_value = (.5, .6, .8, 1); print("[car] sky not downloaded yet, using a flat one")
S.render.engine = "CYCLES"; S.cycles.samples = 40; S.cycles.use_denoising = True; S.cycles.device = "CPU"; S.view_settings.view_transform = "AgX"; S.render.resolution_x, S.render.resolution_y = 1100, 620
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; cam.data.lens = 56
for i, (e, a_) in enumerate((((5.0, 3.3, 1.05), (.2, 0, .50)), ((-5.4, 2.9, 1.35), (-.2, 0, .50)), ((4.1, .9, 1.35), (1.5, 0, .50)), ((-5.6, 0.0, 1.45), (0, 0, .52)))): cam.location = e; cam.rotation_euler = (Vector(a_) - Vector(e)).to_track_quat("-Z", "Y").to_euler(); S.render.filepath = f"{ROOT}/art/shots/car-{i}.png"; bpy.ops.render.render(write_still=True)

sys.exit(1 if len(MISS) > 0 else 0)
