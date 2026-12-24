"""What the S15's driver touches: two bucket seats, their six-point belts, the inside of the doors and the ceiling. The seats are sculpted, not built from flat pieces: a carbon shell, a cloth lining turned over its rim, loose cushions with real gaps between them, moulded guides where the belts pass through.
Metres, game axes: x to the car's left, y up, z forwards. A seat is made round x = 0 and set in place afterwards."""
import math
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from kit import spline; from shop import Shop, turn, orient, unit; from sculpt import *
from z_cab import ring2, pierced, screw; PI = math.pi; SEAT = .358
def smooth(P, n=6): return spline(P, n)[:, :2] if len(P[0]) == 2 else spline(P, n)
def ring(P, n=5): P = list(P[:-1]) if tuple(P[0]) == tuple(P[-1]) else list(P); m = len(P); Q = spline(P[-2:] + P + P[:3], n); return Q[2 * n:(m + 2) * n][:, :2] # a closed outline without a corner where it begins
LINE = smooth([(.150, .300), (.140, .326), (.110, .339), (.055, .337), (-.05, .316), (-.17, .292), (-.255, .285), (-.312, .303), (-.345, .352), (-.378, .440), (-.411, .535), (-.439, .620), (-.462, .700), (-.483, .780), (-.502, .860), (-.521, .960), (-.538, 1.060), (-.550, 1.140)], 4) # what a back and two legs would lean on: (z, y)
FRONT = [(.128, .305), (.139, .330), (.134, .362), (.108, .386), (.03, .409), (-.08, .432), (-.165, .456), (-.232, .500), (-.279, .560), (-.309, .620), (-.329, .675), (-.341, .725), (-.352, .772), (-.379, .815), (-.425, .858), (-.468, .905), (-.497, .955), (-.518, 1.02), (-.530, 1.075), (-.541, 1.104)] # the edge of the bolsters, from the knees up to the head
REAR = [(-.556, 1.108), (-.567, 1.085), (-.563, 1.02), (-.550, .940), (-.534, .860), (-.514, .780), (-.4915, .700), (-.4680, .620), (-.441, .535), (-.411, .445), (-.379, .350), (-.352, .290), (-.310, .262), (-.24, .254), (-.12, .259), (0, .272), (.09, .287)]
SIDE = smooth(FRONT + REAR + FRONT[:1], 3)[:-1]; WRAP = smooth(FRONT, 3); WRAP = np.concatenate([[(.20, .20)], WRAP + 0, [(-.60, 1.20), (-.80, 1.10), (-.70, .10)]]) # the lining turns over the front edge only, so its outline runs far out behind
WY = A([.20, .28, .34, .42, .50, .58, .65, .71, .76, .80, .84, .88, .93, 1.0, 1.06, 1.12]); WX = A([.200, .206, .216, .227, .224, .219, .232, .250, .257, .251, .226, .194, .167, .150, .138, .120])
YY = np.linspace(.2, 1.12, 400); WW = np.convolve(np.pad(np.interp(YY, WY, WX), 14, 'edge'), np.hanning(29) / np.hanning(29).sum(), 'valid'); HALF = lambda y: np.interp(y, YY, WW).astype(f4)
FACE = np.concatenate([[(w, y) for y, w in zip(YY[::9], WW[::9]) if y < 1.045], [(.1445 * math.cos(a) ** .55, 1.045 + .062 * math.sin(a) ** .8) for a in np.linspace(.05, PI / 2, 9)]]); FACE = np.concatenate([FACE, [(-x, y) for x, y in FACE[::-1][1:]]]) # from the front
THICK = lambda y: np.interp(y, [.30, .45, .60, .74, .84, .92, 1.0], [.034, .036, .038, .036, .030, .022, .018]).astype(f4)
SLOT = lambda p: frame(np.abs(p[..., 0]) - .078, p[..., 1] - .769 - (p[..., 2] + .49) * .10, .0365, .0150, .0150); LAP = lambda p: frame(p[..., 2] + .262, p[..., 1] - .372, .034, .0140, .0140); CROTCH = lambda p: frame(p[..., 0], p[..., 2] + .030, .040, .0125, .0125)
def room(p): # the hollow a body sits in; negative inside it. Also how high above the lining, and how far from the side, every place is
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; d = poly(z, y, np.concatenate([LINE, [(1.2, 1.4), (1.2, .30)]])); side = x - HALF(y) + THICK(y) - .10 * cl(-d, 0, .12); return both(d, side, .052), -d, -side
def body(p):
    q = room(p)[0]; b = both(poly(p[..., 2], p[..., 1], SIDE), poly(p[..., 0], p[..., 1], FACE), .024); b = both(b, -q, .020); b = less(b, np.maximum(SLOT(p) - .002, np.abs(p[..., 2] + .49) - .06), .004); b = less(b, np.maximum(LAP(p) - .002, np.abs(np.abs(p[..., 0]) - .20) - .06), .004); return less(b, np.maximum(CROTCH(p) - .002, np.abs(p[..., 1] - .30) - .06), .004), q
def border(p, q): return both(poly(p[..., 2], p[..., 1], WRAP) + .021, .015 - q, .004) # below zero: bare shell
def lining(p): b, q = body(p); return both(b, -border(p, q) + .0012, .005)
def shell(p): b, q = body(p); return both(b + .0022, border(p, q) + .0012, .004)
seam = lambda v, at, w=.0045, deep=.0062: sum(deep * np.exp(-((v - a) / w) ** 2) for a in at)
def pillow(d2, h, thick, r, crown): c = crown * step(0., -.055, d2); return slab(d2, h - (thick + c) * .5 + .004, (thick + c) * .5 + .004, r)
def cushions(p): # each lies on the lining and is a little higher in the middle
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; q, h, w = room(p); up = step(-.02, .02, y - .33 - (z + .30) * .9)
    base = pillow(frame(x, z + .093, .150 - .012 * step(-.05, .10, z), .181, .045), h, .026, .013, .010) + seam(z, (-.215, -.150, -.085, .020, .062)) * step(.128, .118, np.abs(x)) + seam(np.abs(x), (.122,)); base = less(base, CROTCH(p) - .004, .006); base = np.maximum(base, y - .44 + (z + .25) * 0)
    back = pillow(frame(x, y - .548, .150 + .010 * step(.50, .68, y), .150, .045), h, .024, .013, .009) + seam(y, (.445, .497, .549, .601, .653)) * step(.122, .112, np.abs(x)) + seam(np.abs(x), (.117,)); back = np.maximum(back, z + .20 + (y - .40) * .3)
    head = pillow(frame(x, y - .925, .106 - .012 * step(.93, 1.0, y), .098, .040), h, .022, .012, .009) + seam(np.abs(x), (.080,)) + seam(y, (.852,)) * step(.078, .07, np.abs(x)); head = np.maximum(head, z + .38)
    wing = slab(poly(z, y, WING), w - .004, .0125, .009) ; hip = slab(poly(z, y, HIP), w - .004, .0125, .009); return np.minimum(np.minimum(np.minimum(base, back), head), np.minimum(wing, hip))
