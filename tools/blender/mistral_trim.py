"""What turns the Mistral's bare black cabin into a road car of its time: a sewn roof lining on its bows, carpet up the bulkhead, pedals, what hangs under a dashboard, a leather wheel with slotted arms, a gaiter, speakers, winders and bright strips on the doors, padding beside the back seat.
Metres, game axes: x to the car's left, y up, z forwards."""
import bpy, math
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from kit import spline; from shop import Shop, turn, orient, unit; from sculpt import *
from z_cab import ring2, screw; from s15_trim import stitches, smooth; PI = math.pi
def put(s, f, lo, hi, m, step_, n, keep=None): s.soup(*(v.astype(float) for v in solid(f, lo, hi, step_, n, keep=keep)), m)
def web(t): return BVHTree.FromPolygons(t.reshape(-1, 3).tolist(), np.arange(len(t) * 3).reshape(-1, 3).tolist())
# ---- the roof lining
BOWS = (-.100, -.345, -.590, -.815)
def lining(s, sheet):
    """Pricked vinyl hung from steel bows: sewn to each, it sags a little between them. sheet: triangles of the old one, which gives the shape of the roof."""
    T = web(sheet); X, Zs = np.linspace(-.60, .60, 61), np.linspace(-1.10, .20, 131); Yt = np.full((61, 131), np.nan)
    for i, x in enumerate(X):
        for j, z in enumerate(Zs):
            h = T.ray_cast(V((x, .95, z)), V((0, 1, 0)), .4)
            if h[0] is not None and abs(h[1].y) > .90 and h[0].y > 1.09: Yt[i, j] = h[0].y
    XX, ZZ = np.meshgrid(X, Zs, indexing='ij'); ok = np.isfinite(Yt); bas = lambda x, z: np.stack([(x * 1.8) ** (2 * a) * ((z + .45) * 1.6) ** b for a in range(4) for b in range(7)], -1); k, *_ = np.linalg.lstsq(bas(XX[ok], ZZ[ok]), Yt[ok], rcond=None); off = np.abs(bas(XX[ok], ZZ[ok]) @ k - Yt[ok]); Yq = lambda x, z: float(bas(np.float64(x), np.float64(z)) @ k); W = .533
    ends = [(x, Zs[ok[i]].min(), Zs[ok[i]].max()) for i, x in enumerate(X) if abs(x) < W + .01 and ok[i].any()]; ex, e0, e1 = map(np.array, zip(*ends)); g0, g1 = np.polyfit(ex ** 2, e0, 3), np.polyfit(ex ** 2, np.minimum(e1, .10), 3); rear = lambda x: float(np.polyval(g0, x * x)) + .010; front = lambda x: float(np.polyval(g1, x * x)) - .010; print('lining fits to', off.max().round(4), off.mean().round(5), 'middle', round(rear(0), 3), round(front(0), 3), 'sides', round(rear(W), 3), round(front(W), 3))
    def y_(x, z):
        K = [rear(x), *BOWS[::-1], front(x)]; i = min(max(int(np.searchsorted(K, z)) - 1, 0), len(K) - 2); t = min(max((z - K[i]) / (K[i + 1] - K[i]), 0.), 1.); hang = (4 * t * (1 - t)) ** .62 * (.0105 if 0 < i < len(K) - 2 else .0060); pull = .0011 * math.sin(x * 210 + 5 * math.sin(x * 31 + i)) * math.exp(-min(t, 1 - t) * (K[i + 1] - K[i]) / .022) * (1 - math.exp(-min(t, 1 - t) * (K[i + 1] - K[i]) / .006)) # small gathers where the thread draws it in
        return Yq(x, z) - .0035 - (hang + pull) * float(step(W, W - .10, abs(x)))
    xs = np.linspace(-W, W, 86); rows = []
    for x in xs:
        K = [rear(x), *BOWS[::-1], front(x)]; w = [K[0]]
        for a, b in zip(K[:-1], K[1:]): w += [a + (b - a) * t for t in (.012, .035, .08, .16, .28, .42, .58, .72, .84, .92, .965, .988, 1.)]
        rows.append([(x, y_(x, z), z) for z in w])
    n = len(rows[0]); P = [p for r in rows for p in r]; s.mesh(P, [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(xs) - 1) for j in range(n - 1)], 'roofcloth', 60.)
    edge = lambda C: s.tube(C, .0046, 'trimpad', 8, 2, False); edge([(x, y_(x, rear(x)) - .0006, rear(x)) for x in np.linspace(-W, W, 30)]); edge([(x, y_(x, front(x)) - .0006, front(x)) for x in np.linspace(-W, W, 30)])
    for q in (1, -1): edge([(q * W, Yq(W, z) - .0042, z) for z in np.linspace(rear(W), front(W), 34)])
    for c in BOWS: C = [(x, min(y_(x + d, c + e) for d in (-.012, 0, .012) for e in (0, .004)) - .0002, c + .0030) for x in np.linspace(-W + .02, W - .02, 90)]; stitches(s, C, [(0, -1, 0)] * 90, 'trimpad', .0062, .0044, .00060)
    z = (BOWS[0] + BOWS[1]) / 2; y = y_(0, z); s.box((.128, .013, .070), (0, y - .0050, z), 'lampwhite', bevel=.0050, seg=3); s.box((.086, .006, .050), (-.012, y - .0125, z), 'paper', bevel=.0026, seg=2); [s.box((.0012, .0016, .044), (-.052 + i * .0082, y - .0158, z), 'lampwhite', bevel=0) for i in range(10)]; s.box((.013, .006, .022), (.049, y - .0128, z), 'satinp', turn('Z', 8), .0016)
    for q in (1, -1): # handles to hold on by, folded against the roof
        a, b = (-.440, -.255); x = q * .505; g = [(x, y_(x, a) - .006, a), (x - q * .004, y_(x, a) - .024, a + .016), (x - q * .006, y_(x, (a + b) / 2) - .030, (a + b) / 2), (x - q * .004, y_(x, b) - .024, b - .016), (x, y_(x, b) - .006, b)]
        f = lambda p: rope(p, spline(np.array(g), 8), .0082)[0]; put(s, f, (min(x - .03, x + .03), 1.10, a - .02), (max(x - .03, x + .03), 1.19, b + .02), 'trimpad', .0026, 1100)
        for z in (a, b): s.box((.028, .012, .034), (x, y_(x, z) - .004, z), 'trimpad', bevel=.0045, seg=3); s.lathe([(.0052, 0), (.0046, .0016), (0, .0018)], 'trimpad', (x, y_(x, z) - .0098, z), (0, -1, 0), 16)
