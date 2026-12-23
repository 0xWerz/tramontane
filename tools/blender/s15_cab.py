"""The inside of the S15: a stripped shell painted grey, a welded cage, a flocked dash, and what a professional drift car carries. Right-hand drive. Metres, game axes: x to the car's left, y up, z forwards."""
import math
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from shop import Shop, turn, orient, unit; from cab_delta import soft, slab; PI = math.pi
X = -.365; ME = turn('Y', 180); sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1., max(0., (x - a) / (b - a)))) if a < b else 1 - (lambda t: t * t * (3 - 2 * t))(min(1., max(0., (x - b) / (a - b))))
FACING = lambda up=0, yaw=0: turn('Y', 180 + yaw) @ turn('X', -up)   # a panel's own axes: right, up and towards the driver
def picture(s, w, h, m, box=(0, 0, 1, 1), z=0.):
    """A flat print, w by h, with its corner of the sheet: box = left, top, right, bottom."""
    a, b, c, d = box; q = [(-w / 2, -h / 2, z, a, d), (w / 2, -h / 2, z, c, d), (w / 2, h / 2, z, c, b), (-w / 2, h / 2, z, a, b)]; k = [0, 1, 2, 0, 2, 3]; s.soup(np.array([q[i][:3] for i in k], float), np.tile([0, 0, 1.], (6, 1)), m, np.array([q[i][3:] for i in k], float))
def ribbon(s, pts, outs, w, m, t=.0011, n=5, wide=None):
    """Webbing laid along points; outs: the way its face looks at each. Woven edges stand a little proud."""
    from kit import spline
    C = spline(pts, n); O = spline(outs, n); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); S = np.cross(T, O); S /= np.linalg.norm(S, axis=1, keepdims=True); O = np.cross(S, T); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; prof = [(-1, -t), (-1, t * .7), (-.94, t * 1.25), (-.88, t), (0, t), (.88, t), (.94, t * 1.25), (1, t * .7), (1, -t)]; P, N, U = [], [], []
    for i in range(len(C) - 1):
        for j in range(len(prof) - 1):
            (a, b), (c, d) = prof[j], prof[j + 1]; q = [C[k] + S[k] * e * w / 2 + O[k] * f for k, e, f in ((i, a, b), (i, c, d), (i + 1, c, d), (i + 1, a, b))]; nn = np.cross(q[1] - q[0], q[3] - q[0]); nn = nn if nn @ (O[i] * (b + d) + S[i] * (a + c) * .3) > 0 else -nn; r = [0, 1, 2, 0, 2, 3] if nn @ np.cross(q[1] - q[0], q[2] - q[0]) > 0 else [0, 2, 1, 0, 3, 2]; uv = [((e + 1) / 2 * w, L[k]) for k, e in ((i, a), (i, c), (i + 1, c), (i + 1, a))]; P += [q[k] for k in r]; N += [unit(nn)] * 6; U += [uv[k] for k in r]
    s.soup(np.array(P), np.array(N), m, np.array(U)); return C, O, T
def weld(s, at, d, r, m='cagep'): # the bead where one tube meets another: a smooth fillet, as a good welder leaves it
    A = orient(d); q = np.array(at, float); s.tube([q + A @ np.array([math.cos(a) * r, 0, math.sin(a) * r]) for a in np.linspace(0, 2 * PI, 33)], .0038, m, 8, 1, False)