WING = ring([(-.352, .700), (-.362, .765), (-.392, .800), (-.440, .815), (-.462, .790), (-.445, .720), (-.418, .640), (-.385, .610), (-.352, .640)], 4); HIP = ring([(.085, .372), (.095, .352), (.060, .345), (-.08, .333), (-.185, .322), (-.215, .345), (-.205, .400), (-.160, .426), (-.08, .407), (.02, .388)], 4)
def surface(p): return np.minimum(lining(p), cushions(p))
def guides(p): # the moulded mouths of the slots: a sleeve with a lip on both faces
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; q, h, w = room(p); s = SLOT(p); a = np.maximum(np.abs(s + .0002) - .0022, np.maximum(-poly(z, y, SIDE) - .06, np.abs(z + .49) - .05)); lip = lambda s, t: slab(np.abs(s - .0035) - .0050, t, .0032, .0028); rear = poly(z, y, REARLINE); a = np.maximum(a, np.maximum(h - .002, -rear - .002)); a = join(a, np.maximum(lip(s, h - .0005), np.abs(y - .77) - .05), .002); a = join(a, np.maximum(lip(s, rear + .0002), np.abs(y - .77) - .05), .002)
    l = LAP(p); o = np.abs(x) - HALF(y); b = np.maximum(np.maximum(np.abs(l + .0002) - .0022, np.abs(np.abs(x) - .20) - .05), np.maximum(-w - THICK(y) - .001, -w * 0 + w - .002)); b = join(b, np.maximum(lip(l, w - .0005), np.abs(np.abs(x) - .19) - .03), .002); b = join(b, np.maximum(lip(l, o + .0002), np.abs(np.abs(x) - .225) - .03), .002); return np.minimum(a, b)
REARLINE = np.concatenate([smooth(REAR, 3), [(.5, .29), (.5, 1.6), (-.55, 1.6)]]) # in front of the back of the shell
def stitches(s, C, O, m='stitch', every=.0050, long=.0036, r=.00055, lift=.0001):
    """Thread: each stitch a small arched bead of sixteen triangles that dips into the cloth at both ends."""
    C, O = np.asarray(C, float), np.asarray(O, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; k = max(1, int(L[-1] / every)); at = lambda t: np.array([np.interp(t, L, C[:, i]) for i in range(3)]); P, N = [], []
    for i in range(k):
        a, b = at(i * every), at(i * every + long); o = unit([np.interp(i * every + long / 2, L, O[:, j]) for j in range(3)]); t = unit(b - a); w = np.cross(t, o); ring = [(w, 1.), (o, 1.), (-w, 1.), (-o, 1.)]; Q = [(a - o * r * .6, .45), ((a + b) / 2 + o * (r * .75 + lift), 1.), (b - o * r * .6, .45)]
        for (c0, k0), (c1, k1) in zip(Q[:-1], Q[1:]):
            for g in range(4): d0, d1 = ring[g][0], ring[(g + 1) % 4][0]; q = [c0 + d0 * r * k0, c0 + d1 * r * k0, c1 + d1 * r * k1, c1 + d0 * r * k1]; n = [d0, d1, d1, d0]; f = [0, 1, 2, 0, 2, 3] if np.cross(q[1] - q[0], q[2] - q[0]) @ (d0 + d1) > 0 else [0, 2, 1, 0, 3, 2]; P += [q[j] for j in f]; N += [n[j] for j in f]
    s.soup(np.array(P), np.array(N), m)
def taut(f, C, w, lift=.0016, rounds=260, fix=()):
    """Pulls a belt tight over a shape: every point is drawn towards its neighbours, then pushed out until neither its middle nor its edges are inside anything."""
    C = spline(C, 7); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; n = max(12, int(L[-1] / .011)); C = np.stack([np.interp(np.linspace(0, L[-1], n), L, C[:, i]) for i in range(3)], 1); hold = np.zeros(n, bool); hold[[0, 1, -2, -1]] = True
    for a in fix: hold[np.argmin(np.linalg.norm(C - np.array(a), axis=1))] = True
    keep = C.copy(); O = slope(f, C.astype(f4), .003)
    for r in range(rounds):
        D = C.copy(); D[1:-1] = C[1:-1] * .4 + .3 * (C[:-2] + C[2:]); D[hold] = keep[hold]; T = np.gradient(D, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); S = np.cross(T, O); S /= np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-6); move = np.zeros(n)
        for e in (0, -.42, .42): move = np.maximum(move, lift - f((D + S * e * w).astype(f4)))
        if r % 6 == 0: G = slope(f, D.astype(f4), .004); O = np.stack([np.convolve(np.pad(G[:, i], 3, 'edge'), np.ones(7) / 7, 'valid') for i in range(3)], 1); O /= np.maximum(np.linalg.norm(O, axis=1, keepdims=True), 1e-6)
        D += O * (np.minimum(move, .004) * ~hold)[:, None]; C = D
    return C, O