# ---- the footwells
SLOPE = [(.640, .140), (.660, .1600), (.690, .1760), (.712, .2020), (.736, .2700), (.757, .3700), (.765, .4600), (.767, .6200), (.800, .6200), (.800, .1500)]
def bulkhead(s):
    """Carpet, up over the toe board and out of sight behind the dashboard."""
    for q in (1, -1):
        f = lambda p: slab(poly(p[..., 2], p[..., 1], SLOPE), p[..., 0] - q * .381, .275, .008) - .0016 * step(.205, .250, p[..., 1]) * np.sin(p[..., 0] * 61 + 3 * np.sin(p[..., 1] * 13)) * np.sin(p[..., 1] * 52 + p[..., 0] * 17); put(s, f, (min(q * .100, q * .660), .165, .640), (max(q * .100, q * .660), .600, .775), 'pile', .0048, 3400, keep=lambda c: (c[:, 2] < .7705) & (c[:, 1] > .168))
def pedals(s):
    for x, w, h, y, z in ((-.283, .060, .050, .300, .650), (-.378, .064, .050, .300, .650)): # clutch and brake hang from above
        R = turn('X', -20); s.box((w, h, .007), (x, y, z), 'satinp', R, .002)
        with s.at((x, y, z), R): s.box((w + .006, h + .006, .008), (0, 0, -.006), 'rubberp', bevel=.0030); [s.box((w - .010, .0034, .0040), (0, v, -.0110), 'rubberp', bevel=.0012, seg=1) for v in np.linspace(-h / 2 + .006, h / 2 - .006, 6)]; s.tube([(a * (w / 2 + .0020), b * (h / 2 + .0020), -.0085) for a, b in ((-1, -.8), (-1, .8), (-.85, 1), (.85, 1), (1, .8), (1, -.8), (.85, -1), (-.85, -1), (-1, -.8))], .0011, 'chrome', 6, 2, False)
        s.tube([(x, y + .010, z + .005), (x + .003, y + .080, z + .036), (x + .005, y + .165, z + .062), (x + .005, y + .270, z + .070)], .0066, 'enamel', 10, 5); s.spring((x + .013, y + .175, z + .066), (x + .013, y + .262, z + .078), .0062, .0011, 9, 'zinc', 6)
    with s.at((-.482, .262, .668), turn('X', -34)): s.box((.052, .150, .008), (0, 0, 0), 'satinp', bevel=.002); s.box((.050, .146, .008), (0, 0, -.0055), 'rubberp', bevel=.0030); [s.box((.042, .0032, .0040), (0, v, -.0105), 'rubberp', bevel=.0012, seg=1) for v in np.linspace(-.064, .064, 13)]; s.rod((-.030, -.076, .004), (.030, -.076, .004), .0045, 'zinc', 12)
    s.tube([(-.482, .335, .712), (-.486, .40, .735), (-.487, .56, .745)], .0052, 'enamel', 9, 5)
    with s.at((-.188, .262, .690), turn('X', -30)): s.box((.060, .140, .010), (0, 0, 0), 'rubberp', bevel=.0040, seg=3); [s.box((.050, .0032, .0040), (0, v, -.0060), 'rubberp', bevel=.0012, seg=1) for v in np.linspace(-.058, .058, 11)] # where the left foot rests
