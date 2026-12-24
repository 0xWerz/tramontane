"""The inside of the 240Z, modelled from photographs of right-hand-drive cars of 1972: a dashboard in one piece of padded vinyl, dials at the bottom of deep cones, a wooden wheel on slotted black spokes, a trapezoid of heater and radio, a quilted tunnel. Every badge and word on it is invented.
Metres, game axes: x to the car's left, y up, z forwards; the driver sits at x = -.42."""
import math
import numpy as np
from mathutils import Vector as V
from mathutils.geometry import tessellate_polygon
from shop import Shop, turn, orient, unit, shade; from kit import spline
from sculpt import *
PI = math.pi; X = -.4193; WHEEL = np.array([X, .7147, -.0079]); WAY = np.array([0, .4304, -.9026]); RIM = .176
FACING = lambda up=0, yaw=0: turn('Y', 180 + yaw) @ turn('X', -up)   # a panel's own axes: right, up and towards the driver
ring2 = lambda w, h, r, n=8: [(sx * (w / 2 - r) + r * math.cos(a), sy * (h / 2 - r) + r * math.sin(a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for a in [math.radians(a0 + 90 * i / n) for i in range(n + 1)]]
def picture(s, w, h, m, box=(0, 0, 1, 1), z=0., n=1):
    """A flat print, w by h, with its corner of the sheet: box = left, top, right, bottom."""
    a, b, c, d = box; q = [(-w / 2, -h / 2, z, a, d), (w / 2, -h / 2, z, c, d), (w / 2, h / 2, z, c, b), (-w / 2, h / 2, z, a, b)]; k = [0, 1, 2, 0, 2, 3]; s.soup(np.array([q[i][:3] for i in k], float), np.tile([0, 0, 1.], (6, 1)), m, np.array([q[i][3:] for i in k], float))
def round_picture(s, r, m, at, z=0., n=48):
    """A round print; at: middle and half sizes in the sheet."""
    a = np.arange(n + 1) / n * 2 * PI; P, U = [], []
    for k in range(n):
        for q, e in ((0, 0), (math.cos(a[k]), math.sin(a[k])), (math.cos(a[k + 1]), math.sin(a[k + 1]))): P.append((q * r, e * r, z)); U.append((at[0] + q * at[2], at[1] - e * at[3]))
    s.soup(np.array(P), np.tile([0, 0, 1.], (n * 3, 1)), m, np.array(U))
def pierced(s, outer, holes, t, m, e=.0006):
    """A plate cut out of sheet, with holes through it, every edge broken by e. Lies in x and y, t thick."""
    def way(L, ccw): a = sum(L[i][0] * L[(i + 1) % len(L)][1] - L[(i + 1) % len(L)][0] * L[i][1] for i in range(len(L))); return L if (a > 0) == ccw else L[::-1]
    def inset(L, d): Q = np.array(L); n = len(Q); o = []; [o.append(Q[i] + (lambda a, b: (lambda k: k * d / max(.35, float(k @ np.array([-a[1], a[0]]))))(unit(np.array([-a[1] - b[1], a[0] + b[0]]))))(unit(Q[i] - Q[i - 1]), unit(Q[(i + 1) % n] - Q[i]))) for i in range(n)]; return np.array(o)
    loops = [way(list(outer), True)] + [way(list(h), False) for h in holes]; ins = [inset(L, e) for L in loops]; tri = tessellate_polygon([[V((x, y, 0)) for x, y in L] for L in ins]); flat = np.concatenate(ins); P, N = [], []
    for a, b, c in tri:
        q = flat[[a, b, c]]; q = q if (q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (q[1, 1] - q[0, 1]) > 0 else q[[0, 2, 1]]; P += [(x, y, t / 2) for x, y in q] + [(x, y, -t / 2) for x, y in q[::-1]]; N += [(0, 0, 1)] * 3 + [(0, 0, -1)] * 3
    s.soup(np.array(P, float), np.array(N, float), m)
    for L, I in zip(loops, ins):
        L = np.array(L); n = len(L); P, F = [], []
        for w, z in ((I, t / 2), (L, t / 2 - e), (L, -t / 2 + e), (I, -t / 2)): P += [(x, y, z) for x, y in w]
        for j in range(3): F += [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for i in range(n)]
        s.mesh(P, F, m, 50.)
def screw(s, p, d=(0, 0, 1), r=.0032, m='chrome'):
    """A domed cross-head."""
    s.lathe([(r, -.0004), (r, .0004), (r * .8, r * .42), (r * .42, r * .56), (0, r * .58)], m, p, d, 16)
    with s.at(p, orient(d, s.seed % 97 / 15.)): s.seed = s.seed * 16807 % 2147483647; [s.box((r * 1.05, r * .1, r * .2), (0, r * .57, 0), 'soot', turn('Y', a), 0, 1) for a in (0, 90)]
def stitches(s, C, O, m='thread', every=.0042, long=.0030, r=.00042, lift=.0002):
    """A line of thread: C the places it runs through, O the way the surface looks there."""
    C, O = np.asarray(C, float), np.asarray(O, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; k = max(1, int(L[-1] / every)); at = lambda t: np.array([np.interp(t, L, C[:, i]) for i in range(3)]); no = lambda t: unit([np.interp(t, L, O[:, i]) for i in range(3)])
    for i in range(k): a, b = i * every, i * every + long; o = no((a + b) / 2); s.tube([at(a) - o * r * .8, at(a * .75 + b * .25) + o * (r + lift), at(a * .25 + b * .75) + o * (r + lift), at(b) - o * r * .8], r, m, 5, 1, False)
def weave(s, f, lo, hi, m, tris, bone='body', step_=.003, keep=None): # a soft shape, straight into the car
    p, n = solid(f, lo, hi, step_, tris, keep=keep); s.car.put(p, n, None, m, bone); return len(p) // 3
# ---- the dashboard
DIAL = [np.array([-.329, .738, .236]), np.array([-.511, .738, .236])]; UP = 13.; dA = A([0, math.sin(math.radians(UP)), -math.cos(math.radians(UP))]); POD = [np.array([x, .774, .236]) for x in (.106, .002, -.102)]; PUP = 6.; pA = A([0, math.sin(math.radians(PUP)), -math.cos(math.radians(PUP))])
TOP, FOOT = np.array([.212, .672]), np.array([.142, .449]); LEAN = math.degrees(math.atan2(TOP[0] - FOOT[0], TOP[1] - FOOT[1])); HALF = lambda y: .131 + (TOP[1] - y) / (TOP[1] - FOOT[1]) * .024 # the panel in the middle: its top and foot (z, y), and half its width
PAD = [tuple(q) for q in spline([(.575, .846), (.52, .840), (.455, .829), (.39, .8105), (.325, .7965), (.262, .7905), (.212, .7760), (.1865, .7500), (.1840, .7220), (.1990, .6980), (.2300, .6850), (.30, .681), (.54, .676)], 14)] # the padded roll, seen from the side: (z, y)
GLASS = lambda x, z: .472 * np.abs(x) ** 2.72 * step(.26, .46, z) # how far the foot of the windscreen comes back towards the sides
def dash(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; e = np.abs(x) / .735; zz = z + GLASS(x, z); roll = .010 * step(.75, 1., e)
    pad = poly(zz, y, PAD) - .012
    low = poly(zz, y, [(.250, .700), (.236, .650), (.240, .520), (.262, .492), (.54, .484), (.54, .700)]) - .012; d = join(pad, low, .035)
    big = [cone(p, c - dA * .16, c + dA * .079, .062, .0855, .010) for c in DIAL]; brow = join(big[0], big[1], .034); fill = box(p, (-.420, .690, .285), (.150, .052, .085), .03, turn('X', -10)); d = join(d, join(brow, fill, .03), .040)
    pods = [cone(p, c - pA * .170 - A([0, .013, 0]), c + pA * .066, .0475, .0516, .007) for c in POD]; row = join(join(pods[0], pods[1], .010), pods[2], .010); d = join(d, row, .024)
    u = (z - FOOT[0]) * math.cos(math.radians(LEAN)) - (y - FOOT[1]) * math.sin(math.radians(LEAN)); st = both(both(-u + .001, np.abs(x) - HALF(y) - .009, .016), both(y - .70, -(y - .447), .01), .010); st = np.maximum(st, z - .42); d = join(d, st, .030)
    d = both(both(d, np.abs(x) - .738, .03), zz - .474, .003)
    for c in DIAL: d = less(d, cone(p, c - dA * .004, c + dA * .092, .0605, .0805), .009)
    for c in POD: d = less(d, cone(p, c - pA * .004, c + pA * .110, .0420, .0458), .006)
    d = less(d, np.maximum(np.maximum(np.abs(u) - .040, np.abs(x) - HALF(y) + .026), np.maximum(y - .655, .468 - y)), .002) # the hollow behind the panel
    gx, gy = x - .414, y - .584; g = frame(gx, gy, .218, .064, .016); d = less(d, np.maximum(np.abs(g) - .0014, np.abs(z - .235) - .016), .003); d = d + .0020 * (step(0., -.004, g) * step(.27, .24, z)) # the glove box: a gap all round, and its lid lies a little deeper
    for s_ in (1, -1): d = less(d, np.maximum(frame(x - s_ * .36, zz - .432, .205, .0080, .006), np.abs(y - .823) - .02), .004) # slots that clear the windscreen
    return d
def dashboard(s):
    weave(s, dash, (-.76, .43, .10), (.76, .86, .50), 'vinyl', 34000, step_=.0028); black = 'satinp'
    # the big ones: a cone of black plastic with fine steps, a bright ring, the face, the needle
    for i, c in enumerate(DIAL):
        F = FACING(UP)
        with s.at(c, F):
            s.lathe([(.0800, .0790), (.0787, .0800), (.0774, .0780), (.0745, .0640), (.0739, .0640), (.0715, .0520), (.0709, .0520), (.0686, .0400), (.0680, .0400), (.0657, .0280), (.0651, .0280), (.0628, .0160), (.0622, .0160), (.0606, .0075), (.0590, .0068)], black, d=(0, 0, 1), seg=72, angle=24.); s.lathe([(.0590, .0070), (.0578, .0076), (.0566, .0066), (.0562, .0040), (.0560, .0)], 'chrome', d=(0, 0, 1), seg=72)
            round_picture(s, .0562, 'dial', (.625 + i * .25, .25, .125, .25), z=.0004, n=64)
        n = Shop(s.car, f'needle{i}'); t = 216 * PI / 180; T = turn('Z', 216)
        with n.at(c, F):
            n.lathe([(.0072, .0008), (.0072, .0052), (.0060, .0066), (0, .0070)], black, d=(0, 0, 1), seg=28); Q = [(-.0100, -.0015), (.034, -.0009), (.0475, -.0003), (.0475, .0003), (.034, .0009), (-.0100, .0015)]
            with n.at((0, 0, .0044), T): n.prism(Q, .0007, 'needle', bevel=.0002, seg=1)
    for i, c in enumerate(POD):
        with s.at(c, FACING(PUP)): s.lathe([(.0446, .0590), (.0436, .0600), (.0424, .0580), (.0420, .0450), (.0416, .0450), (.0414, .0340), (.0410, .0340), (.0406, .0180), (.0402, .0180), (.0398, .0060), (.0388, .0050)], black, d=(0, 0, 1), seg=56, angle=24.); s.lathe([(.0388, .0052), (.0380, .0058), (.0372, .0050), (.0369, .0030), (.0368, .0)], 'chrome', d=(0, 0, 1), seg=56); round_picture(s, .0370, 'dial', (.0625 + i * .125, .875, .0625, .125), z=.0004, n=48)
    # clearing slots: a dark throat and bars across it
    for q in (1, -1):
        zs = np.linspace(.2, .5, 601); back = lambda x, w: float(np.interp(w, zs + GLASS(x, zs), zs)); top = lambda x, w: float(hit(dash, (x, .95, back(x, w)), (0, -1, 0))[0][1])
        for i in range(27): x = q * .36 + (i - 13) * .0150; s.box((.0034, .010, .0170), (x, (top(x, .4205) + top(x, .4435)) / 2 - .0068, back(x, .432)), black, bevel=.0008, seg=1)
        o = ring2(.4150, .0210, .0085, 6); o = [(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n) for a, b in zip(o, o[1:] + o[:1]) for n in [max(1, int(abs(b[0] - a[0]) / .012))] for k in range(n)]; o = [(q * .36 + u, top(q * .36 + u, .432 + w) + .0004, back(q * .36 + u, .432 + w)) for u, w in o]; s.tube(o + o[:1], .0017, black, 8, 1, False) # the bezel round it
    # glove box: its lock and badge
    p, n = hit(dash, (.424, .690, -.2), (0, 0, 1)); o = unit(n); s.lathe([(.0125, -.004), (.0125, .0010), (.0112, .0024), (.0098, .0026), (.0092, .0010), (.0050, .0008)], 'chrome', p, o, 32); s.lathe([(.0088, .0004), (.0084, .0030), (0, .0036)], 'alloy', p, o, 24); s.box((.0013, .0009, .0075), p + o * .0037, 'soot', orient(o, .6), 0, 1)
    p, n = hit(dash, (.560, .610, -.2), (0, 0, 1))
    with s.at(p + n * .0012, FACING()): s.prism(ring2(.112, .0135, .002, 3), .0022, black, bevel=.0005, seg=1); picture(s, .108, .0112, 'print', (0, .4375, .5, .5), .00125)
    # two round vents at the ends that turn like an eye in its socket
    for x, yaw in ((.678, -14), (-.678, 12)):
        p, n = hit(dash, (x, .600, -.2), (0, 0, 1))
        with s.at(p, FACING(4)):
            s.lathe([(.0385, -.004), (.0385, .0022), (.0360, .0040), (.0330, .0036), (.0315, .0008)], 'chrome', d=(0, 0, 1), seg=44)
            with s.at((0, 0, -.004), turn('Y', yaw) @ turn('X', 9)):
                s.lathe([(.0312, -.002), (.0300, .0060), (.0282, .0092), (.0268, .0094), (.0262, .0060), (.0255, -.016), (0, -.016)], black, d=(0, 0, 1), seg=40); [s.box((2 * math.sqrt(max(0, .0264 ** 2 - y * y)), .0013, .014), (0, y, .001), black, turn('X', 18), .0004, 1) for y in np.linspace(-.021, .021, 7)]; s.box((.0016, .050, .010), (0, 0, -.004), black, bevel=.0004, seg=1); s.lathe([(.0062, .004), (.0060, .0100), (.0045, .0112), (0, .0114)], 'chrome', d=(0, 0, 1), seg=20)
# ---- the panel in the middle: air, heat, and the radio
def stack(s):
    mid = np.array([0, (TOP[1] + FOOT[1]) / 2, (TOP[0] + FOOT[0]) / 2]); H = math.hypot(*(TOP - FOOT)); w = lambda v: 2 * (HALF(mid[1] + v * math.cos(math.radians(LEAN))) - .008); black = 'crackle'
    with s.at(mid + FACING(LEAN) @ np.array([0, 0, .0022]), FACING(LEAN)):
        def plate(v0, v1, z=0., hole=()):
            a, b, r = w(v0) / 2, w(v1) / 2, .006; q = [(-a, v0), (a, v0), (b, v1), (-b, v1)]; o = []
            for i in range(4):
                p0, p1, p2 = (np.array(q[(i + k) % 4]) for k in (-1, 0, 1)); A_, B_ = p1 + unit(p0 - p1) * r, p1 + unit(p2 - p1) * r; o += [tuple(A_ * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + B_ * t * t) for t in np.linspace(0, 1, 6)]
            with s.at((0, 0, z)): pierced(s, o, hole, .0036, black)
            C = np.array([(x, y, z + .0018) for x, y in o + o[:1]]); I = C * [1, 1, 1]; s.tube(np.array([(x * (1 - .0016 / max(abs(x), .01)), y + (.0016 if y < (v0 + v1) / 2 else -.0016), zz) for x, y, zz in C]), .0011, 'chrome', 6, 1, False)
        vent = ring2(.176, .040, .005, 4); top, bot = H / 2 - .008, -H / 2 + .008; vy = top - .031
        plate(top - .122, top, hole=[[(x, y + vy) for x, y in vent]] + [[(x + .024, y + top - .066 - i * .0165) for x, y in ring2(.106, .0032, .0015, 2)] for i in range(3)])
        # the vent: a bright frame, two rows of blades, tabs to turn them
        k = len(vent); q2 = ring2(.170, .034, .004, 4); s.mesh([(x, y + vy, z) for L, z in ((vent, .0016), (vent, .0044), (q2, .0050), (q2, -.030)) for x, y in L], [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(3) for i in range(k)], 'chrome'); s.box((.180, .044, .002), (0, vy, -.030), 'soot', bevel=0, seg=1)
        for y in (-.0085, 0, .0085): s.box((.169, .0011, .011), (0, vy + y, .0005), 'chrome', turn('X', 14), .0004, 1)
        for i in range(8): s.box((.0011, .033, .012), (-.074 + i * .0211, vy, -.012), 'satinp', turn('Y', 16 if i < 4 else -16), .0003, 1)
        for x in (-.042, .042): s.box((.0085, .0085, .0060), (x, vy, .0062), 'satinp', bevel=.0014)
        # fan knob, three sliders, and what they say
        fan = (-.078, top - .0825); s.lathe([(.0170, .0018), (.0170, .0032), (.0150, .0042)], 'chrome', (*fan, 0), (0, 0, 1), 40)
        P, F, n = [], [], 60
        for r, z in ((.0138, .0030), (.0138, .0150), (.0126, .0170), (.0095, .0174), (0, .0168)): P += [(fan[0] + (r + (.0005 if r == .0138 and i % 3 == 0 else 0)) * math.cos(i / n * 2 * PI), fan[1] + (r + (.0005 if r == .0138 and i % 3 == 0 else 0)) * math.sin(i / n * 2 * PI), z) for i in range(n)]
        F = [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(4) for i in range(n)]; s.mesh(P, F, 'satinp', 30.); s.box((.0012, .0085, .0006), (fan[0] - .0035, fan[1] + .0085, .0176), 'paper', turn('Z', 24), 0, 1)
        s.box((.118, .052, .002), (.024, top - .0825, -.012), 'soot', bevel=0, seg=1)
        for i, x in enumerate((-.012, .046, .012)): y = top - .066 - i * .0165; s.box((.0032, .0016, .014), (x + .012, y, .006), 'chrome', bevel=.0004, seg=1); s.box((.0125, .0072, .0058), (x + .012, y, .0148), 'satinp', bevel=.0015); s.box((.0012, .0074, .0004), (x + .012, y, .0178), 'paper', bevel=0, seg=1)
        picture(s, .236, .060, 'print', (0, 0, 1, .25), .00195) if False else None
        with s.at((.0, top - .0855, .0)): picture(s, .216, .054, 'print', (0, 0, 1, .25), .00192)
        # the radio: a chrome face, a lit scale, five keys, two knobs
        ry = bot + .046; plate(bot, top - .125, hole=[[(x, y + ry) for x, y in ring2(.172, .058, .003, 3)]])
        s.prism([(x, y + ry) for x, y in ring2(.170, .056, .003, 3)], .010, 'satinp', (0, 0, -.0008), bevel=.0012); k3 = ring2(.170, .056, .003, 3); s.tube([(x, y + ry, .0042) for x, y in k3 + k3[:1]], .0010, 'chrome', 6, 1, False)
        with s.at((0, ry + .0105, .0)): s.prism(ring2(.098, .0255, .003, 3), .0030, 'gloss', (0, 0, .0044), bevel=.0010, seg=1); picture(s, .093, .0232, 'scale', (0, .25, .5, .375), .0060); s.box((.0009, .0190, .0003), (.0145, 0, .0062), 'needle', bevel=0, seg=1)
        for i in range(5): s.box((.0166, .0128, .0110), (-.0392 + i * .0196, ry - .0165, .0060), 'satinp', turn('X', -4), .0018); s.box((.0120, .0010, .0004), (-.0392 + i * .0196, ry - .0165, .0118), 'chrome', turn('X', -4), 0, 1)
        for q in (1, -1): s.lathe([(.0135, .0040), (.0135, .0056), (.0118, .0062), (.0112, .0062), (.0108, .0190), (.0096, .0206), (.0060, .0208), (.0056, .0196), (0, .0194)], 'satinp', (q * .0668, ry + .004, 0), (0, 0, 1), 36); s.lathe([(.0112, .0170), (.0114, .0176), (.0112, .0182)], 'chrome', (q * .0668, ry + .004, 0), (0, 0, 1), 36); s.box((.0010, .0050, .0004), (q * .0668, ry + .0122, .0207), 'paper', bevel=0, seg=1)
        for q in (1, -1): [screw(s, (q * (w(y) / 2 - .0085), y, .0018), r=.0029) for y in (top - .0085, top - .1135, bot + .0085)]
# ---- the steering column, its two stalks and the lock
def column(p):
    q = p - A(WHEEL); t = -(q @ A(WAY)); v = q - (q @ A(WAY))[..., None] * A(WAY); x = v[..., 0]; u = v @ A(np.cross(WAY, (-1, 0, 0))); g = step(.05, .20, t); d = frame(x, u + .004, .046 - .004 * g, .043 - .004 * g, .026); d = np.sqrt(np.maximum(d + .006, 0) ** 2 + np.maximum(np.abs(t - .155) - .105 + .006, 0) ** 2) + np.minimum(np.maximum(d, np.abs(t - .155) - .105) + .006, 0) - .006
    lug = cone(p, WHEEL - WAY * .098 + (-.022, -.012, 0), WHEEL - WAY * .098 + (-.082, -.030, -.012), .024, .0205, .004); d = join(d, lug, .014); return less(d, np.maximum(np.abs(u + .006) - .0007, -d - .002), .001) # two halves, screwed together: a seam runs along both sides
def steering(s):
    weave(s, column, (-.56, .57, -.02), (-.34, .74, .26), 'moulded', 5200, step_=.0024)
    p = WHEEL - WAY * .098 + (-.082, -.030, -.012); d = unit(np.array([-.060, -.018, -.012])); s.lathe([(.0205, .0), (.0190, .0030), (.0150, .0036), (.0138, .0020)], 'chrome', p, d, 36); s.lathe([(.0136, .0010), (.0130, .0040), (0, .0046)], 'alloy', p, d, 30); s.box((.0024, .0030, .0110), p + d * .0036, 'soot', orient(d, .5), 0, 1)
    with s.at(p + d * .018, orient(d, .5)): s.box((.0020, .030, .0070), (0, 0, 0), 'zinc', bevel=.0006, seg=1); s.prism(ring2(.024, .028, .009, 6), .0052, 'satinp', (0, .026, 0), turn('Y', 90), .0016); s.lathe([(.0046, -.003), (.0046, .003)], 'soot', (.0, .034, 0), (1, 0, 0), 12) # the key
    s.tube([p + d * .052, p + d * .060 + (0, -.012, 0), p + d * .058 + (.004, -.045, .004), p + d * .056 + (.006, -.062, .006)], .0011, 'chrome', 6, 6); s.prism(ring2(.026, .040, .010, 6), .0036, 'hide', p + d * .056 + (.007, -.084, .007), turn('Y', 70), .0010)
    for q, L, up, tip in ((1, .148, .030, .044), (-1, .112, .016, .034)): # lights and indicators to the left of the wheel, wipers to the right
        a = WHEEL - WAY * .078 + (q * .040, .004, 0); b = a + np.array([q * L, up, -.020]); m = a + (b - a) * .5 + (0, .004, 0); C, T = s.tube([a, m, b], [.0062, .0052, .0046], 'chrome', 14, 8); d = unit(b - m); s.lathe([(.0050, -tip), (.0082, -tip + .002), (.0096, -tip * .5), (.0098, -.004), (.0084, .0006), (.0040, .0022), (0, .0024)], 'satinp', b + d * tip * .7, d, 26); s.lathe([(.0099, -tip * .45), (.0101, -tip * .43), (.0101, -tip * .39), (.0099, -tip * .37)], 'paper', b + d * tip * .7, d, 26); s.lathe([(.0110, 0), (.0100, .008), (.0066, .012)], 'moulded', a + unit(m - a) * .004, unit(m - a), 24)
def wheel(s):
    """Rosewood round a steel ring, three slotted spokes, a padded boss laced round its edge."""
    w = Cab(s.car, 'steer'); F = FACING(math.degrees(math.asin(WAY[1])))
    with w.at(WHEEL, F):
        SP = (33, 147, 270); tilt = math.degrees(math.atan2(.026, RIM - .052)); arms = [turn('Z', a) for a in SP]
        def rim(p): # a hoop with a rest for every finger behind it, swelling into each spoke
            x, y, z = p[..., 0], p[..., 1], p[..., 2]; o = np.sqrt(x * x + y * y); a = np.arctan2(y, x); b = np.arctan2(z, o - RIM); d = np.sqrt((o - RIM) ** 2 + (z * .95) ** 2) - .0126 + .0010 * np.maximum(0, -np.sin(b - .35)) ** 2 * (.5 + .5 * np.cos(a * 40)) ** 1.5
            for R in arms: q = p @ A(R); d = join(d, box(q, (RIM - .018, 0, -.0022), (.0125, .0158, .0040), .0038, turn('Y', -tilt)), .016)
            return d
        p, n = solid(rim, (-.195, -.195, -.02), (.195, .195, .02), .0020, 9000); T = p.reshape(-1, 3, 3); a = np.arctan2(T[..., 1], T[..., 0]); a = np.where((a.max(1) - a.min(1) > PI)[:, None] & (a < 0), a + 2 * PI, a); b = np.arctan2(T[..., 2], np.hypot(T[..., 0], T[..., 1]) - RIM); b = np.where((b.max(1) - b.min(1) > PI)[:, None] & (b < 0), b + 2 * PI, b); w.soup(p.astype(float), n.astype(float), 'timber', np.stack([a * RIM / .32, b * .0126 / .32], -1).reshape(-1, 2))
        for an in SP:
            with w.at((0, 0, 0), turn('Z', an)): # one spoke along x: from the boss, set back, up to the rim
                L = RIM - .012 - .040; O = [(-.004, -.0215), (L * .55, -.0165), (L * .90, -.0148), (L + .004, -.0190), (L + .004, .0190), (L * .90, .0148), (L * .55, .0165), (-.004, .0215)]; holes = [[(x0 + x, y) for x, y in ring2(.0125, wd, .0040, 4)] for x0, wd in ((.040, .0200), (.0615, .0180), (.0825, .0162))]
                with w.at((.040, 0, -.0262), turn('Y', -tilt)): pierced(w, O, holes, .0028, 'enamel', .0006)
        w.lathe([(.040, -.052), (.0500, -.050), (.0560, -.0440), (.0575, -.0300), (.0575, -.0100), (.0560, .0000), (.0530, .0070), (.0470, .0115), (.0420, .0125), (.0400, .0112), (.0385, .0108), (.0360, .0120), (.0150, .0132), (0, .0134)], 'padded', d=(0, 0, 1), seg=72); w.lathe([(.0386, .0106), (.0378, .0126), (.0366, .0122)], 'chrome', d=(0, 0, 1), seg=64); round_picture(w, .0362, 'print', (.125, .625, .125, .125), .0136, 56)
        n = 64 # the lacing: a thread that crosses over the edge of the boss, stitch by stitch
        for i in range(n): a, b = i / n * 2 * PI, (i + .72) / n * 2 * PI; w.tube([(math.cos(a) * .0566, math.sin(a) * .0566, -.0012), (math.cos(a * .6 + b * .4) * .0560, math.sin(a * .6 + b * .4) * .0560, .0032), (math.cos(b) * .0526, math.sin(b) * .0526, .0086)], .00060, 'thread', 5, 3, False)
        w.lathe([(.0500, -.120), (.0420, -.110), (.0400, -.056), (.0410, -.050)], 'moulded', d=(0, 0, 1), seg=44)
# ---- the tunnel, and what stands on it
class Cab(Shop):
    def soup(s, p, n, m, uv=None): # wood is a picture that runs along what was turned from it
        if m == 'timber' and uv is None: a = np.arctan2(p[:, 2], p[:, 0]).reshape(-1, 3); a = np.where((np.ptp(a, 1) > PI)[:, None] & (a < 0), a + 2 * PI, a).reshape(-1); uv = np.stack([p[:, 1] / .16 + .3, a * .018 / .16], 1)
        super().soup(p, n, m, uv)
CREST = [tuple(q) for q in spline([(.170, .449), (.128, .438), (.088, .411), (.046, .392), (-.03, .383), (-.18, .374), (-.36, .369), (-.52, .374), (-.655, .376)], 4)]
def console(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; w = .090 + .034 * step(-.05, .14, z) - .004 * step(-.2, -.6, z) + .16 * np.maximum(.372 - y, 0); d = poly(z, y, CREST + [(-.670, .355), (-.670, .22), (.19, .22), (.20, .44)]) + .004; d = both(d, np.abs(x) - w, .016)
    d = less(d, box(p, (0, .409, .088), (.066, .03, .031), .006, turn('X', 27)) , .003) if False else d
    d = less(d, box(p, (0, .392, -.026), (.057, .0125, .052), .010), .004); d = less(d, box(p, (0, .385, -.205), (.050, .0070, .036), .004), .002); d = less(d, box(p, (0, .365, -.475), (.060, .062, .096), .012), .005); return less(d, box(p, (0, .378, -.305), (.034, .0040, .030), .003), .002)
def tunnel(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; top = .338 + .115 * step(.05, .36, z) + .030 * step(-.45, -.75, z); w = .098 + (top - y) * .66 * step(0, .03, top - y); return both(y - top, np.abs(x) - w, .055)
GEAR = np.array([0, .372, -.020]); KNOB = np.array([.004, .524, -.074])
def gaiter(p): # a leather sleeve tied round the lever: it hangs in folds that run down and out, crossed by a few creases
    a, b = GEAR + (0, .006, -.004), GEAR + (KNOB - GEAR) * .60; ax = b - a; L = np.linalg.norm(ax); ax = ax / L; q = p - A(a); t = q @ A(ax) / L; v = q - (t * L)[..., None] * A(ax); th = np.arctan2(v[..., 2], v[..., 0]); s = cl(t, 0, 1); k = 1 - s; ell = np.sqrt(v[..., 0] ** 2 + (v[..., 2] * (1 + .10 * k)) ** 2 + (v[..., 1]) ** 2)
    r = .0115 + .044 * k ** 1.15 + .010 * np.sin(PI * s) ** 1.5; f = np.sin(7 * th + 1.8 * np.sin(2 * th + 1.) + 5.5 * s) * (.0010 + .0052 * np.sin(PI * cl(s * .93 + .05, 0, 1)) ** .7) + .0026 * np.sin(33 * s + 2.4 * np.sin(2 * th) + 1.3 * np.sin(5 * th + 2)) * step(.05, .3, s) * step(1., .75, s); d = (ell - r - f) * .62; d = np.maximum(d, (np.abs(t - .5) - .5) * L); return join(d, box(p, (0, .3835, -.026), (.055, .0016, .050), .0015), .012)
def grip(p): # the handbrake's leather boot
    a, b = np.array([-.117, .318, -.372]), np.array([-.117, .392, -.262]); ax = (b - a) / np.linalg.norm(b - a); L = np.linalg.norm(b - a); q = p - A(a); t = q @ A(ax) / L; v = q - (t * L)[..., None] * A(ax); th = np.arctan2(v[..., 1], v[..., 0]); s = cl(t, 0, 1); r = .0125 + .020 * (1 - s) ** 1.3; f = .0022 * np.sin(34 * s + 1.8 * np.sin(2 * th)) * step(1., .8, s) + .0014 * np.sin(5 * th + 3 * s); return np.maximum((ln(v) - r - f) * .7, (np.abs(t - .5) - .5) * L)
def middle(s):
    weave(s, console, (-.15, .22, -.70), (.15, .47, .22), 'moulded', 5600, step_=.0026); weave(s, tunnel, (-.24, .18, -.76), (.24, .47, .60), 'quilt', 2400, step_=.005, keep=lambda c: (c[:, 1] > .186) & (c[:, 2] > -.745) & (c[:, 2] < .575))
    weave(s, gaiter, (-.075, .375, -.095), (.075, .478, .045), 'hide', 7000, step_=.0014); weave(s, grip, (-.165, .30, -.42), (-.07, .41, -.24), 'hide', 2000, step_=.0016)
    n = GEAR + (KNOB - GEAR) * .565; u = unit(KNOB - GEAR); s.lathe([(.0150, -.003), (.0158, -.0012), (.0158, .0012), (.0150, .003)], 'lace', n, u, 30); s.lathe([(.0146, .001), (.0154, .003), (.0154, .005), (.0146, .007)], 'lace', n, u, 30); k = n + np.array([.004, .001, -.0156])
    for dx, l in ((-.012, .055), (.011, .068)): s.tube([k, k + (dx * .5, .006, -.008), k + (dx, -.012, -.016), k + (dx * 1.5, -.034, -.026), k + (dx * 1.3, -l + .004, -.036)], .00135, 'lace', 7, 7)
    for q in (1, -1): s.tube([k, k + (q * .010, .010, -.004), k + (q * .020, .003, -.008), k + (q * .011, -.004, -.006), k], .0013, 'lace', 7, 7)
    s.rod(GEAR + u * .05, KNOB - u * .012, .0052, 'chrome', 18); s.lathe([(.0078, -.0005), (.0084, .004), (.0074, .0105), (.0060, .012)], 'chrome', KNOB - u * .020, u, 28)
    with s.at(KNOB - u * .012, orient(u)):
        s.lathe([(0, 0), (.0078, 0), (.0098, .0020), (.0118, .0080), (.0150, .0190), (.0182, .0300), (.0196, .0370), (.0193, .0425), (.0176, .0466), (.0150, .0484), (.0138, .0484)], 'timber', seg=44); s.lathe([(.0144, .0478), (.0140, .0494), (.0128, .0496)], 'chrome', seg=40)
    with s.at(KNOB - u * .012 + u * .0494, orient(u) @ turn('X', -90)): round_picture(s, .0129, 'print', (.3125, .5625, -.0625, -.0625), n=36)
    # two rockers on the slope, a choke lever in its slot, an ash tray, a coin tray
    sl = math.degrees(math.atan2(.411 - .438, .088 - .128)); F = np.stack([(-1, 0, 0), unit((0, .438 - .411, .128 - .088)), unit(np.cross((-1, 0, 0), unit((0, .027, .040))))], 1)
    with s.at(np.array([0, .4275, .106]) + F[:, 2] * .0015, F):
        pierced(s, ring2(.150, .050, .006, 4), [[(x + dx, y) for x, y in ring2(.040, .0215, .003, 3)] for dx in (-.034, .034)], .0040, 'satinp')
        for dx, w in ((-.034, 0), (.034, 1)):
            for q in (1, -1): s.box((.0385, .0105, .0085), (dx, q * .0050, .0012), 'satinp', turn('X', q * 9 * (1 if w else -1)), .0014)
            s.box((.0150, .0052, .0010), (dx, .0052 if w else -.0052, .0061 if w else .0060), 'amberlens', turn('X', 9), .0004, 1); picture(s, .034, .0085, 'print', (.5 + .125 * w, .5, .625 + .125 * w, .53125), .0022) if False else None
        [screw(s, (q * .069, 0, .0020), r=.0026) for q in (1, -1)]
    with s.at((.0, .3795, -.128), turn('X', -90) @ turn('Z', 180)): # the slotted plate the choke runs in
        pierced(s, ring2(.052, .062, .005, 4), [[(x + .008, y) for x, y in ring2(.0042, .046, .002, 3)]], .0024, 'satinp', .0005); picture(s, .014, .046, 'print', (.5, .5, .5625, .75), .00125)
        with s.at((.008, .010, 0), turn('X', 24)): s.box((.0024, .0075, .034), (0, 0, .013), 'chrome', bevel=.0008, seg=1); s.prism(ring2(.0200, .0125, .0045, 5), .0072, 'satinp', (0, 0, .0325), turn('X', 90), .0018)
    s.box((.0970, .0034, .0690), (0, .3800, -.205), 'satinp', bevel=.0012); s.box((.0900, .0016, .0620), (0, .3818, -.205), 'chrome', bevel=.0007, seg=1); s.box((.0860, .0010, .0580), (0, .3826, -.205), 'crackle', bevel=.0004, seg=1); s.box((.0300, .0030, .0050), (0, .3836, -.232), 'chrome', bevel=.0012)
    # tapes in the open box behind, one with its spine up, and a folded map beside them
    def tape(p, r, k):
        with s.at(p, r): s.box((.1090, .0172, .0700), (0, 0, 0), 'gloss', bevel=.0012, seg=1); s.box((.1000, .0003, .0640), (0, .0088, 0), 'paper', bevel=0, seg=1); picture_y(s, .100, .064, 'print', (.5 + .25 * (k % 2), .75 + .125 * (k // 2), .75 + .25 * (k % 2), .875 + .125 * (k // 2)), .0091)
    tape((0, .330, -.435), turn('Y', 4), 0); tape((.003, .349, -.440), turn('Y', -9) @ turn('X', 3), 1); tape((-.004, .338, -.520), turn('Y', 3) @ turn('X', 38), 2)
    # handbrake
    a, b = np.array([-.117, .385, -.272]), np.array([-.117, .470, -.146]); u = unit(b - a); L = np.linalg.norm(b - a); s.rod(a - u * .05, b, .0072, 'chrome', 20); P = [(.0098, .044), (.0134, .046)] + [(.0140 - (.0008 if i % 2 else 0), .050 + i * .0016) for i in range(int((L - .062) / .0016))] + [(.0134, L - .010), (.0120, L - .006), (.0080, L - .005)]; s.lathe(P, 'satinp', a, u, 30, 20.); s.lathe([(.0068, L - .006), (.0068, L + .008), (.0055, L + .0105), (0, .0112 + L)], 'chrome', a, u, 24)
def picture_y(s, w, h, m, box_, y): # a print that lies flat
    a, b, c, d = box_; q = [(-w / 2, y, h / 2, a, d), (w / 2, y, h / 2, c, d), (w / 2, y, -h / 2, c, b), (-w / 2, y, -h / 2, a, b)]; k = [0, 1, 2, 0, 2, 3]; s.soup(np.array([q[i][:3] for i in k], float), np.tile([0, 1., 0], (6, 1)), m, np.array([q[i][3:] for i in k], float))
# ---- a seat: foam under vinyl, a woven middle in padded ribs, piping along every edge. Its surfaces are where the two of them were measured to sit
SIT = [(-.105, .330), (-.125, .354), (-.16, .361), (-.20, .361), (-.28, .348), (-.36, .317), (-.44, .278), (-.52, .250)]; REST = [(-.560, .330), (-.594, .42), (-.637, .50), (-.681, .60), (-.715, .70), (-.733, .80), (-.750, .90), (-.764, 1.0), (-.772, 1.045)]
CUSH = [tuple(q) for q in spline([(-.545, .215), (-.555, .245), (-.52, .250), (-.44, .278), (-.36, .317), (-.28, .348), (-.20, .361), (-.16, .361), (-.125, .354), (-.103, .332), (-.098, .290), (-.112, .240), (-.16, .216)], 5)]
BACK = [tuple(q) for q in spline([(-.545, .245), (-.560, .330), (-.594, .42), (-.637, .50), (-.681, .60), (-.715, .70), (-.733, .80), (-.750, .90), (-.764, 1.0), (-.774, 1.050), (-.795, 1.066), (-.818, 1.052), (-.826, 1.00), (-.822, .90), (-.812, .80), (-.800, .70), (-.775, .60), (-.735, .48), (-.690, .36), (-.650, .25)], 4)]
WIDE = lambda y: .236 - .010 * step(.55, .70, y) - .098 * step(.715, .865, y) + .004 * np.sin((y - .25) * 6)
def seat(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; ax = np.abs(x); c = slab(poly(z, y, CUSH), x, .238, .024); side = .026 * step(.135, .205, ax) * step(.262, .215, ax); c = c - side * step(.24, .30, y) * .9; c = join(c, box(p, (0, .232, -.33), (.215, .022, .20), .015), .01)
    b = slab(poly(z, y, BACK), x, WIDE(y), .026); lobe = .034 * step(.125, .195, ax) * step(.275, .215, ax) * step(.78, .66, y) * step(-.80, -.66, z + (y - .6) * .30); b = b - lobe; b = less(b, slab(poly(z, y, [(-.90, .872), (-.70, .872), (-.70, .876), (-.90, .876)]), x, .2), .008); return join(c, b, .006) # a crease under the head rest
def rib(t, n): return np.abs(np.sin(t * n * PI)) ** .55 # foam between two seams
def insert(p): # the woven middle, let into the rest
    x, y, z = p[..., 0], p[..., 1], p[..., 2]; c = poly(z, y, CUSH); fc = frame(x, z + .295, .134, .178, .022); r1 = .0055 * rib((z + .473) / .356, 7) * step(.0, -.010, fc); c = both(np.abs(c + .004) - .010 - r1 + .0020, fc, .006); c = np.maximum(c, .262 - y)
    b = poly(z, y, BACK); fb = frame(x, y - .585, .132 - .012 * step(.6, .8, y), .222, .022); r2 = .0055 * rib((y - .363) / .444, 8) * step(.0, -.010, fb); b = both(np.abs(b + .004) - .010 - r2 + .0020, fb, .006); b = np.maximum(b, -(z + .60 + (y - .42) * .42 + .05)); return np.minimum(c, b)
def seats(s):
    for cx in (.42, -.42):
        with s.at((cx, 0, 0)):
            for f, m, k in ((seat, 'hide', 7600), (insert, 'basket', 6000)): p, n = solid(f, (-.28, .19, -.86), (.28, 1.09, -.07), .0040 if f is seat else .0036, k); s.soup(p.astype(float), n.astype(float), m)
            def pipe(C, o): # a corded edge: a thin round bead, laid on the surface
                Q = np.array([hit(lambda q: seat(q), np.array(c) + np.array(o) * .10, -np.array(o))[0] for c in C]); s.tube(Q, .0024, 'hide', 8, 2, False); return Q
            fz = [(x, z) for x, z in ring2(.274, .362, .024, 5)]; Q = pipe([(x, .36, z - .295) for x, z in fz + fz[:1]], (0, 1, 0)); fy = [(x * (1 - .06 * step(.6, .8, .585 + v)), v) for x, v in ring2(.270, .450, .024, 5)]; Q2 = pipe([(x, .585 + v, -.55 - (.585 + v - .42) * .45) for x, v in fy + fy[:1]], unit((0, .25, 1)))
            for i in range(6): # bright eyelets that let the foam breathe
                for x in (-.082, 0, .082): t = -.473 + .356 * (i + .5 + .5) / 7 if i < 6 else 0; p, n = hit(insert, (x, .60, -.473 + .356 * (i + .5) / 7), (0, -1, 0)); s.lathe([(.0066, -.0010), (.0066, .0006), (.0056, .0014), (.0044, .0010), (.0040, -.0006)], 'chrome', p, n, 20); s.lathe([(.0041, .0), (0, .0)], 'soot', p, n, 14)
            for i in range(1, 7):
                for x in (-.076, 0, .076): p, n = hit(insert, (x, .363 + .444 * (i + .5) / 8, -.30), unit((0, -.1, -1))); s.lathe([(.0066, -.0010), (.0066, .0006), (.0056, .0014), (.0044, .0010), (.0040, -.0006)], 'chrome', p, n, 20); s.lathe([(.0041, .0), (0, .0)], 'soot', p, n, 14)
            for q in (1, -1): s.lathe([(.034, 0), (.034, .007), (.028, .012), (.012, .013), (0, .013)], 'satinp', (q * .238, .285, -.585), (q, 0, 0), 34); s.lathe([(.010, .012), (.009, .016), (0, .017)], 'chrome', (q * .238, .285, -.585), (q, 0, 0), 20); s.box((.030, .020, .46), (q * .165, .198, -.33), 'satinp', bevel=.003) # hinge covers and runners
            s.tube([(.245, .292, -.575), (.262, .300, -.540), (.266, .312, -.490), (.262, .322, -.455)], [.0055, .0055, .0050, .0070], 'chrome', 12, 6)
# ---- doors
def armrest(p, q): # a long pad with a hollow behind it to pull the door shut by
    x = p[..., 0] * q; y, z = p[..., 1], p[..., 2]; d = join(rope(p * A([q, 1, 1]), [(.728, .600, -.055), (.706, .596, -.085), (.690, .590, -.140), (.686, .583, -.240), (.690, .575, -.330), (.708, .570, -.385), (.732, .568, -.415)], [.016, .018, .0195, .021, .020, .018, .015])[0], box(p * A([q, 1, 1]), (.722, .578, -.235), (.018, .014, .145), .010), .018); return less(d, box(p * A([q, 1, 1]), (.727, .612, -.235), (.013, .034, .120), .010), .012)
def doors(s0):
    for q, k in ((1, 'doorL'), (-1, 'doorR')):
        s = Cab(s0.car, k); R = FACING(0, 90 * q) # local: right, up, into the cabin
        card = lambda p, e=0.: slab(frame(p[..., 2] + .110, p[..., 1] - .497, .452 - e, .226 - e, .040), p[..., 0] * q - .7405, .0070, .0030)
        rail = lambda p: join(rope(p * A([q, 1, 1]), [(.7315, .7930, -.590), (.7290, .7935, -.35), (.7290, .7945, -.05), (.7330, .7960, .250)], .0215)[0], box(p * A([q, 1, 1]), (.7400, .772, -.170), (.0080, .024, .420), .006), .02)
        weave(s, card, *sorted([(q * .725, .26, -.58), (q * .755, .74, .36)], key=lambda v: v[0]), 'linen', 2600, k, .0028) if q > 0 else weave(s, card, (-.755, .26, -.58), (-.725, .74, .36), 'linen', 2600, k, .0028)
        weave(s, rail, (min(q * .69, q * .77), .735, -.62), (max(q * .69, q * .77), .825, .28), 'vinyl', 1800, k, .0034); weave(s, lambda p: armrest(p, q), (min(q * .65, q * .76), .53, -.45), (max(q * .65, q * .76), .66, -.02), 'vinyl', 2400, k, .0028)
        for e, r in ((.012, .0011), (.017, .0011)): C = [(q * .7338, .497 + v, -.110 + u) for u, v in ring2(.904 - 2 * e, .452 - 2 * e, .040, 6)]; s.tube(C + C[:1], r, 'linen', 6, 1, False) # two welded lines round the card
        s.tube([(q * .7340, .7420, z) for z in np.linspace(-.585, .33, 12)], .0040, 'chrome', 10, 1)
        def at(z, y): return s.at((q * .7335, y, z), R)
        with at(.055, .500): # the winder
            s.lathe([(.0270, 0), (.0270, .0020), (.0235, .0042), (.0140, .0050), (.0130, .0125), (.0110, .0140), (0, .0142)], 'chrome', d=(0, 0, 1), seg=40)
            with s.at((0, 0, .0125), turn('Z', -62 if q > 0 else -118)): s.prism([(.0095 * math.cos(a), .0095 * math.sin(a)) for a in np.linspace(PI / 2, PI * 1.5, 9)] + [(.082 + .0075 * math.cos(a), .0075 * math.sin(a)) for a in np.linspace(-PI / 2, PI / 2, 9)], .0060, 'chrome', (0, 0, .0010), bevel=.0020); s.lathe([(.0070, .003), (.0070, .006), (.0120, .008), (.0128, .014), (.0125, .026), (.0105, .031), (0, .032)], 'satinp', (.082, 0, 0), (0, 0, 1), 30)
        with at(-.245, .392): # the latch: a bright cup with a lever in it
            o, i = ring2(.104, .056, .013, 6), ring2(.094, .046, .010, 6); n = len(o); s.mesh([(x, y, z) for L, z in ((o, 0), (o, .0030), (i, .0040), (i, -.004), (ring2(.080, .034, .008, 6), -.0060)) for x, y in L], [(j * n + a, j * n + (a + 1) % n, (j + 1) * n + (a + 1) % n, (j + 1) * n + a) for j in range(4) for a in range(n)], 'chrome'); s.prism(ring2(.082, .036, .008, 6), .001, 'chrome', (0, 0, -.0058), bevel=0); s.box((.058, .020, .0060), (-.010 * q, .002, .0020), 'chrome', turn('Y', -9 * q), .0024, 3)
        s.lathe([(.0070, 0), (.0070, .002), (.0040, .003), (.0040, .012), (.0056, .015), (.0056, .025), (.0040, .028), (0, .0285)], 'satinp', (q * .735, .812, -.520), (0, 1, 0), 22)
        with at(.250, .400): s.lathe([(.062, 0), (.062, .004), (.058, .0065), (.054, .0065), (.052, .003), (.030, .0055), (0, .0065)], 'satinp', d=(0, 0, 1), seg=48); [s.lathe([(r, .0040), (r + .0014, .0062), (r + .0028, .0040)], 'satinp', d=(0, 0, 1), seg=44) for r in (.016, .024, .032, .040, .047)]
# ---- overhead
Y0 = lambda z: np.interp(z, [-1.05, -1.0, -.9, -.6, -.3, -.1, -.05, 0, .05], [1.139, 1.153, 1.175, 1.212, 1.206, 1.191, 1.187, 1.174, 1.150]); DX = lambda x: np.interp(np.abs(x), [0, .3, .45, .55, .60, .64], [0, .006, .015, .024, .038, .062]); ZF = lambda x: np.interp(np.abs(x), [0, .3, .45, .55, .60], [.012, -.028, -.080, -.150, -.205])
def overhead(s):
    U, W = 36, 36; f = lambda u, v: (lambda x: (lambda z: (x, float(np.mean([Y0(z + d) for d in (-.05, -.025, 0, .025, .05)]) - np.mean([DX(x + d) for d in (-.03, 0, .03)])) - .020 - .019 * float(step(.80, .985, v)), z))(ZF(x) * v + (1 - v) * -1.0))((u - .5) * 1.216)
    P = np.array([[f(i / U, j / W) for j in range(W + 1)] for i in range(U + 1)], float); g1 = np.gradient(P, axis=0); g2 = np.gradient(P, axis=1); N = np.cross(g1, g2); N *= np.sign(-N[..., 1:2]); N /= np.linalg.norm(N, axis=-1, keepdims=True); i, j = np.meshgrid(np.arange(U), np.arange(W), indexing='ij'); q = np.stack([(i, j), (i + 1, j), (i + 1, j + 1), (i, j), (i + 1, j + 1), (i, j + 1)], 0).reshape(6, 2, -1).transpose(2, 0, 1).reshape(-1, 2); p, n = P[q[:, 0], q[:, 1]], N[q[:, 0], q[:, 1]]; t = p.reshape(-1, 3, 3); w = np.einsum('ij,ij->i', np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), n[::3]) < 0; k = np.arange(len(p)).reshape(-1, 3); k[w] = k[w][:, ::-1]; k = k.reshape(-1); s.soup(p[k], n[k], 'roofcloth')
    head = [(x, float(Y0(ZF(x)) - DX(x)) - .036, float(ZF(x)) - .006) for x in np.linspace(-.585, .585, 25)]; s.tube(head, .0135, 'trimpad', 12, 2)
    for q in (1, -1):
        A_ = [(.5500, 1.138, -.150), (.5850, 1.138, -.200), (.6000, 1.146, -.280), (.6010, 1.151, -.450), (.5985, 1.146, -.640), (.590, 1.128, -.830), (.570, 1.098, -.985)]; C = [(q * x, y, z) for x, y, z in A_]
        w = lambda p: rope(p, C, [.0100, .0135, .0150, .0145, .0145, .0145, .014])[0]; weave(s, w, (min(q * .54, q * .76), .82, -1.01), (max(q * .54, q * .76), 1.18, .26), 'trimpad', 2400, step_=.0044)
        # a visor, folded up: a pad with a seam round it, on a bright rod
        V_ = np.array([q * .305, 1.139, -.108]); R = turn('Z', q * -2.6) @ turn('X', -10); b = lambda p: box(p, V_, (.165, .0068, .060), .0066, R) - .0018 * step(0, -.02, frame((p - A(V_)) @ A(R[:, 0]), (p - A(V_)) @ A(R[:, 2]), .160, .055, .02)); weave(s, b, V_ - (.18, .05, .08), V_ + (.18, .05, .08), 'trimpad', 1100, step_=.0030)
        with s.at(V_, R): s.rod((-.172, .0015, .052), (.172, .0015, .052), .0036, 'chrome', 12); C2 = [(x, -.0066, z) for x, z in ring2(.312, .102, .016, 5)]; s.tube(C2 + C2[:1], .0008, 'trimpad', 5, 1, False); s.box((.016, .020, .012), (q * .176, .010, .052), 'trimpad', bevel=.004)
    # the lamp in the middle of the roof
    with s.at((0, 1.1905, -.40), turn('X', 0)): s.box((.112, .014, .052), (0, -.004, 0), 'satinp', bevel=.006, seg=3); s.box((.094, .012, .036), (0, -.0085, 0), 'lampwhite', bevel=.005, seg=3)
def mirror(car):
    """The mirror on its stem: a piece of its own, so that a film camera can have it out of the way."""
    s = Cab(car, 'mirrorIn')
    c, R = np.array([0, .972, -.078]), FACING(3, 23); m = lambda p: slab(poly((p - A(c)) @ A(R[:, 0]), (p - A(c)) @ A(R[:, 1]), [tuple(v) for v in ring2(.196, .050, .020, 6)]) , (p - A(c)) @ A(R[:, 2]) + .008, .011, .0070); weave(s, m, c - (.12, .05, .06), c + (.12, .05, .06), 'moulded', 1400, 'mirrorIn', step_=.0022)
    with s.at(c, R): o = ring2(.192, .0465, .0185, 8); s.prism(o, .0012, 'mirrorg', (0, 0, .0030), bevel=.0004, seg=1); s.tube([(x, y, .0032) for x, y in o + o[:1]], .0010, 'chrome', 6, 1, False)
    h = np.array([0, float(Y0(ZF(0.))) - .0475, float(ZF(0.)) - .006]) # it is screwed to the header
    b = c - R[:, 2] * .017; s.lathe([(.0105, -.006), (.0110, .004), (.0080, .010), (0, .011)], 'chrome', b, unit(-R[:, 2]), 24); s.tube([b - R[:, 2] * .004, b + (0, .012, .030), b + (0, .060, .058), h - (0, .010, 0)], .0050, 'chrome', 12, 6); s.lathe([(.020, -.004), (.020, .003), (.014, .008), (.007, .011)], 'chrome', h, (0, -1, 0), 34)
# ---- floor and pedals
def pile(p):
    x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; f = slab(poly(z, y, [(-.62, .180), (.40, .180), (.545, .380), (.60, .380), (.56, .15), (-.62, .15)]) - .021, x - .457, .276, .010); return f - .0016 * np.sin(x * 61 + 3 * np.sin(z * 9)) * np.sin(z * 47 + x * 13)
def mat(p): # a rubber mat with ribs across it
    x, y, z = np.abs(p[..., 0]) - .452, p[..., 1], p[..., 2]; return slab(frame(x, z - .150, .190, .205, .03), y - .1965, .0030, .0015)
def floor(s):
    weave(s, pile, (-.74, .13, -.64), (.74, .42, .62), 'pile', 3000, step_=.0056, keep=lambda c: (c[:, 1] > .170)); weave(s, mat, (-.67, .185, -.07), (.67, .206, .37), 'rubbermat', 900, step_=.0026, keep=lambda c: c[:, 1] > .1945)
    deck = lambda p: box(p, (0, .378, -1.225), (.47, .014, .500), .012); weave(s, deck, (-.52, .34, -1.76), (.52, .42, -.70), 'pile', 900, step_=.007)
    for q in (1, -1): t = lambda p: join(cone(p, (q * .655, .36, -1.120), (q * .625, .660, -1.120), .200, .150, .030), cone(p, (q * .625, .64, -1.12), (q * .625, .676, -1.12), .060, .055, .010), .02); weave(s, t, (q * .655 - .23, .34, -1.36), (q * .655 + .23, .70, -.88), 'quilt', 2200, step_=.0060); s.lathe([(.030, 0), (.030, .004), (.022, .010), (0, .012)], 'satinp', (q * .625, .675, -1.12), (0, 1, 0), 30)
    wall = lambda p: box(p, (0, .285, -.722), (.70, .105, .010), .009); weave(s, wall, (-.73, .16, -.75), (.73, .41, -.69), 'quilt', 900, step_=.006)
    for x, w, h, y in ((-.380, .062, .052, .292), (-.483, .066, .052, .292)): # clutch and brake hang from above
        s.box((w, h, .008), (x, y, .418), 'satinp', turn('X', -22), .002)
        with s.at((x, y, .418) , turn('X', -22)): s.box((w + .006, h + .006, .008), (0, 0, -.006), 'rubberp', bevel=.0030); [s.box((w - .010, .0034, .0040), (0, v, -.0110), 'rubberp', bevel=.0012, seg=1) for v in np.linspace(-h / 2 + .006, h / 2 - .006, 6)]
        s.tube([(x, y + .012, .424), (x + .004, y + .085, .462), (x + .006, y + .170, .500), (x + .006, y + .215, .515)], .0068, 'enamel', 10, 5)
    with s.at((-.590, .270, .405), turn('X', -36)): s.box((.056, .150, .008), (0, 0, 0), 'satinp', bevel=.002); s.box((.054, .146, .008), (0, 0, -.0055), 'rubberp', bevel=.0030); [s.box((.046, .0032, .0040), (0, v, -.0105), 'rubberp', bevel=.0012, seg=1) for v in np.linspace(-.064, .064, 13)]
    for q in (1, -1): # what closes the sides below the doors, ahead of them and behind them
        s.box((.020, .110, 1.22), (q * .7420, .222, -.030), 'vinyl', bevel=.008, seg=3); s.box((.030, .640, .150), (q * .7460, .490, -.690), 'vinyl', bevel=.012, seg=3); s.box((.022, .500, .200), (q * .7370, .470, .470), 'vinyl', bevel=.008, seg=3)
    for q in (1, -1): # belts: hanging from the pillar, and the buckles by the tunnel
        ribbon(s, [(q * .652, 1.000, -.700), (q * .655, .80, -.708), (q * .668, .55, -.700), (q * .690, .30, -.690), (q * .700, .215, -.680)], [(-q, 0, .35)] * 5, .046, 'strap'); s.prism(ring2(.060, .058, .012, 6), .0030, 'chrome', (q * .660, .700, -.706), FACING(0, 70 * q), .0010); s.box((.050, .016, .016), (q * .654, 1.006, -.702), 'satinp', FACING(0, 70 * q), .004)
        s.tube([(q * .150, .245, -.500), (q * .146, .300, -.480), (q * .143, .345, -.462)], .0046, 'satinp', 10, 5)
        with s.at((q * .142, .372, -.452), turn('X', -20)): s.box((.022, .062, .040), (0, 0, 0), 'satinp', bevel=.005, seg=3); s.box((.012, .010, .018), (0, .029, 0), 'red', bevel=.002)
def ribbon(s, pts, outs, w, m, t=.0011, n=6):
    """Webbing laid along points; outs: the way its face looks at each. Woven edges stand a little proud."""
    C = spline(pts, n); O = spline(outs, n); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); S = np.cross(T, O); S /= np.linalg.norm(S, axis=1, keepdims=True); O = np.cross(S, T); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; prof = [(-1, -t), (-1, t * .7), (-.94, t * 1.25), (-.88, t), (0, t), (.88, t), (.94, t * 1.25), (1, t * .7), (1, -t)]; P, N, U = [], [], []
    for i in range(len(C) - 1):
        for j in range(len(prof) - 1):
            (a, b), (c, d) = prof[j], prof[j + 1]; q = [C[k] + S[k] * e * w / 2 + O[k] * f for k, e, f in ((i, a, b), (i, c, d), (i + 1, c, d), (i + 1, a, b))]; nn = np.cross(q[1] - q[0], q[3] - q[0]); nn = nn if nn @ (O[i] * (b + d) + S[i] * (a + c) * .3) > 0 else -nn; r = [0, 1, 2, 0, 2, 3] if nn @ np.cross(q[1] - q[0], q[2] - q[0]) > 0 else [0, 2, 1, 0, 3, 2]; uv = [((e + 1) / 2 * w, L[k]) for k, e in ((i, a), (i, c), (i + 1, c), (i + 1, a))]; P += [q[k] for k in r]; N += [unit(nn)] * 6; U += [uv[k] for k in r]
    s.soup(np.array(P), np.array(N), m, np.array(U))
def cabin(car, only=None):
    s = Cab(car); jobs = dict(dash=dashboard, stack=stack, steer=steering, wheel=wheel, middle=middle, seats=seats, doors=doors, overhead=overhead, floor=floor); [f(s) for k, f in jobs.items() if not only or k in only]
    return dict(needles=[{'p': (c + FACING(UP) @ np.array([0, 0, 0.])).round(4).tolist(), 'a': (FACING(UP) @ np.array([0, 0, 1.])).round(4).tolist()} for c in DIAL], pivot=WHEEL.tolist(), axis=WAY.tolist())