def webbing(s, C, O, w, m='harness', t=.0013, start=0., n=2):
    """A woven strap with a real thickness: selvedges a little thicker, the middle slightly hollow, faces shaded round. The picture runs in metres, across and along."""
    C = spline(C, n); O = spline(O, n); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); S = np.cross(T, O); S /= np.linalg.norm(S, axis=1, keepdims=True); O = np.cross(S, T); L = start + np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]
    prof = np.array([(-1, 0, -1, 0), (-.985, .85, -.75, .66), (-.95, 1.25, -.15, 1), (-.90, 1.1, .12, 1), (-.45, .92, .04, 1), (0, .88, 0, 1), (.45, .92, -.04, 1), (.90, 1.1, -.12, 1), (.95, 1.25, .15, 1), (.985, .85, .75, .66), (1, 0, 1, 0), (.95, -.9, .1, -1), (-.95, -.9, -.1, -1), (-1, 0, -1, 0)]); k = len(prof); P = C[:, None] + S[:, None] * (prof[:, 0] * w / 2)[None, :, None] + O[:, None] * (prof[:, 1] * t)[None, :, None]; N = S[:, None] * prof[:, 2][None, :, None] + O[:, None] * prof[:, 3][None, :, None]; N /= np.linalg.norm(N, axis=2, keepdims=True); U = np.stack(np.broadcast_arrays((prof[:, 0][None] + 1) / 2 * w, L[:, None]), 2)
    i, j = np.meshgrid(np.arange(len(C) - 1), np.arange(k - 1), indexing='ij'); i, j = i.reshape(-1), j.reshape(-1); q = np.stack([i * k + j, i * k + j + 1, (i + 1) * k + j + 1, i * k + j, (i + 1) * k + j + 1, (i + 1) * k + j], 1); P, N, U = P.reshape(-1, 3), N.reshape(-1, 3), U.reshape(-1, 2); a, b, c = P[q[:, 0]], P[q[:, 1]], P[q[:, 2]]
    q = q.reshape(-1); nn = np.cross(P[q[1::3]] - P[q[0::3]], P[q[2::3]] - P[q[0::3]]); q = q.reshape(-1, 3); bad = np.einsum('ij,ij->i', nn, N[q].sum(1)) < 0; q[bad] = q[bad][:, ::-1]; q = q.reshape(-1); s.soup(P[q], N[q], m, U[q])
    for e, d in ((0, -1), (-1, 1)): c = C[e]; x = [c + S[e] * a * w / 2 + O[e] * b * t for a, b in ((-1, -.9), (1, -.9), (1, 1), (-1, 1))]; F = [0, 1, 2, 0, 2, 3]; F = F if np.cross(x[1] - x[0], x[2] - x[0]) @ (T[e] * d) > 0 else [0, 2, 1, 0, 3, 2]; s.soup(np.array([x[i] for i in F]), np.tile(T[e] * d, (6, 1)), m, np.tile([w / 2, 0.], (6, 1)))
    return C, O, T, S, L