def under(s):
    """What anyone sees who looks for a dropped coin: the shaft of the steering with its joint, the loom, fuses, the cable of the bonnet, the heater's fan."""
    a, b = np.array([-.3660, .660, .405]), np.array([-.3270, .372, .762]); at = lambda t: tuple(a + (b - a) * t); d = b - a; s.rod(at(0), at(.40), .0105, 'zinc', 16); s.rod(at(.47), at(1), .0095, 'zinc', 16)
    with s.at(at(.435), orient(d, .3)): s.lathe([(.0150, -.026), (.0165, -.024), (.0165, -.012), (.0120, -.010)], 'cast', (0, 0, 0), (0, 0, 1), 20); s.lathe([(.0120, .010), (.0165, .012), (.0165, .024), (.0150, .026)], 'cast', (0, 0, 0), (0, 0, 1), 20); [s.box((.0060, .013, .030), (x, 0, -.004), 'cast', bevel=.0015) for x in (-.0125, .0125)]; [s.box((.013, .0060, .030), (0, y, .004), 'cast', bevel=.0015) for y in (-.0125, .0125)]; s.rod((-.017, 0, 0), (.017, 0, 0), .0045, 'alloy', 12); s.rod((0, -.017, 0), (0, .017, 0), .0045, 'alloy', 12)
    s.lathe([(.034, 0), (.034, .006), (.026, .012), (.027, .017), (.020, .022), (.021, .027), (.0105, .034)], 'rubberp', at(.985), tuple(-d / np.linalg.norm(d)), 28)
    y0 = .505 # fuses, on the side by the driver's right knee
    s.box((.016, .066, .104), (-.6440, y0 - .055, .625), 'satinp', bevel=.0035, seg=2)
    for r in range(2):
        for i in range(6): s.box((.0085, .0120, .0072), (-.6345, y0 - .040 - r * .028, .586 + i * .0156), ('red', 'yellow', 'anod', 'yellow', 'accent', 'red', 'anod', 'accent', 'yellow', 'red', 'yellow', 'anod')[r * 6 + i], bevel=.0010, seg=1)
    s.box((.0040, .010, .080), (-.6352, y0 - .0545, .625), 'paper', bevel=.0005, seg=1)
    w = lambda z, k: .003 * math.sin(z * 31 + k); s.tube([(-.640, y0 - .020, .640), (-.628, .520, .652), (-.56, .532, .650), (-.46, .522 + w(.46, 1), .642), (-.375, .530, .655), (-.25, .524, .660), (-.165, .535, .655)], .0080, 'hose', 10, 5, wave=.05, pitch=.011); s.tube([(-.640, y0 - .024, .600), (-.622, .512, .600), (-.53, .528, .610), (-.43, .538, .590)], .0046, 'black', 8, 5); s.tube([(-.640, y0 - .024, .612), (-.60, .500, .626), (-.50, .536, .630)], .0028, 'red', 7, 5); s.tube([(-.640, y0 - .024, .620), (-.61, .498, .640), (-.52, .534, .646)], .0028, 'yellow', 7, 5)
    for x, z in ((-.56, .650), (-.375, .655), (-.25, .660)): s.box((.012, .022, .020), (x, .532, z), 'black', bevel=.0030)
    s.box((.030, .020, .012), (-.592, .531, .498), 'satinp', bevel=.0035); s.box((.052, .011, .010), (-.592, .520, .486), 'red', bevel=.0035, seg=3); s.tube([(-.592, .531, .505), (-.594, .545, .56), (-.600, .55, .70)], .0032, 'rubberp', 8, 4) # opens the bonnet
    fan = lambda p: join(cone(p, (.500, .418, .655), (.500, .545, .655), .070, .074, .010), box(p, (.350, .505, .665), (.165, .042, .055), .014), .022); put(s, lambda p: np.minimum(fan(p), cone(p, (.500, .404, .655), (.500, .420, .655), .044, .046, .005)), (.170, .390, .570), (.590, .560, .745), 'moulded', .0040, 3600)
    s.box((.022, .016, .030), (.440, .440, .610), 'satinp', turn('Y', 30), .003); s.tube([(.436, .446, .604), (.40, .47, .590), (.31, .515, .598), (.20, .53, .640)], .0040, 'hose', 8, 5); [s.lathe([(.0052, 0), (.0050, .0028), (0, .0032)], 'zinc', (.500 + math.cos(t) * .058, .4175, .655 + math.sin(t) * .058), (0, -1, 0), 6) for t in (.6, 2.7, 4.8)]