def cage(s, R=.0200, m='cagep'):
    """45 mm main tubes, 38 mm braces, seamless steel; every joint welded, the corners stiffened with folded plates."""
    r2 = .0175
    for x in (1, -1):
        g = lambda *p: np.array([p[0] * x, p[1], p[2]]); side = [g(.690, .235, .650), g(.704, .45, .655), g(.700, .66, .640), g(.690, .735, .612), g(.660, .812, .520), g(.622, .905, .380), g(.580, 1.000, .205), g(.548, 1.066, .085), g(.522, 1.100, .015), g(.512, 1.112, -.05), g(.505, 1.116, -.20), g(.500, 1.113, -.44), g(.500, 1.111, -.490)]; s.tube(side, R, m, 16, 5)
        s.tube([g(.700, .515, .645), g(.735, .485, .40), g(.738, .440, -.10), g(.690, .405, -.46), g(.668, .400, -.518)], r2, m, 14, 5); s.tube([g(.695, .330, .650), g(.730, .315, .40), g(.733, .300, -.10), g(.690, .285, -.46), g(.664, .280, -.522)], r2, m, 14, 5); s.rod(g(.736, .492, .30), g(.735, .303, .02), r2 * .92, m, 14); s.rod(g(.736, .312, .30), g(.736, .450, .02), r2 * .92, m, 14)
        s.tube([g(.500, 1.108, -.505), g(.498, 1.03, -.70), g(.490, .80, -1.10), g(.485, .640, -1.36)], R * .94, m, 14, 4); s.rod(g(.664, .285, -.53), g(.500, .60, -1.20), r2, m, 14)
        for p, d in ((g(.690, .212, .650), 1), (g(.660, .212, -.528), 1)): # feet: plates bolted through the floor
            s.box((.100, .005, .110), p, m, bevel=.0015); [s.bolt(p + np.array([a * .036, .0025, b * .041]), a=.013, m='zinc') for a in (1, -1) for b in (1, -1)]; weld(s, p + (0, .006, 0), (0, 1, 0), R + .001)
        s.box((.085, .005, .100), g(.485, .632, -1.37), m, turn('X', 35), .0015)
        for p, d, r in ((g(.700, .515, .645), g(.12, -.1, -.95), r2), (g(.695, .330, .650), g(.12, -.05, -.95), r2), (g(.668, .400, -.518), g(.1, .03, 1), r2), (g(.664, .280, -.522), g(.1, .03, 1), r2), (g(.500, 1.111, -.488), g(0, 0, 1), R), (g(.500, 1.105, -.512), g(0, -.35, -.9), R * .94)): u = unit(d); weld(s, p + u * R * 1.0, u, r + .0012, m)
        # folded gussets with a pressed hole: windscreen corner, hoop corner, door bars
        for a, b, c in ((g(.560, 1.042, .128), g(.516, 1.108, -.06), g(.470, 1.112, .030)), (g(.500, 1.112, -.36), g(.598, .985, -.500), g(.505, 1.09, -.49)), (g(.7, .60, .642), g(.733, .487, .42), g(.704, .52, .63))):
            n = unit(np.cross(b - a, c - a)); mid = (a + b + c) / 3; F = np.stack([unit(b - a), np.cross(n, unit(b - a)), n], 1); tri = [tuple((F.T @ (q - mid))[:2]) for q in (a, b, c)]; s.prism(soft(tri, .010), .0028, m, mid, F, bevel=.0008); s.lathe([(.010, -.0024), (.0165, -.0018), (.0175, .0022), (.0165, .0034), (.0125, .0030), (.010, -.0024)], m, mid, n, 22)
    s.tube([(-.660, .215, -.528), (-.668, .45, -.522), (-.664, .70, -.514), (-.638, .85, -.506), (-.585, 1.005, -.498), (-.535, 1.085, -.494), (-.455, 1.121, -.490), (-.30, 1.130, -.488), (0, 1.133, -.487), (.30, 1.130, -.488), (.455, 1.121, -.490), (.535, 1.085, -.494), (.585, 1.005, -.498), (.638, .85, -.506), (.664, .70, -.514), (.668, .45, -.522), (.660, .215, -.528)], R * 1.08, m, 18, 5)
    s.tube([(-.512, 1.108, -.005), (-.42, 1.121, .010), (0, 1.128, .018), (.42, 1.121, .010), (.512, 1.108, -.005)], R, m, 16, 5); s.rod((-.664, .700, -.514), (.664, .700, -.514), R * .95, m, 16); s.rod((-.700, .600, .585), (.700, .600, .585), R * .95, m, 16); s.rod((.560, 1.045, -.500), (-.655, .285, -.526), r2, m, 14)
    s.rod((-.470, 1.118, -.01), (.460, 1.122, -.470), r2, m, 14); s.rod((.470, 1.118, -.01), (-.460, 1.122, -.470), r2, m, 14); s.rod((.488, .80, -1.10), (-.488, .80, -1.10), r2, m, 14); s.rod((.496, 1.04, -.68), (-.486, .66, -1.33), r2, m, 14)
    for p, d, r in (((-.664, .700, -.514), (1, 0, 0), .0195), ((.664, .700, -.514), (-1, 0, 0), .0195), ((-.512, 1.108, -.005), (1, .1, 0), R), ((.512, 1.108, -.005), (-1, .1, 0), R), ((.560, 1.045, -.500), (-.85, -.52, 0), r2), ((-.47, 1.118, -.01), (.9, 0, -.45), r2), ((.47, 1.118, -.01), (-.9, 0, -.45), r2)): u = unit(d); weld(s, np.array(p) + u * R, u, r + .0012, m)
    # padding where a helmet could touch it: foam sleeves with a sewn seam and straps
    for x in (1, -1):
        for a in ([(x * .655, .822, .505), (x * .622, .905, .380), (x * .580, 1.000, .205), (x * .553, 1.056, .105)], [(x * .508, 1.114, -.10), (x * .505, 1.115, -.22), (x * .501, 1.113, -.42)]):
            C, T = s.tube(a, R + .0115, 'flock', 18, 5); s.tube([q + np.array([-x * (R + .0112) * .7, -(R + .0112) * .7, 0]) for q in C[::3]], .0011, 'accent', 5, 2)
            for i in (3, len(C) // 2, -4): s.lathe([(R + .0117, -.009), (R + .0126, -.008), (R + .0126, .008), (R + .0117, .009)], 'black', C[i], T[i], 20)
def dash(s):
    """The factory shape with everything soft taken out, sprayed with short fibres so that nothing shines into the windscreen."""
    prof = [(.80, .733), (.70, .744), (.58, .757), (.47, .766), (.415, .764), (.388, .750), (.379, .728), (.384, .704), (.398, .690), (.404, .676), (.410, .60), (.418, .528), (.436, .500), (.480, .486), (.60, .480)]; n = len(prof) - 1; from kit import spline; Q = spline(prof, 5); hood = lambda x: sm(-.172, -.118, x - X) * sm(.172, .118, x - X)
    def f(u, v):
        x = -.705 + 1.41 * u; k = v * (len(Q) - 1); i = min(int(k), len(Q) - 2); z, y = Q[i] + (Q[i + 1] - Q[i]) * (k - i); e = abs(x) / .705; far = sm(.50, .80, z); z -= .125 * e * e * far; h = hood(x); lip = math.exp(-((z - .40) / .085) ** 2) * (y > .69)
        y += h * .018 * lip; z -= h * .004 * lip * (y > .715); z += h * .062 * (1 if y < .715 else 0) * sm(.60, .655, y); z -= .030 * e ** 5 * (1 - far); y -= .012 * e ** 4; return (x, y, z)
    s.sheet(f, 150, len(Q) - 1, 'flock', 44)
    s.box((1.16, .004, .016), (0, .7405, .742), 'black', turn('X', 6), .001); [s.box((.0035, .006, .015), (-.56 + i * .028, .7415, .742), 'soot', turn('X', 6), 0) for i in range(41)] # the slot that clears the windscreen
    def vent(x, y, w, h, yaw=0):
        with s.at((x, y, .4035), FACING(3, yaw)):
            o, q = slab(w, h, .010), slab(w - .010, h - .010, .006); k = len(o); s.mesh([(a, b, d) for ring, d in ((o, -.002), (o, .0045), (q, .0055), (q, -.022)) for a, b in ring], [(j * k + i, j * k + (i + 1) % k, (j + 1) * k + (i + 1) % k, (j + 1) * k + i) for j in range(3) for i in range(k)], 'black'); s.box((w - .010, h - .010, .002), (0, 0, -.006), 'soot', bevel=0); [s.box((w - .012, .0015, .012), (0, -h / 2 + .012 + j * .0095, .001), 'trim', turn('X', 20), .0005, 1) for j in range(int((h - .012) / .0095))]; [s.box((.0014, h - .012, .010), (a, 0, -.003), 'black', bevel=0) for a in np.linspace(-w / 2 + .02, w / 2 - .02, 4)]; s.box((.012, .005, .012), (0, 0, .006), 'accent', bevel=.0015)
    vent(.062, .640, .108, .058, -8); vent(-.062, .640, .108, .058, 8); vent(.600, .646, .092, .060); vent(-.612, .646, .080, .060)
    # carbon in front of the passenger, where the airbag was: screwed on, with the car's build plate
    with s.at((.345, .640, .4000), FACING(3)):
        s.prism(slab(.360, .098, .012), .004, 'weave', (0, 0, .001), bevel=.0012); [s.bolt((a * .165, b * .036, .003), (0, 0, 1), .0065, 'alloyb', head=.4) for a in (1, 0, -1) for b in (1, -1)]; s.box((.074, .036, .0012), (.080, 0, .0036), 'alloy', bevel=.0004); picture(s, .072, .034, 'label', (0, .75, .5, 1), .0045)
def screens(s):
    # the display behind the wheel: a black machined case, its glass, and a row of shift lights over it
    for a in (-.05, .05): s.tube([(X + a, .650, .335), (X + a, .672, .352), (X + a, .700, .358)], .0055, 'alloyb', 10, 4) # it stands on the column, clear of the dash, where the rim of the wheel does not hide it
    with s.at((X, .7330, .338), FACING(17)):
        s.prism(slab(.196, .108, .010), .026, 'alloyb', (0, 0, -.013), bevel=.0025); picture(s, .178, .0945, 'screen', z=.0006); [s.bolt((a * .0915, b * .0475, -.0005), (0, 0, 1), .0052, 'zinc', head=.35, washer=False) for a in (1, -1) for b in (1, -1)]; s.box((.150, .015, .012), (0, .0625, -.008), 'alloyb', bevel=.003)
        for i in range(10): s.lathe([(.0046, 0), (.0046, .0018), (.0036, .0030), (0, .0034)], 'shift', (-.0635 + i * .0141, .0625, -.0022), (0, 0, 1), 14)
        pass
    # the rev counter on top of the dash, big enough to read from the corner of an eye: 95 mm, with its own lamp
    c = np.array([-.182, .826, .470]); F = FACING(8, -15)
    with s.at(c, F):
        r = .0475; s.lathe([(.030, -.052), (.044, -.046), (.0505, -.034), (.0515, .004), (.0500, .0062), (.0486, .0062), (.0480, .0040), (.0478, -.0044)], 'alloyb', d=(0, 0, 1), seg=56); a = np.arange(49) / 48 * 2 * PI; P, U = [], []
        for k in range(48):
            for q, e in ((0, 0), (math.cos(a[k]), math.sin(a[k])), (math.cos(a[k + 1]), math.sin(a[k + 1]))): P.append((q * r, e * r, -.0040)); U.append((.625 + q * .125, .25 - e * .25))
        s.soup(np.array(P), np.tile([0, 0, 1.], (144, 1)), 'dial', np.array(U)); s.lathe([(.0072, 0), (.0072, .0070), (.0058, .0084), (0, .0088)], 'black', (0, 0, -.004), (0, 0, 1), 24); s.lathe([(.013, -.030), (.0145, -.026), (.0145, .006), (.0125, .0085)], 'alloyb', (.058, .034, -.004), (0, 0, 1), 26); s.lathe([(.0125, .0060), (.0095, .0090), (0, .0102)], 'amber', (.058, .034, -.004), (0, 0, 1), 22)
        s.tube([(.040, .030, -.020), (.052, .034, -.020)], .004, 'alloyb', 8, 1)
    s.tube([c + (0, -.045, .030), (-.182, .775, .505), (-.182, .752, .515)], .0095, 'alloyb', 12, 4); s.lathe([(.024, 0), (.024, .003), (.012, .007), (.0095, .012)], 'alloyb', (-.182, .755, .513), (0, 1, 0), 26)
    n = Shop(s.car, 'needle0'); t = 216 * PI / 180
    with n.at(c, F): n.prism([(math.cos(t) * u - math.sin(t) * v, math.sin(t) * u + math.cos(t) * v) for u, v in ((-.012, -.0016), (.038, -.0006), (.038, .0006), (-.012, .0016))], .0014, 'needle', (0, 0, .0012), bevel=.0003, seg=1)
    return dict(p=(c + F @ np.array([0, 0, 0])).round(4).tolist(), a=(F @ np.array([0, 0, 1.])).round(4).tolist())
def console(s):
    # the tunnel, and what stands on it
    with s.at((-.012, .548, .3955), FACING(12, 10)): # switches: a carbon plate engraved with their names; two sit under red guards, one starts the engine
        s.prism(slab(.226, .118, .010), .0035, 'weave', bevel=.001); picture(s, .216, .108, 'label', (0, 0, 1, .5), .0021); [s.bolt((a * .106, b * .052, .0016), (0, 0, 1), .0055, 'alloyb', head=.4, washer=False) for a in (1, -1) for b in (1, -1)]
        for i in range(6):
            x = -.0875 + i * .035; s.lathe([(.0078, 0), (.0078, .0014), (.0062, .0018), (.0060, .0055), (.0045, .0060)], 'zinc', (x, .022, .002), (0, 0, 1), 6 if i % 2 else 18); d = unit((0, .42 if i in (0, 1, 3) else -.42, 1)); s.lathe([(.0021, 0), (.0024, .008), (.0034, .0165), (.0030, .0186), (0, .0192)], 'chrome', (x, .022, .007), d, 14)
            if i in (0, 5): s.prism([(-.0085, 0), (.0085, 0), (.0085, .030), (.0060, .036), (-.0060, .036), (-.0085, .030)], .0125, 'red', (x, .012 if i else .004, .0155), turn('X', -18), .0022)
        for i in range(4): x = -.0875 + i * .035; s.lathe([(.0105, 0), (.0105, .003), (.0090, .0045), (.0086, .0135), (.0074, .0150), (0, .0150)], 'alloyb', (x, -.029, .002), (0, 0, 1), 26); s.box((.0012, .0075, .0008), (x, -.026, .0172), 'white', turn('Z', -40 + i * 35), 0)
        s.lathe([(.0150, 0), (.0150, .0030), (.0132, .0048), (.0126, .0048), (.0122, .0030)], 'chrome', (.066, -.029, .002), (0, 0, 1), 36); s.lathe([(.0122, .0024), (.0118, .0044), (0, .0050)], 'red', (.066, -.029, .002), (0, 0, 1), 32)
        for i in range(6): s.lathe([(.0021, 0), (.0021, .0012), (0, .0020)], 'ledgreen' if i in (0, 1, 3) else 'ledred', (-.0875 + i * .035, .042, .002), (0, 0, 1), 10)
    # sequential shifter: a tower of bent plate, its fulcrum, the rod to the gearbox, a tall lever that falls to the hand
    o = np.array([.012, .392, .120]); s.box((.105, .006, .200), o, 'alloyb', bevel=.0015); [s.bolt(o + (a * .042, .003, b * .088), a=.010, m='zinc') for a in (1, -1) for b in (1, 0, -1)]
    for x in (-.026, .026): s.prism([(-.062, 0), (.062, 0), (.050, .030), (.026, .092), (-.014, .092), (-.050, .030)], .004, 'alloyb', o + (x, .003, .005), turn('Y', 90), .001); s.lathe([(.013, 0), (.013, .004), (.008, .007), (0, .007)], 'zinc', o + (x * 1.08, .078, .0), (x, 0, 0), 20)
    s.rod(o + (-.034, .078, 0), o + (.034, .078, 0), .006, 'zinc'); s.rod(o + (0, .022, .012), o + (0, .042, .230), .0065, 'zinc', 14); s.lathe([(.011, -.012), (.0125, -.006), (.0125, .006), (.011, .012)], 'zinc', o + (0, .024, .030), (0, .1, 1), 18); s.spring(o + (.014, .030, -.050), o + (.014, .066, .004), .0075, .0013, 9, 'spring')
    L = [o + (0, .020, .010), o + (0, .090, -.004), o + (-.006, .160, -.020), o + (-.016, .230, -.030)]; s.tube(L, [.0085, .0085, .0072, .0066], 'alloy', 16, 5); d = unit(L[3] - L[2]); s.lathe([(.0095, -.004), (.0115, 0), (.0135, .020), (.0150, .050), (.0165, .070), (.0160, .080), (.0120, .087), (0, .089)], 'accent', L[3], d, 32); [s.lathe([(.0129 + .0006 * k, .020 + k * .009), (.0136 + .0006 * k, .0215 + k * .009), (.0131 + .0006 * k, .023 + k * .009)], 'alloyb', L[3], d, 28) for k in range(4)]
    # hydraulic handbrake: a long upright lever, its cylinder lying along the tunnel, a small reservoir, braided line
    h = np.array([-.082, .392, .060]); s.box((.060, .006, .210), h + (0, 0, .015), 'alloyb', bevel=.0015); [s.bolt(h + (a * .022, .003, b), a=.009, m='zinc') for a in (1, -1) for b in (-.078, .108)]
    for x in (-.017, .017): s.prism([(-.045, 0), (.080, 0), (.074, .022), (.020, .060), (-.014, .060), (-.034, .022)], .0045, 'accent', h + (x, .003, 0), turn('Y', 90), .0012)
    s.rod(h + (-.026, .046, 0), h + (.026, .046, 0), .0055, 'zinc'); q = [h + (0, .010, .004), h + (0, .080, -.006), h + (-.006, .200, -.022), h + (-.008, .240, -.026)]; s.tube(q, [.0095, .0095, .0085, .0082], 'alloy', 16, 5); d = unit(q[3] - q[2]); s.lathe([(.0125, -.030), (.0150, -.027), (.0152, .085), (.0160, .092), (.0130, .099), (0, .100)], 'rubber', q[3], d, 26); [s.lathe([(.0150, -.022 + k * .0085), (.0164, -.0195 + k * .0085), (.0150, -.017 + k * .0085)], 'rubber', q[3], d, 22) for k in range(12)]
    m = h + (0, .026, .040); s.rod(m, m + (0, .004, .020), .0045, 'zinc'); s.lathe([(.008, 0), (.0135, .004), (.0135, .012), (.0115, .015), (.0115, .070), (.0135, .073), (.0135, .080), (.007, .084), (.007, .096)], 'cast', m + (0, .003, .018), (0, .05, 1), 24); s.lathe([(.009, 0), (.015, .010), (.016, .012), (.016, .042), (.0165, .043), (.0165, .052), (.013, .055), (0, .055)], 'bottle', m + (0, .013, .058), (0, 1, 0), 24); s.tube([m + (0, .007, .113), m + (.006, .010, .160), m + (.040, -.005, .250), m + (.060, -.05, .34)], .0042, 'mesh', 10, 7); s.tube([m + (0, .007, .113), m + (-.012, .004, .130), m + (-.024, -.018, .06), m + (-.028, -.022, -.20), m + (-.02, -.024, -.50)], .0042, 'mesh', 10, 7)
def floor(s):
    ribs = [-.58, -.50, -.42, -.34, -.26, -.18]; tun = lambda z: .388 - .030 * sm(.30, -.70, z) + .02 * sm(.5, .7, z)
    def f(u, v):
        x = -.705 + 1.41 * u; z = -.800 + 1.44 * v; a = abs(x); t = sm(.185, .118, a); y = .212 + t * (tun(z) - .212) + (sum(math.exp(-((a + r) / .011) ** 2) for r in ribs) * .007 * sm(-.72, -.66, z) * sm(.40, .34, z) if a > .2 else 0); y += .075 * sm(.46, .64, z) * (1 - t); y += .055 * math.exp(-((z + .52) / .022) ** 2) * (1 - t) * sm(.2, .24, a); return (x, y, z)
    s.sheet(lambda u, v: f(1 - u, v), 150, 90, 'cagep', 40)
    def fire(u, v): x = -.705 + 1.41 * u; y = .275 + .47 * v; t = sm(.185, .118, abs(x)) * sm(.44, .36, y); return (x, y, .640 + .150 * sm(.28, .52, y) - .05 * t + .005 * sum(math.exp(-((x - c) / .010) ** 2) for c in (-.60, -.2, .2, .3, .4, .5, .6)) * sm(.45, .5, y))
    s.sheet(fire, 110, 40, 'cagep', 34)
    for x in (1, -1): s.box((.075, .200, 1.34), (x * .738, .305, -.03), 'cagep', bevel=.010, seg=3); s.box((.012, .020, 1.30), (x * .704, .402, -.03), 'rubber', bevel=.005) # sills with their door seals
    # rear bulkhead and shelf: sheet aluminium, riveted along its edges, closing off the tank and the radiator behind
    s.box((1.35, .600, .003), (0, .510, -.800), 'galv', turn('X', 4), .0005, 1); s.box((1.30, .003, .72), (0, .812, -1.175), 'galv', turn('X', -2), .0005, 1); [s.lathe([(.0034, 0), (.0034, .0006), (.0018, .0017), (0, .0019)], 'alloy', (-.640 + i * .040, y, z), (0, 0, 1), 8) for i in range(33) for y, z in ((.225, -.777), (.795, -.818))]
    for x in (-1, 1): s.lathe([(.056, 0), (.062, .002), (.063, .006), (.054, .007), (.053, .002)], 'alloyb', (x * .30, .822, -1.12), (0, 1, 0), 36); s.tube([(x * .30, .825, -1.12), (x * .30, .87, -1.125), (x * .32, .90, -1.18), (x * .36, .90, -1.32), (x * .38, .86, -1.44)], .050, 'hose', 26, 8, wave=.055, pitch=.011) # air ducts for the radiator in the boot
    s.box((.30, .012, .22), (0, .822, -1.22), 'alloyb', bevel=.004); s.lathe([(.046, 0), (.048, .004), (.044, .014), (.036, .018), (0, .018)], 'anod', (0, .828, -1.22), (0, 1, 0), 40); [s.bolt((math.cos(a) * .078, .829, -1.22 + math.sin(a) * .078), a=.008) for a in np.arange(12) / 12 * 2 * PI] # the tank's lid
    # pedals: a floor-mounted box with its balance bar, drilled pads, three cylinders; tread plate for the heels
    s.prism(slab(.330, .300, .010), .004, 'tread_plate', (X, .2245, .360), turn('X', -90), .001); s.box((.250, .008, .120), (X + .005, .292, .600), 'alloyb', turn('X', -20), .002)
    for x, w, h, y, z in ((-.275, .058, .066, .392, .545), (-.365, .066, .066, .392, .540), (-.455, .050, .118, .380, .552)):
        a = np.array([x, .292, .598]); b = np.array([x, y - .012, z + .014]); s.prism([(-.010, 0), (.010, 0), (.007, float(np.linalg.norm(b - a))), (-.007, float(np.linalg.norm(b - a)))], .012, 'alloy', (a + (0, 0, 0)), orient(b - a), .002); R = turn('X', 24)
        with s.at((x, y, z), ME @ turn('X', -24)):
            s.prism(slab(w, h, .010), .005, 'alloy', bevel=.0014)
            for i in range(max(2, int(w / .017))):
                for j in range(int(h / .017)): s.lathe([(.0058, .0024), (.0058, .0034), (.0040, .0036), (.0036, .0026)], 'alloyb', ((i - (max(2, int(w / .017)) - 1) / 2) * .0165, (j - (int(h / .017) - 1) / 2) * .0168, 0), (0, 0, 1), 12)
    for x in (-.285, -.345, -.385): s.lathe([(.008, 0), (.013, .004), (.013, .018), (.011, .020), (.011, .085), (.007, .090)], 'cast', (x, .330, .625), (0, .28, 1), 18); s.tube([(x, .358, .716), (x, .39, .75), (x + .02, .46, .775)], .004, 'mesh', 8, 5)
    s.box((.105, .260, .004), (-.175, .345, .555), 'alloyb', turn('X', -32), .001) # where the left foot rests
def electrics(s):
    # on the passenger's side: engine computer, power module, loom, extinguisher, and the box the crew talks through
    with s.at((.360, .470, .690), FACING(18)):
        s.box((.46, .235, .004), (0, 0, -.018), 'weave', bevel=.001); s.box((.170, .125, .036), (-.110, .028, .0), 'anod', bevel=.004); [s.box((.150, .0035, .006), (-.110, -.018 + i * .0125, .019), 'anod', bevel=.001) for i in range(8)]; s.box((.120, .100, .030), (.075, .040, 0), 'alloyb', bevel=.004)
        with s.at((.075, .046, .0156)): picture(s, .10, .05, 'label', (.5, .5, 1, .75), .0002)
        for x in (-.165, -.110, -.055): s.box((.040, .020, .030), (x, -.050, .002), 'black', bevel=.003); s.tube([(x, -.060, .004), (x, -.085, .010), (x * .6, -.115, .006), (.05, -.150, .0)], .0085, 'black', 10, 6)
        for x in (.045, .105): s.box((.034, .018, .026), (x, -.022, .002), 'black', bevel=.003); s.tube([(x, -.030, .004), (x, -.070, .010), (.10, -.12, .004), (.16, -.16, -.004)], .0075, 'black', 10, 6)
        [s.box((.026, .022, .024), (.165 + .0 * i, .070 - i * .028, 0), 'black' if i % 2 else 'zinc', bevel=.002) for i in range(4)]
    s.tube([(.52, .33, .665), (.60, .36, .60), (.672, .40, .56), (.676, .415, .1), (.660, .42, -.40), (.60, .42, -.76)], .011, 'black', 12, 8); [s.clamp((x, y, z), (0, .02, -1), .0116) for x, y, z in ((.676, .4115, .3), (.673, .416, 0), (.665, .419, -.28))]
    c = np.array([.345, .292, .265]); s.lathe([(0, -.170), (.040, -.168), (.056, -.155), (.058, -.145), (.058, .105), (.054, .125), (.036, .142), (.020, .148), (.020, .160), (.026, .162), (.026, .176), (.012, .180), (.012, .200), (0, .200)], 'red', c, (1, 0, 0), 44); s.lathe([(.0584, -.060), (.0584, .060)], 'label2', c, (1, 0, 0), 44); s.lathe([(.013, 0), (.013, .010), (0, .011)], 'white', c + (.172, .020, 0), (0, 1, 0), 20); s.box((.060, .010, .012), c + (.205, .022, 0), 'zinc', turn('Z', 24), .002); s.box((.060, .008, .012), c + (.200, .008, 0), 'zinc', turn('Z', 6), .002)
    for x in (-.095, .070): s.lathe([(.0590, -.011), (.0602, -.010), (.0602, .010), (.0590, .011)], 'alloy', c + (x, 0, 0), (1, 0, 0), 40); s.box((.022, .024, .110), c + (x, -.060, 0), 'alloy', bevel=.002); s.box((.018, .010, .030), c + (x, .064, 0), 'zinc', bevel=.002)
    s.box((.31, .005, .125), c + (-.012, -.070, 0), 'alloyb', bevel=.001)
    # mirror: wide and convex, on two arms from the front bar
    P = lambda u, v: (-.200 + .400 * u, (v - .5) * .058, -.018 * (2 * u - 1) ** 2)
    with s.at((-.02, 1.055, .075), FACING(-6, 4)): s.prism(slab(.410, .066, .014), .020, 'black', (0, 0, -.018), bevel=.004); s.sheet(lambda u, v: np.array(P(u, v)) + (0, 0, .008), 30, 2, 'mirrorg')
    for x in (-.12, .08): s.rod((x, 1.072, .060), (x, 1.112, .020), .0050, 'alloyb'); s.lathe([(.0215, -.008), (.0230, -.007), (.0230, .007), (.0215, .008)], 'alloyb', (x, 1.1255, .0165), (1, 0, 0), 22)
    s.box((.040, .030, .042), (.255, 1.092, -.485), 'black', bevel=.004); s.lathe([(.011, 0), (.011, .008), (.009, .010), (0, .008)], 'gloss', (.255, 1.092, -.464), (0, 0, 1), 20); s.box((.026, .018, .030), (.255, 1.113, -.485), 'alloyb', bevel=.003) # a small camera on the cage
def column(s, cen, ax):
    f = -np.array(ax); s.lathe([(.026, .030), (.030, .034), (.030, .052), (.036, .055), (.036, .064), (.025, .066), (.025, .095), (.019, .100), (.019, .42), (0, .42)], 'alloyb', cen, f, 32); s.lathe([(.0365, .0555), (.0385, .057), (.0385, .062), (.0365, .0635)], 'anod', cen, f, 36); c = cen + f * .16; s.box((.080, .070, .012), c, 'alloyb', orient(f) @ turn('X', 90), .003); s.box((.088, .080, .130), cen + f * .235, 'black', orient(f) @ turn('X', 90), .014, 3)
    for x, m in ((1, 'black'), (-1, 'black')): q = cen + f * .185 + np.array([x * .044, .0, 0]); s.tube([q, q + (x * .045, .004, -.004), q + (x * .105, .012, -.012)], [.0055, .0050, .0065], m, 10, 4)
def helm(s, cen, ax): # what turns with the wheel, besides the wheel: the boss, the quick release, the horn, two buttons
    a = np.array(ax); s.lathe([(.034, -.030), (.036, -.026), (.036, -.006), (.030, 0)], 'alloyb', cen, a, 36); s.lathe([(.0245, -.004), (.0245, .010), (.0222, .0130), (.0210, .0130)], 'alloyb', cen, a, 36); s.lathe([(.0212, .0100), (.0208, .0124), (.012, .0150), (0, .0156)], 'accent', cen, a, 36)
def seat(car, tri):
    """Harness and mounts for one seat. tri: the seat's own triangles, to lay the webbing on. Six points: over the shoulders, round the hips, between the legs."""
    s = Shop(car); T = BVHTree.FromPolygons(tri.reshape(-1, 3).tolist(), np.arange(len(tri) * 3).reshape(-1, 3).tolist()); lo, hi = tri.reshape(-1, 3).min(0), tri.reshape(-1, 3).max(0); c = float(lo[0] + hi[0]) / 2
    def front(x, y): h = T.ray_cast(V((x, y, .30)), V((0, 0, -1))); return (np.array(h[0]), np.array(h[1])) if h[0] is not None else None
    def top(x, z): h = T.ray_cast(V((x, .62, z)), V((0, -1, 0))); return (np.array(h[0]), np.array(h[1])) if h[0] is not None else None
    out = lambda n, w: n if n @ np.array(w) > 0 else -n; hub = top(c, -.115); hub = (hub[0] if hub else np.array([c, .38, -.115])) + (0, .030, .010)
    for k in (1, -1):
        pts = [np.array([c + k * .070, .7205, -.512]), np.array([c + k * .070, .742, -.485]), np.array([c + k * .072, .768, -.435])]; outs = [np.array([0, .8, -.6]), np.array([0, .9, .4]), np.array([0, .85, .5])]
        for y in np.linspace(.745, .47, 10):
            h = front(c + k * (.074 + .01 * (y < .6)), y)
            if h is None: continue
            n = out(h[1], (0, .2, 1)); pts.append(h[0] + n * .0050); outs.append(n)
        pts += [np.array([c + k * .050, .435, -.225]), hub + (k * .026, .006, -.018)]; outs += [np.array([0, .6, .8]), np.array([0, .9, .4])]; pts = np.array(pts); q = np.stack([np.convolve(np.pad(pts[:, i], 1, 'edge'), [.25, .5, .25], 'valid') for i in range(3)], 1); q[0], q[-1] = pts[0], pts[-1]; O = np.array([unit(o) for o in outs]); O = np.stack([np.convolve(np.pad(O[:, i], 1, 'edge'), [.25, .5, .25], 'valid') for i in range(3)], 1)
        ribbon(s, q, O, .050, 'harness'); a, b = 4, 9; ribbon(s, q[a:b] + O[a:b] * .0050, O[a:b], .066, 'flock', .0040); s.lathe([(.0205, -.026), (.0220, -.026), (.0220, .026), (.0205, .026)], 'harness', (c + k * .070, .700, -.514), (1, 0, 0), 24)
        j = 10; A = orient(O[j]); s.box((.062, .005, .034), q[j] + O[j] * .004, 'alloyb', A, .0015) # the adjuster
        side = [np.array([c + k * .285, .235, -.330]), np.array([c + k * .262, .33, -.30]), np.array([c + k * .205, .425, -.235]), np.array([c + k * .12, .405, -.160]), hub + (k * .034, .002, -.004)]; so = [np.array([k, .1, 0.]), np.array([k * .9, .4, .2]), np.array([k * .3, .9, .3]), np.array([0, .95, .3]), np.array([0, .95, .3])]; ribbon(s, np.array(side), np.array(so), .050, 'harness'); s.lathe([(.006, 0), (.0135, .001), (.0135, .009), (.006, .010)], 'zinc', side[0] + (0, -.012, 0), (k, 0, 0), 16)
        leg = [hub + (k * .012, -.004, .020), np.array([c + k * .030, hub[1] - .012, -.055]), np.array([c + k * .036, hub[1] - .020, .020])]; ribbon(s, np.array(leg), np.array([[0, .95, .3]] * 3, float), .044, 'harness')
    s.lathe([(0, -.004), (.031, -.004), (.034, -.001), (.034, .007), (.031, .010), (.024, .0115), (.020, .0115)], 'alloyb', hub, (0, .93, .36), 40); s.lathe([(.020, .0105), (.019, .0155), (.012, .0170), (0, .0174)], 'accent', hub, (0, .93, .36), 32); [s.box((.026, .003, .006), hub + orient((0, .93, .36)) @ np.array([math.cos(a) * .010, .0185, math.sin(a) * .010]), 'alloyb', orient((0, .93, .36)) @ turn('Y', -a * 57.3), .001) for a in (0, 2 * PI / 3, 4 * PI / 3)]
    for k in (1, -1): # side plates and rails
        x = c + k * .222; s.prism([(-.225, 0), (.225, 0), (.225, .026), (.150, .075), (.080, .078), (.050, .040), (-.050, .040), (-.080, .078), (-.150, .080), (-.225, .030)], .0045, 'alloyb', (x, .238, -.220), turn('Y', 90), .001); s.box((.030, .018, .50), (x, .232, -.220), 'zinc', bevel=.003); [s.bolt((x + k * .003, .300, -.220 + z), (k, 0, 0), .012, 'zinc') for z in (-.115, .115)]; [s.bolt((x, .243, -.220 + z), (0, 1, 0), .013) for z in (-.215, .215)]
def door(car, x, name):
    """The door's inner skin: carbon, a strap to pull it shut, the glass's rail."""
    s = Shop(car, name); O = [(.560, .285), (.605, .33), (.625, .45), (.622, .60), (.600, .668), (.545, .742), (.30, .754), (-.10, .768), (-.50, .782), (-.548, .77), (-.556, .66), (-.535, .52), (-.505, .39), (-.470, .300), (-.420, .275), (.0, .270), (.50, .272)]
    with s.at((x * .762, 0, 0), turn('Y', -90)):
        s.prism(soft(O, .018), .0035, 'weave', bevel=.0012); s.prism(soft([(.40, .335), (.44, .40), (.44, .52), (.38, .56), (-.30, .57), (-.40, .53), (-.41, .42), (-.36, .335)], .03), .010, 'flock', (0, 0, x * .006), bevel=.004); [s.bolt((a, b, x * .0022), (0, 0, x), .008, 'alloyb', head=.4) for a, b in ((.54, .31), (.60, .56), (.53, .72), (.20, .742), (-.20, .755), (-.52, .755), (-.525, .60), (-.47, .33), (-.2, .285), (.2, .285))]
    # local x runs forwards on the left door and backwards on the right one, so everything else is placed in the car's own axes
    p = lambda z, y, d=0.: np.array([x * (.7575 - d), y, z]); ribbon(s, np.array([p(-.26, .655, .004), p(-.20, .645, .030), p(-.12, .640, .038), p(-.04, .645, .030), p(.02, .655, .004)]), np.array([[-x, 0, 0]] * 5, float), .030, 'harness'); [s.box((.006, .040, .024), p(z, .655, .004), 'alloyb', bevel=.002) for z in (-.265, .025)]; s.tube([p(.36, .655, .004), p(.33, .655, .022), p(.27, .655, .022), p(.24, .655, .004)], .0048, 'anod', 12, 5); s.box((.012, .014, 1.03), (x * .748, .777, .015), 'rubber', turn('X', 1.6), .004)
    s.box((.004, .055, .10), p(.10, .69, .003), 'alloyb', bevel=.001)