def sewn(s, C, O, S, i, j, w, m='stitch', lift=.0014): # the box with a cross in it that holds a strap's end
    a, b = C[i], C[j]; at = lambda u, v: a + (b - a) * u + (S[i] * (1 - u) + S[j] * u) * v * w * .42 + (O[i] * (1 - u) + O[j] * u) * lift; o = (O[i] + O[j]) / 2
    for p, q in (((0, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (0, 1)), ((0, 1), (0, -1)), ((0, -1), (1, 1)), ((0, 1), (1, -1))): stitches(s, [at(*p), at(*q)], [o, o], m, .0036, .0026, .00042, .0001)
def bars(s, p, o, t, w): # the slide that sets a belt's length: a bent frame with a knurled bar across it
    F = np.stack([unit(np.cross(t, o)), t, o], 1); F = F if np.linalg.det(F) > 0 else F @ np.diag([-1, 1, 1])
    with s.at(p + o * .0030, F): pierced(s, ring2(w + .016, .046, .006, 4), [ring2(w + .001, .0095, .002, 2) @ np.eye(2) + A([0, -.0125]), ring2(w + .001, .0095, .002, 2) @ np.eye(2) + A([0, .0125])], .0026, 'alloyb', .0006); s.rod((-w / 2 - .003, 0, .0016), (w / 2 + .003, 0, .0016), .0036, 'alloyb', 14); s.box((w * .8, .012, .0022), (0, .027, .0042), 'alloyb', turn('X', 24), .0009)
def label(s, C, O, S, i, j, half, m='banner', lift=.0010, flip=False, uv=(0, 0, 1, 1)): # a woven tag, following the strap it is sewn to
    P, N, U = [], [], []; sg = -1 if flip else 1
    for k in range(i, j):
        for a, b in (((k, -1), (k, 1)),): q = [(k, -1), (k + 1, -1), (k + 1, 1), (k, 1)]; x = [C[c] + S[c] * v * half + O[c] * lift for c, v in q]; u = [(uv[0] + (uv[2] - uv[0]) * ((1 - (c - i) / (j - i)) if not flip else (c - i) / (j - i)), uv[1] + (uv[3] - uv[1]) * (.5 - .5 * v * sg)) for c, v in q]; r = [0, 1, 2, 0, 2, 3] if np.cross(x[1] - x[0], x[2] - x[0]) @ O[k] > 0 else [0, 2, 1, 0, 3, 2]; P += [x[g] for g in r]; N += [O[q[g][0]] for g in r]; U += [u[g] for g in r]
    s.soup(np.array(P), np.array(N), m, np.array(U))
def seat(s, tris=(13000, 6500, 8000, 3600)):
    lo, hi = (-.28, .23, -.60), (.28, 1.13, .17); out = lambda f, st, n, m: s.soup(*(a.astype(float) for a in solid(f, lo, hi, st, n)), m)
    out(lining, .0036, tris[0], 'seatc'); out(shell, .0038, tris[1], 'weave'); out(cushions, .0032, tris[2], 'spacer'); p, n = solid(guides, (-.26, .33, -.56), (.26, .82, -.20), .0016, tris[3]); s.soup(p.astype(float), n.astype(float), 'rubberp')
    def line(pts, d, m='stitch', every=.0050, long=.0036, r=.00055): # thread, laid on whatever is there
        Q, O = zip(*[hit(surface, np.array(c) - np.array(d) * .25, d) for c in pts]); ok = [i for i in range(len(Q)) if abs(float(surface(A(Q[i])[None])[0])) < .001]; Q, O = [Q[i] for i in ok], [O[i] for i in ok]; stitches(s, Q, O, m, every, long, r, .0001)
    F = spline(FRONT, 4); t = np.gradient(F, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); E = F + np.stack([-t[:, 1], t[:, 0]], 1) * .0215; f0 = lambda p: body(p)[0] # a bead of rubber where the cloth ends and the shell begins
    for q in (1, -1): Q = [hit(f0, (q * .40, y, z), (-q, 0, 0))[0] for z, y in E[3:-9]]; s.tube([p + np.array([q * .0002, 0, 0]) for p in Q[::2]], .0040, 'rubberp', 8, 2)
    y = float(E[-9][1]); hw = float(hit(f0, (.40, y, E[-9][0]), (-1, 0, 0))[0][0]); print('edge', y, hw)
    down, fwd = (0, -1, 0), unit((0, -.12, -1)); f = lambda a, b, n: np.linspace(a, b, n)
    for q in (1, -1):
        line([(q * .1285, .40, z) for z in f(-.235, .055, 34)], down); line([(q * .1155, .40, z) for z in f(-.235, .055, 34)], down); line([(q * .1235, y, -.35) for y in f(.425, .672, 30)], fwd); line([(q * .1105, y, -.35) for y in f(.425, .672, 30)], fwd); line([(q * .0855, y, -.40) for y in f(.860, .985, 16)], fwd)
    P, N = zip(*[hit(surface, (x, .965, -.30), fwd) for x in f(-.066, .066, 13)]); P, N = np.array(P), np.array(N); label(s, P[::-1], N[::-1], np.tile([0, 1., 0], (13, 1)), 0, 12, .0082, lift=.0007) # the maker's name on the head rest
def harness(s, k0):
    """Six points: two over the shoulders from the bar behind, two round the hips, two between the legs, all into one lock."""
    f = lambda p: np.minimum(surface(p), shell(p)); H, n = hit(f, (0, .60, -.112), (0, -1, 0)); d = unit(n * .6 + np.array([0, .8, .35])); H = H + d * .013; W = .050
    for q in (1, -1):
        C, O = taut(f, [(q * .078, .7235, -.512), (q * .078, .7480, -.506), (q * .078, .7655, -.494), (q * .078, .7700, -.470), (q * .080, .735, -.425), (q * .085, .62, -.375), (q * .080, .50, -.335), (q * .064, .41, -.27), (q * .040, .385, -.175), H + (q * .021, .001, -.030)], W, fix=[(q * .078, .7655, -.494)]); O[0], O[1] = unit((0, .6, -1)), unit((0, 1., -.5)); C, O, T, S, L = webbing(s, C, O, W)
        s.tube([(q * .078 + e, .700 + .0205 * math.cos(a), -.514 + .0205 * math.sin(a)) for e in (0,) for a in ()] or [(q * .078 - .001, .7, -.514), (q * .078 + .001, .7, -.514)], .001, 'harness', 5, 1) if False else None; R = [(q * .078, .700 + .0212 * math.cos(a), -.514 + .0212 * math.sin(a)) for a in np.linspace(.15, 2 * PI - .5, 22)]; webbing(s, np.array(R), np.array([unit((0, r[1] - .700, r[2] + .514)) for r in R]), W, n=1)
        i, j = np.searchsorted(L, .115), np.searchsorted(L, .300); webbing(s, C[i:j] + O[i:j] * .0042, O[i:j], .062, 'flock', .0036, n=1); g = np.searchsorted(L, .155), np.searchsorted(L, .255); label(s, C, O, S, g[0], g[1], .0066, lift=.0086, flip=q > 0); [stitches(s, C[i:j] + S[i:j] * v * .0275 + O[i:j] * .0082, O[i:j], 'stitch', .0050, .0036, .0005, .0001) for v in (1, -1)]
        a = np.searchsorted(L, .405); bars(s, C[a], O[a], T[a], W); b = np.searchsorted(L, .330); webbing(s, C[b:a][::-1] + O[b:a][::-1] * .0034, O[b:a][::-1], W * .98, n=1); sewn(s, C, O, S, b + 1, min(b + 4, a - 1), W * .8, lift=.0052)
        tongue(s, C[-1], H, d); e = len(C) - 1; sewn(s, C, O, S, e - 7, e - 3, W)
        C, O = taut(f, [(q * .262, .245, -.318), (q * .252, .300, -.300), (q * .232, .362, -.270), (q * .205, .374, -.258), (q * .172, .372, -.235), (q * .110, .372, -.170), H + (q * .034, .000, .004)], W, fix=[(q * .205, .374, -.258)]); O[0] = O[1] = unit((q, .2, .1)); C, O, T, S, L = webbing(s, C, O, W); s.lathe([(.006, -.004), (.0155, -.003), (.0155, .003), (.006, .004)], 'alloyb', C[0] + (0, -.010, 0), (q, 0, 0), 24); s.bolt(C[0] + (q * .003, -.010, 0), (q, 0, 0), .013, 'zinc'); a = np.searchsorted(L, L[-1] - .100); bars(s, C[a], O[a], T[a], W); tongue(s, C[-1], H, d); e = len(C) - 1; sewn(s, C, O, S, e - 7, e - 3, W)
        C, O = taut(f, [(q * .020, .290, -.030), (q * .020, .330, -.030), (q * .021, .372, -.034), (q * .019, .378, -.055), H + (q * .012, -.002, .032)], .036, rounds=60, fix=[(q * .020, .330, -.030)]); webbing(s, C, O, .036); tongue(s, C[-1], H, d, .026)
    R = orient(d); s.lathe([(0, -.0075), (.0300, -.0075), (.0325, -.005), (.0325, .0030), (.0305, .0055), (.0290, .0060), (.0285, .0052), (.0215, .0052), (.0210, .0060)], 'alloyb', H, d, 56); s.lathe([(.0205, .0040), (.0205, .0085), (.0190, .0102), (.0120, .0110), (.0116, .0104), (0, .0104)], 'satinp', H, d, 48)
    with s.at(H, R): # the lever: three wings, turned either way to let go
        for a in (90, 210, 330):
            with s.at((0, .0100, 0), turn('Y', a)): s.prism([(.006, -.0052), (.0275, -.0036), (.0300, 0), (.0275, .0036), (.006, .0052)], .0062, 'red', (0, .0015, 0), turn('X', -90), .0016)
        s.lathe([(.0088, .0095), (.0088, .0146), (.0076, .0156), (0, .0158)], 'red', seg=32); s.lathe([(.0048, .0154), (.0044, .0162), (0, .0163)], 'alloy', seg=20)
def tongue(s, p, H, d, w=.040): # the metal end of a belt, and the loop the webbing is sewn round
    t = H - p; t = unit(t - d * (t @ d)); F = np.stack([unit(np.cross(t, d)), t, d], 1); F = F if np.linalg.det(F) > 0 else F @ np.diag([-1, 1, 1]); L = float(np.linalg.norm(H - p)) - .018
    with s.at(p + d * .0002, F): pierced(s, [(-w / 2 - .004, -.010), (w / 2 + .004, -.010), (w / 2 + .004, .004), (.010, max(.012, L * .7)), (.010, L + .006), (-.010, L + .006), (-.010, max(.012, L * .7)), (-w / 2 - .004, .004)], [ring2(w - .002, .0055, .0015, 2) @ np.eye(2) + A([0, -.0035])], .0026, 'zinc', .0006)
# ---- doors
OUT = [(.556, .285), (.600, .33), (.620, .45), (.618, .60), (.598, .664), (.545, .738), (.30, .752), (-.10, .766), (-.50, .780), (-.546, .768), (-.553, .66), (-.532, .52), (-.502, .39), (-.468, .300), (-.420, .275), (.0, .270), (.50, .272)] # (z, y)
UPPER = ring([(.560, .640), (.535, .715), (.42, .7345), (.10, .7480), (-.30, .7600), (-.505, .7655), (-.527, .745), (-.524, .660), (-.505, .575), (-.470, .552), (-.30, .548), (.05, .556), (.35, .572), (.52, .592), (.560, .640)], 5); INSERT = ring([(.372, .645), (.345, .686), (.25, .6965), (.0, .705), (-.28, .7135), (-.430, .716), (-.463, .690), (-.455, .625), (-.420, .592), (-.25, .587), (.05, .594), (.30, .606)], 5)
GRIP = [(-.325, .622, .016), (-.300, .630, .042), (-.235, .640, .060), (-.14, .644, .063), (-.045, .640, .060), (.015, .630, .042), (.040, .622, .016)] # (z, y, out from the door)
def door(car, x, name):
    """x: 1 left, -1 right. The upper half is soft: a padded roll along the window, a panel in the seats' cloth, a grip to pull it shut by. Below it, behind the cage's bars, a sheet of carbon on quick-release studs; round the edge, the door's own painted steel."""
    s = Shop(car, name); at = lambda z, y, w: np.array([x * (.7620 - w), y, z]); R = np.array([[0, 0, -x], [0, 1, 0], [x, 0, 0]], float) # local: forwards (or back) along the door, up, into the cabin
    loc = lambda p: (p[..., 2], p[..., 1], .7620 - p[..., 0] * x); lo, hi = lambda *q: np.minimum(at(*q[:3]), at(*q[3:])), lambda *q: np.maximum(at(*q[:3]), at(*q[3:])); go = lambda f, st, n, m, a: s.soup(*(v.astype(float) for v in solid(f, lo(*a), hi(*a), st, n)), m)
    def skin(p): u, v, w = loc(p); return slab(poly(u, v, OUT) - .004, w + .0045 - .0035 * step(.012, -.004, np.abs(poly(u, v, OUT) + .028) - .010), .0020, .0010) # steel, with a pressed bead round its edge
    go(skin, .0034, 5200, 'cagep', (-.58, .25, -.012, .64, .80, .006))
    def soft_(p): # the padded half
        u, v, w = loc(p); d = poly(u, v, UPPER); b = slab(d, w - .008, .0100 + .0045 * step(0, -.05, d), .008); roll = join(slab(np.maximum(np.abs(v - .7655 + (u + .50) * .0325) - .0165, np.abs(u - .005) - .525), w - .013, .0160, .0150), b, .010); i = poly(u, v, INSERT); roll = less(roll, slab(i - .0005, w - .030, .0185, .002), .004)
        g = np.full(d.shape, 1e9, f4); near = (w > -.02) & (np.abs(v - .632) < .08); 
        if near.any(): q = np.stack([u, v, w], -1)[near]; g[near] = rope(q, GRIP, [.0165, .0150, .0142, .0142, .0142, .0150, .0165])[0]
        roll = less(roll, np.maximum(frame(u - .452, v - .652, .0535, .0255, .0225), .006 - w), .003)
        return join(roll, g, .014) + seam(v - .7655 + (u + .50) * .0325, (-.0215,), .0028, .0040)
    go(soft_, .0030, 13000, 'padded', (-.56, .53, -.012, .60, .80, .080))
    def cloth(p): u, v, w = loc(p); i = poly(u, v, INSERT); return slab(i + .0012, w - .008, .0062 + .0060 * step(0, -.045, i), .0055) + seam(u, (-.34, -.10, .14), .0036, .0050) * step(0, -.012, i)
    go(cloth, .0030, 6000, 'spacer', (-.49, .56, -.006, .40, .74, .030))
    def thread(Q, f, m='stitch'): P, O = zip(*[hit(f, at(z, y, .10), (x, 0, 0)) for z, y in Q]); stitches(s, P, O, m, .0050, .0036, .00055, .0001)
    for e in (-.0265, -.0165): thread([(z, .7655 - (z + .50) * .0325 + e) for z in np.linspace(-.49, .50, 60)], soft_)
    low = [(.548, .300), (.585, .340), (.602, .45), (.600, .575), (.545, .567), (.35, .547), (.05, .531), (-.30, .523), (-.470, .527), (-.508, .515), (-.482, .395), (-.450, .315), (-.412, .291), (.0, .286), (.50, .287)]
    def sheet(p): u, v, w = loc(p); d = poly(u, v, low); return slab(d, w - .0010 - .0016 * step(-.020, -.030, d), .0014, .0009)
    go(sheet, .0032, 4200, 'alu', (-.53, .27, -.006, .62, .60, .008))
    for z, y in ((.535, .322), (.578, .45), (.565, .545), (.25, .525), (-.02, .512), (-.28, .505), (-.475, .50), (-.44, .345), (-.20, .303), (.05, .299), (.30, .300)): # studs: a dished washer and a slotted head
        p = at(z, y, .0030); s.lathe([(.0125, -.002), (.0122, .0010), (.0098, .0014), (.0088, .0004), (.0084, .0004), (.0080, .0018), (.0058, .0026), (0, .0027)], 'alloy', p, (-x, 0, 0), 28); s.box((.0008, .0014, .0120), p + (-x * .0027, 0, 0), 'soot', turn('X', 25 + 40 * math.sin(z * 90)), .0002, 1)
    with s.at(at(.452, .652, .0228), R): # the latch: a dished cup in the soft panel with a lever hinged in it
        L = lambda w, h, r: ring2(w, h, r, 6); rings = [(L(.112, .056, .024), -.002), (L(.112, .056, .024), .0026), (L(.106, .050, .021), .0036), (L(.099, .043, .018), .0020), (L(.090, .036, .015), -.0085), (L(.060, .018, .008), -.0110)]; n = len(rings[0][0]); s.mesh([(a, b, z) for l, z in rings for a, b in l], [(j * n + a, j * n + (a + 1) % n, (j + 1) * n + (a + 1) % n, (j + 1) * n + a) for j in range(len(rings) - 1) for a in range(n)] + [tuple(range((len(rings) - 1) * n, len(rings) * n))], 'satinp')
        s.prism(L(.074, .024, .010), .0044, 'alloyb', (-.004 * x, .001, .0012), turn('Y', 7 * x), .0018); s.rod((.030 * x, -.0135, -.002), (.030 * x, .0155, -.002), .0030, 'zinc', 12); s.box((.010, .014, .0012), (-.030 * x, .001, .0042), 'red', turn('Y', 7 * x), .0005)
    for z, y, w in (): s.lathe([(.0078, -.004), (.0078, .0006), (.0066, .0018), (.0030, .0020), (.0028, .0008), (0, .0008)], 'satinp', at(z, y, w), (-x, 0, 0), 24)
    s.box((.0040, .024, .052), at(-.488, .625, .0205), 'red', bevel=.0015) ; s.box((.0052, .030, .058), at(-.488, .625, .0190), 'satinp', bevel=.002) # a red reflector for whoever comes from behind
# ---- ceiling
def ceiling(s, roof):
    """The roof from below, painted like the rest of the shell: two pressed bows glued across it, beads of sealer along them, a lamp and its cable. roof: triangles of the skin."""
    T = BVHTree.FromPolygons(roof.reshape(-1, 3).tolist(), np.arange(len(roof) * 3).reshape(-1, 3).tolist()); X, Zs = np.linspace(-.60, .60, 61), np.linspace(-.96, .24, 121); Yt = np.full((61, 121), np.nan)
    for i, x in enumerate(X):
        for j, z in enumerate(Zs): h = T.ray_cast(V((x, 1.02, z)), V((0, 1, 0)), .4); Yt[i, j] = h[0].y if h[0] is not None else np.nan
    XX, ZZ = np.meshgrid(X, Zs, indexing='ij'); ok = np.isfinite(Yt); bas = lambda x, z: np.stack([(x * 2) ** (2 * a) * ((z + .2) * 2) ** b for a in range(5) for b in range(7)], -1); k, *_ = np.linalg.lstsq(bas(XX[ok], ZZ[ok]), Yt[ok], rcond=None); off = np.abs(bas(XX[ok], ZZ[ok]) @ k - Yt[ok]); Yq = lambda x, z: float(bas(np.float64(x), np.float64(z)) @ k)
    ends = [(x, Zs[ok[i]].min(), Zs[ok[i]].max()) for i, x in enumerate(X) if abs(x) < .581 and ok[i].any()]; ex, e0, e1 = map(np.array, zip(*ends)); z0 = -.70; g0 = np.polyfit(ex ** 2, e0, 3); rear = lambda x: float(np.polyval(g0, x * x)) + .006; f1 = np.polyfit(ex ** 2, e1, 3); front = lambda x: float(np.polyval(f1, x * x)) - .006; bow = lambda z: sum(.0085 * step(.034, .022, abs(z - c)) for c in BOWS); rib = lambda z: sum(-.0045 * step(.0085, .004, abs(z - c)) for c in BOWS)
    y_ = lambda x, z: Yq(x, z) - .0040 - (float(bow(z)) + float(rib(z))) * float(step(.575, .50, abs(x))) - .008 * float(step(front(x) - .050, front(x) - .030, z)); print('ceiling fits to', off.max().round(4), off.mean().round(5), 'from', round(z0, 3), 'to', round(front(0), 3), 'at the sides', round(front(.575), 3), 'behind', round(rear(0), 3), round(rear(.575), 3))
    zs = np.unique(np.concatenate([np.linspace(z0, 0, 24), *(c + np.array([-.040, -.034, -.030, -.026, -.022, -.015, -.0085, -.006, -.004, 0, .004, .006, .0085, .015, .022, .026, .030, .034, .040]) for c in BOWS)])); xs = np.linspace(-.578, .578, 46); n = len(zs) + 24; P = []
    for x in xs: g = front(x); w = np.concatenate([np.linspace(rear(x), z0, 11)[:-1], zs, np.linspace(0, 1, 15)[1:] * g if g > .02 else np.linspace(0, .02, 15)[1:]]); P += [(x, y_(x, z), z) for z in w]
    s.mesh(P, [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(xs) - 1) for j in range(n - 1)], 'cagep', 50.)
    for c in BOWS:
        for e in (-.0385, .0385): s.tube([(x, y_(x, c + e) - .0002, c + e + .0008 * math.sin(x * 47 + c * 9)) for x in np.linspace(-.47, .47, 24)], [.0042 + .0010 * math.sin(i * 2.1 + e * 90) for i in range(24)], 'sealer', 6, 2, flat=.55) # beads of sealer, laid by hand
        for x in np.linspace(-.44, .44, 12): s.lathe([(.0046, 0), (.0044, .0004), (.0030, -.0003), (0, -.0004)], 'cagep', (x, y_(x, c + .0145) - .0002, c + .0145), (0, -1, 0), 10) # spot welds
    z = (BOWS[0] + BOWS[1]) / 2; y = y_(0, z); s.box((.108, .013, .056), (0, y - .0065, z), 'satinp', bevel=.0045, seg=3); s.box((.074, .004, .038), (-.012, y - .0138, z), 'lampwhite', bevel=.0016); s.box((.012, .005, .018), (.042, y - .0142, z), 'black', turn('Z', 9), .0014) # the lamp and its switch
    s.tube([(.050, y - .005, z + .012), (.09, y_(.09, z + .03) - .003, z + .03), (.20, y_(.20, z + .035) - .003, z + .035), (.33, y_(.33, z + .02) - .003, z + .02), (.44, y_(.44, z + .02) - .003, z + .02)], .0026, 'black', 8, 6); [s.box((.012, .0045, .009), (x, y_(x, z + .033) - .003, z + .033), 'black', bevel=.0012) for x in (.13, .26)]