# ---- the wheel
def wheel(s, at, axis):
    """350 mm: leather, sewn inside, over three flat arms of brushed alloy with a long slot in each; six bolts, the horn. at: the middle of the rim; axis: towards the driver."""
    a = unit(axis); up = unit(np.array([0, 1., 0]) - a * a[1]); R = np.stack([np.cross(up, a), up, a], 1); RAD = .1600; ARMS = (.10, PI - .10, -PI / 2); hub = -.046; plan = lambda p: np.sqrt(p[..., 0] ** 2 + p[..., 1] ** 2); dish = lambda r: hub * step(.150, .050, r); ang = lambda p: np.arctan2(p[..., 1], p[..., 0])
    def outline(p, holes=True):
        r = plan(p); d = r - .0440
        for t in ARMS:
            c, e = math.cos(t), math.sin(t); u, v = p[..., 0] * c + p[..., 1] * e, np.abs(-p[..., 0] * e + p[..., 1] * c); w = .0200 - .0040 * step(.045, .100, u) + .0060 * step(.115, .150, u); d = join(d, np.maximum(np.maximum(v - w, -u), u - .1570), .026)
        if holes:
            for t in ARMS: c, e = math.cos(t), math.sin(t); u, v = p[..., 0] * c + p[..., 1] * e, -p[..., 0] * e + p[..., 1] * c; w = .0062 + .0018 * step(.070, .118, u); d = np.maximum(d, w - np.sqrt((u - cl(u, .0660, .1180)) ** 2 + v ** 2))
            d = np.maximum(d, .0215 - r)
        return d
    arms = lambda p: slab(outline(p), (p[..., 2] - dish(plan(p))) * .90, .0023, .0008)
    def rim(p, grow=0.): t = ang(p); thumb = sum(.0020 * np.exp(-((t - c) / .15) ** 2) for c in (.44, PI - .44)); u, v = plan(p) - RAD, p[..., 2]; k = np.arctan2(v, u); lump = .0009 * np.cos(4 * k + .4); return (np.sqrt((u / .98) ** 2 + (v / 1.06) ** 2) - (.0142 + thumb + lump + grow)) * .95
    boot = lambda p: np.maximum(outline(p, False) - .0012, np.maximum(np.abs(p[..., 2] - dish(plan(p))) - .0046, np.maximum(.1330 - plan(p), plan(p) - .152))); cover = lambda p: join(rim(p), boot(p), .010)
    with s.at(at, R):
        B = .180; put(s, arms, (-.162, -.162, -.056), (.162, .062, .008), 'alu', .0013, 10500); put(s, cover, (-B, -B, -.024), (B, B, .026), 'vinyl', .0021, 15000)
        for t in ARMS: # the slots' edges, broken and polished
            C = [(.0660 + math.cos(g) * -.0064, math.sin(g) * .0064) for g in np.linspace(-PI / 2, PI / 2, 9)] + [(.1180 + math.cos(g) * .0082, -math.sin(g) * -.0082) for g in np.linspace(PI / 2, -PI / 2, 9)]; C += C[:1]; c, e = math.cos(t), math.sin(t); s.tube([(u * c - v * e, u * e + v * c, float(dish(np.float64(math.hypot(u, v)))) + .0022) for u, v in C], .00075, 'chrome', 6, 2, False)
        def on(t, k): d = np.array([math.cos(t), math.sin(t), 0]); o = d * math.cos(k) + np.array([0, 0, 1.]) * math.sin(k); return hit(rim, d * RAD + o * .035, -o)
        for i in range(210): # the seam round the inside, laced from side to side
            t = i / 210 * 2 * PI + .01
            if min(abs((t - x + PI) % (2 * PI) - PI) for x in ARMS) < .120: continue
            (A_, na), (B_, nb) = on(t, 2.55), on(t + .017, 2.85); L = float(np.linalg.norm(B_ - A_)); stitches(s, [A_, B_], [na, nb], 'stitch', L * .999, L * .96, .00050, .0002)
        z = hub; s.lathe([(.0300, -.052), (.0360, -.050), (.0400, -.016), (.0440, -.0045), (.0440, -.0022)], 'satinp', (0, 0, z), (0, 0, 1), 60); s.lathe([(.0440, .0022), (.0440, .0042), (.0430, .0052), (.0275, .0052), (.0262, .0062), (.0262, .0090)], 'alloyb', (0, 0, z), (0, 0, 1), 64)
        for i in range(6): t = i * PI / 3 + PI / 6; s.lathe([(.0043, 0), (.0043, .0030), (.0038, .0036), (.0023, .0036), (.0023, .0012), (0, .0012)], 'zinc', (math.cos(t) * .0352, math.sin(t) * .0352, z + .0050), (0, 0, 1), 20)
        s.lathe([(.0258, .0040), (.0258, .0112), (.0244, .0128), (.0232, .0128), (.0226, .0116)], 'chrome', (0, 0, z), (0, 0, 1), 56); s.lathe([(.0226, .0100), (.0226, .0124), (.0205, .0144), (.0120, .0160), (0, .0165)], 'enamel', (0, 0, z), (0, 0, 1), 48)
        for k in range(8): # the wind's own sign
            t = k * PI / 4 + PI / 2; l, b = (.0150, .0024) if k % 2 == 0 else (.0085, .0019); d = np.array([math.cos(t), math.sin(t)]); e = np.array([-d[1], d[0]]); f = lambda q: (q[0], q[1], z + .0166 - 1.9 * float(q @ q) + .0004); o = np.zeros(2); tip, l_, r_ = d * l, d * b * 1.2 + e * b, d * b * 1.2 - e * b
            for w, m in ((l_, 'alloy'), (r_, 'zinc')): q = [f(o), f(w), f(tip)]; nn = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])); q = q if nn[2] > 0 else [q[0], q[2], q[1]]; s.soup(np.array(q), np.tile([0, 0, 1.], (3, 1)), m)