BOWS = (-.10, -.42)

# ---- the wheel
def wheel(s, at, axis):
    """350 mm, dished 52: a suede rim with a stripe that says where straight ahead is, three arms cut from one plate, six bolts, the horn. at: the middle of the rim; axis: towards the driver."""
    a = unit(axis); up = unit(np.array([0, 1., 0]) - a * a[1]); R = np.stack([np.cross(up, a), up, a], 1); RAD = .1585; ARMS = (0., PI, -PI / 2); hub = -.052
    def plan(p): return np.sqrt(p[..., 0] ** 2 + p[..., 1] ** 2)
    def dish(r): return hub * step(.148, .046, r)
    def outline(p, holes=True):
        r = plan(p); d = r - .0445
        for t in ARMS:
            c, e = math.cos(t), math.sin(t); u, v = p[..., 0] * c + p[..., 1] * e, np.abs(-p[..., 0] * e + p[..., 1] * c); w = .0215 - .0065 * step(.045, .105, u) + .0050 * step(.118, .150, u); d = join(d, np.maximum(np.maximum(v - w, -u), u - .1555), .022)
        if holes:
            for t in ARMS:
                c, e = math.cos(t), math.sin(t); u, v = p[..., 0] * c + p[..., 1] * e, -p[..., 0] * e + p[..., 1] * c
                for at_, q in ((.0670, .0098), (.0905, .0082), (.1110, .0067)): d = np.maximum(d, q - np.sqrt((u - at_) ** 2 + v ** 2))
            d = np.maximum(d, .0215 - r)
        return d
    def arms(p): r = plan(p); return slab(outline(p), (p[..., 2] - dish(r)) * .90, .0024, .0009)
    def ang(p): return np.arctan2(p[..., 1], p[..., 0])
    def rim(p, grow=0.):
        r = plan(p); t = ang(p); thumb = sum(.0022 * np.exp(-((t - c) / .17) ** 2) for c in (.36, PI - .36)); u, v = r - RAD, p[..., 2]; k = np.arctan2(v, u); ridge = .0011 * np.cos(3 * k - .5) - .0006 * np.exp(-((np.abs(k) - 2.72) / .10) ** 2); return (np.sqrt((u / .97) ** 2 + (v / 1.10) ** 2) - (.0148 + thumb + ridge + grow)) * .95
    def boot(p): # where the cover is drawn over the end of each arm
        return np.maximum(outline(p, False) - .0010, np.maximum(np.abs(p[..., 2] - dish(plan(p))) - .0048, np.maximum(.1335 + .003 * np.cos(ang(p) * 60) * 0 - plan(p), plan(p) - .152)))
    def cover(p): return join(rim(p), boot(p) , .010)
    mark = lambda p: both(rim(p, .0006), (np.abs(ang(p) - PI / 2) - .062) * RAD, .0008)
    with s.at(at, R):
        out = lambda f, lo, hi, st, n, m: s.soup(*(v.astype(float) for v in solid(f, lo, hi, st, n)), m); B = .178
        out(arms, (-.160, -.160, -.060), (.160, .056, .008), .0013, 11000, 'alloyb'); out(cover, (-B, -B, -.024), (B, B, .026), .0021, 15000, 'suede'); out(mark, (-.018, .135, -.024), (.018, .180, .026), .0014, 1000, 'accent')
        for t in ARMS: # the holes' edges, turned bright
            for at_, q in ((.0670, .0098), (.0905, .0082), (.1110, .0067)):
                k = (float(dish(np.float64(at_ + .001))) - float(dish(np.float64(at_ - .001)))) / .002; nn = unit(np.array([-k * math.cos(t), -k * math.sin(t), 1.])); c = np.array([math.cos(t) * at_, math.sin(t) * at_, float(dish(np.float64(at_)))]); [s.lathe([(q - .0007, .0010), (q - .0007, .0021), (q + .0001, .0029), (q + .0012, .0029), (q + .0014, .0022)], 'alloy', c, nn * e, 30) for e in (1,)]
        def on(t, k): # a place on the rim: t round the wheel, k round the tube, and the way it faces
            d = np.array([math.cos(t), math.sin(t), 0]); o = d * math.cos(k) + np.array([0, 0, 1.]) * math.sin(k); q, n = hit(rim, d * RAD + o * .035, -o); return q, n
        n = 210; P, N = [], [] # the seam round the inside, laced from side to side
        for i in range(n):
            t = i / n * 2 * PI + .01
            if min(abs((t - x + PI) % (2 * PI) - PI) for x in ARMS) < .115 or abs(t - PI / 2) < .07: continue
            (A_, na), (B_, nb) = on(t, 2.55), on(t + .017, 2.85); stitches(s, [A_, B_], [na, nb], 'stitch', float(np.linalg.norm(B_ - A_)) * .999, float(np.linalg.norm(B_ - A_)) * .96, .00052, .0002)
        z = hub; s.lathe([(.0300, -.034), (.0330, -.031), (.0360, -.012), (.0445, -.0045), (.0445, -.0024)], 'alloyb', (0, 0, z), (0, 0, 1), 60); s.lathe([(.0445, .0024), (.0445, .0044), (.0432, .0054), (.0275, .0054), (.0262, .0064), (.0262, .0090)], 'alloyb', (0, 0, z), (0, 0, 1), 64)
        for i in range(6): # cap screws, sunk into the ring
            t = i * PI / 3 + PI / 6; q = (math.cos(t) * .0352, math.sin(t) * .0352, z + .0052); s.lathe([(.0043, 0), (.0043, .0030), (.0038, .0036), (.0023, .0036), (.0023, .0012), (0, .0012)], 'zinc', q, (0, 0, 1), 20)
        s.lathe([(.0258, .0040), (.0258, .0118), (.0246, .0134), (.0232, .0134), (.0226, .0122)], 'alloy', (0, 0, z), (0, 0, 1), 56); s.lathe([(.0226, .0100), (.0226, .0130), (.0205, .0150), (.0120, .0166), (0, .0171)], 'satinp', (0, 0, z), (0, 0, 1), 48) # the horn, with the wind's own sign on it
        for k in range(8):
            t = k * PI / 4 + PI / 2; l, b = (.0150, .0024) if k % 2 == 0 else (.0085, .0019); d = np.array([math.cos(t), math.sin(t)]); e = np.array([-d[1], d[0]]); f = lambda q: (q[0], q[1], z + .0172 - 1.9 * float(q @ q) + .0004); o = np.zeros(2); tip, l_, r_ = d * l, d * b * 1.2 + e * b, d * b * 1.2 - e * b
            for w, m in ((l_, 'alloy'), (r_, 'zinc')): q = [f(o), f(w), f(tip)]; nn = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])); q = q if nn[2] > 0 else [q[0], q[2], q[1]]; s.soup(np.array(q), np.tile([0, 0, 1.], (3, 1)), m)
        for x, m in ((1, 'red'), (-1, 'accent')): # two buttons under the thumbs: the radio, and water for the tyres
            q = (x * .0500, .0205, z + .0040); s.lathe([(.0098, -.0040), (.0098, .0030), (.0088, .0042), (.0070, .0042), (.0067, .0030)], 'alloyb', q, (0, 0, 1), 32); s.lathe([(.0066, .0020), (.0064, .0056), (.0052, .0066), (0, .0068)], m, q, (0, 0, 1), 28); s.box((.022, .013, .0036), (x * .0455, .0165, z - .0002), 'alloyb', turn('Z', x * 24), .001)
# ---- the floor
def floorwork(s):
    """What makes a stripped shell look like one: sealer along every joint, plugs in the drain holes, and the pipes and wires that run through it, each in its clips."""
    tun = lambda z: .388 - .030 * step(.30, -.70, z) + .02 * step(.5, .7, z); w = lambda z, k: .0013 * math.sin(z * 23 + k) + .0009 * math.sin(z * 61 + k * 3); low = .2135
    bead = lambda C, r=.0050: s.tube(C, [r * (1 + .16 * math.sin(i * 1.7 + C[0][0] * 50)) for i in range(len(C))], 'sealer', 7, 2, flat=.5)
    for x in (1, -1):
        bead([(x * (.1865 + w(z, 1)), low + .0012, z) for z in np.linspace(-.74, .44, 40)]); bead([(x * (.6995 + w(z, 5)), low + .001, z) for z in np.linspace(-.74, .44, 40)]); bead([(x * (.205 + i * .0205), low + .001 + .054 * math.exp(-((.452 + .52) / .022) ** 2), .452 + w(i * .02, 2)) for i in range(24)])
        for z, y in ((-.05, low), (.16, low)):
            s.lathe([(.0205, .0002), (.0200, .0022), (.0165, .0030), (.0150, .0014), (.0100, .0012), (0, .0016)], 'rubberp', (x * .628, y - .001, z), (0, 1, 0), 30)
    for i, (r, m) in enumerate(((.0040, 'zinc'), (.0040, 'zinc'), (.0062, 'mesh'))): # brake pipe, fuel pipe, the braided line of the clutch, along the passenger's side of the tunnel
        C = [(.172 + .0035 * step(.24, .40, .24 + i * .02) , .252 + i * .0165, z) for z in np.linspace(-.74, .40, 12)]; s.tube([(.1765 - i * .0036 + .0004 * math.sin(z * 9 + i), .250 + i * .0165, z) for _, _, z in C] + [(.150 - i * .003, .30 + i * .015, .50), (.120, .345 + i * .012, .58)], r, m, 10, 3)
    for z in (-.62, -.36, -.10, .16, .36): s.box((.0050, .052, .012), (.1810, .267, z), 'rubberp', turn('Z', 12), .0018); s.lathe([(.0045, 0), (.0043, .0026), (.0020, .0030), (0, .0026)], 'zinc', (.1800, .298, z), (1, .25, 0), 14)
    C = [(-.1845, .268 + .004 * math.sin(z * 7), z) for z in np.linspace(-.70, .38, 14)] + [(-.170, .33, .47), (-.13, .42, .52)]; s.tube(C, .0085, 'hose', 12, 3) # the wiring, in its sleeve, down the driver's side
    for z in np.linspace(-.62, .34, 9): s.lathe([(.0088, -.0016), (.0096, -.0012), (.0096, .0012), (.0088, .0016)], 'black', (-.1845, .268 + .004 * math.sin(z * 7), z), (0, 0, 1), 14)