# ---- the lever
def lever(s):
    """A gaiter of soft leather that hangs in folds, gathered under a collar; a black ball with the gears cut into it."""
    y0, y1 = .352, .452; cz = lambda t: .338 - .040 * t
    def f(p):
        t = cl((p[..., 1] - y0) / (y1 - y0), 0, 1); x, z = p[..., 0], p[..., 2] - cz(t); k = (1 - t) ** 1.25; a = np.arctan2(z, x); fold = (.0046 * np.sin(t * 15.5 + .9 * np.sin(2 * a + .6) + .5 * np.sin(5 * a)) + .0016 * np.sin(9 * a + t * 7)) * np.sin(PI * cl(t * .94 + .05, 0, 1)) ** .7; return np.maximum(frame(x, z, .0125 + .0375 * k, .0125 + .0475 * k, .012 + .012 * k) - fold, np.abs(p[..., 1] - (y0 + y1) / 2) - (y1 - y0) / 2) * .62
    put(s, f, (-.062, .345, .268), (.062, .458, .402), 'vinyl', .0022, 5200); g = lambda p: np.maximum(np.abs(frame(p[..., 0], p[..., 2] - .338, .0575, .0675, .022)) - .0075, np.abs(p[..., 1] - .3535) - .0062) - .0015; put(s, g, (-.072, .342, .260), (.072, .366, .416), 'satinp', .0024, 1500)
    s.tube([(.0125 * math.cos(t), .4515, .298 + .0125 * math.sin(t)) for t in np.linspace(0, 2 * PI, 20)], .0022, 'vinyl', 7, 1, False); s.rod((0, .445, .300), (0, .492, .292), .0055, 'chrome', 16); s.lathe([(.0095, 0), (.0100, .002), (.0100, .009), (.0085, .011)], 'alu', (0, .481, .2938), (0, .985, -.17), 26)
    c = np.array([0, .5085, .2890]); d = unit(np.array([0, .97, -.24])); f = lambda p: np.sqrt(((p - A(c)) ** 2).sum(-1)) - .0225 + .0045 * step(.010, .024, (p - A(c)) @ A(d)) * 0; s.lathe([(.0085, -.0208)] + [(.0225 * math.sin(t), -.0225 * math.cos(t)) for t in np.linspace(.42, 2.42, 16)] + [(.0140, .0172), (.0132, .0166), (0, .0166)], 'enamel', tuple(c), tuple(d), 36)
    with s.at(tuple(c + d * .0168), orient(d)): # five gears and back
        for i, x in enumerate((-.0066, 0, .0066)): s.box((.0011, .0128 if i < 2 else .0064, .0004), (x, 0 if i < 2 else .0032, 0), 'lampwhite', bevel=0)
        s.box((.0143, .0011, .0004), (0, 0, 0), 'lampwhite', bevel=0)
# ---- the doors
def door(car, x, name, skin):
    """Laid on what is there: skin holds the door's own triangles."""
    T = web(skin); s = Shop(car, name)
    def on(z, y, out=0.): h = T.ray_cast(V((x * .50, y, z)), V((x, 0, 0)), .4); p = h[0] if h[0] is not None else V((x * .65, y, z)); return np.array([p.x - x * out, y, z])
    I = np.array([-x, 0, 0.])
    C = [on(z, .7745, .0012) for z in np.linspace(-.520, .300, 40)]; s.tube([tuple(p) for p in C], .0026, 'chrome', 8, 1, flat=1.); C = [on(z, .7990, .0002) for z in np.linspace(-.530, .330, 60)]; stitches(s, C, [I] * 60, 'stitch', .0060, .0043, .00055)
    c = on(.392, .468) # a speaker: a cone behind rings
    s.lathe([(.0660, -.0030), (.0660, .0045), (.0630, .0072), (.0575, .0072), (.0560, .0050)], 'satinp', tuple(c), tuple(I), 48); s.lathe([(.0560, .0010), (.0400, -.0008), (.0200, .0002), (.0120, .0026), (0, .0034)], 'soot', tuple(c), tuple(I), 40)
    for r in np.linspace(.0085, .0520, 9): s.lathe([(r - .0011, .0044), (r - .0008, .0058), (r + .0008, .0058), (r + .0011, .0044)], 'satinp', tuple(c), tuple(I), 40)
    for t in np.linspace(0, PI, 5)[:-1]: d = np.array([0, math.sin(t + .3), math.cos(t + .3)]) * .0560; s.rod(tuple(c + d + I * .0046), tuple(c - d + I * .0046), .0011, 'satinp', 6)
    for t in (.8, .8 + PI / 2, .8 + PI, .8 + PI * 1.5): s.lathe([(.0030, 0), (.0026, .0014), (0, .0016)], 'zinc', tuple(c + np.array([0, math.sin(t), math.cos(t)]) * .0603 + I * .0070), tuple(I), 12)
    c = on(.240, .6700); d = unit(np.array([-x * .22, -.93, .30])); e = c + d * .088 + I * .018 # the winder
    s.lathe([(.0230, -.002), (.0230, .0030), (.0205, .0060), (.0120, .0075)], 'satinp', tuple(c), tuple(I), 36); s.lathe([(.0120, .0060), (.0120, .0190), (.0100, .0215), (0, .0220)], 'chrome', tuple(c), tuple(I), 28); s.tube([tuple(c + I * .0165), tuple(c + d * .030 + I * .0195), tuple(c + d * .070 + I * .0225), tuple(e + I * .0060)], [.0066, .0056, .0052, .0056], 'chrome', 12, 6, flat=.62); s.lathe([(.0060, 0), (.0100, .0020), (.0112, .0100), (.0118, .0200), (.0104, .0280), (.0060, .0305), (0, .0310)], 'satinp', tuple(e + I * .0070), tuple(I), 26)
    top = T.ray_cast(V((x * .690, 1.0, -.420)), V((0, -1, 0)), .4); y = top[0].y if top[0] is not None else .855; s.lathe([(.0085, -.003), (.0085, .0012), (.0060, .0024)], 'satinp', (x * .690, y, -.420), (0, 1, 0), 22); s.lathe([(.0036, 0), (.0036, .020), (.0052, .0235), (.0054, .0330), (.0040, .0360), (0, .0365)], 'satinp', (x * .690, y, -.420), (0, 1, 0), 20) # the pin that locks it
    if x > 0: # a road map and a notebook, stuck in the pocket
        for i, (z, h, w, m, a) in enumerate(((.315, .150, .112, 'paper', 5), (.330, .146, .110, 'paper', 3), (.250, .124, .090, 'hide', -7))): s.box((.0042 if m == 'paper' else .010, h, w), (x * (.6310 + i * .0050), .330 + h * .10, z), m, turn('X', a) @ turn('Z', x * 4), .0010, 1)
def beside(s):
    """Padding between the back seat and the sides, which used to be open to the springs."""
    R = turn('X', -13)
    for q in (1, -1): c = (q * .5600, .6750, -1.1500); f = lambda p: box(p, c, (.0580, .2050, .0400), .038, R) + .0016 * np.exp(-((p[..., 1] - .640) / .0024) ** 2); put(s, f, (c[0] - .08, .44, -1.29), (c[0] + .08, .92, -1.02), 'padded', .0050, 1900)
def badge(s, front):
    """The car's name in bright script on the dash in front of the passenger."""
    cu = bpy.data.curves.new('b', 'FONT'); cu.body = 'Mistral'; cu.size = .0300; cu.shear = .34; cu.extrude = .0007; cu.bevel_depth = .00022; cu.bevel_resolution = 1; cu.space_character = .92; o = bpy.data.objects.new('b', cu); bpy.context.scene.collection.objects.link(o); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); P = np.array([v.co[:] for v in me.vertices]); F = [tuple(p.vertices) for p in me.polygons]; w = np.ptp(P[:, 0]); T = web(front); X0 = .500; Y0 = .7560; Q = []
    for px, py, pz in P: x, y = X0 - px, Y0 + py; h = T.ray_cast(V((x, y, .30)), V((0, 0, 1)), .4); Q.append((x, y, (h[0].z if h[0] is not None else .52) - .0010 - pz))
    s.mesh(Q, F, 'alu', 40.); s.rod((X0, Y0 - .0085, Q[0][2]), (X0 - w - .012, Y0 - .0085, Q[0][2]), .0008, 'alu', 6); print('badge', round(float(w), 3), 'wide at z', round(Q[0][2], 3))
