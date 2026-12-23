# The drift car: a Nissan Silvia S15 as it runs in Japan's professional series. The body began as "Nissan Silvia S15 Custom" by Socksthecat (Sketchfab, CC BY 4.0): rounded, cut apart and made to run true by s15_shape.py, all makers' names gone. Wheels, tyres, lamps, cabin, cage, engine, brakes and running gear are ours.
# usage: blender -b --factory-startup -P s15.py -- <project> <folder with shape.npz, wF, wR> [quick]
import bpy, sys, os, math, json, numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import Car, BVHTree, V, carve, edges, MATS; from shop import Shop, unit, orient, turn; import s15_cab as cab, s15_bay as bay; from running import struts
root, D, *more = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); car = Car('s15'); PI = math.pi; LIFT = .012; WZ = 1.2625; TRACK = .805; RF, RR = .3152, .3308; FREE = (.3266, .3411); MOUNT = (.010, -.004)
Z = np.load(D + '/shape.npz'); at = np.r_[0, np.cumsum(Z['size'])]; S = {}
for i, t in enumerate(Z['tag']): S.setdefault(tuple(str(t).split('|')), []).append(tuple(Z[k][at[i]:at[i + 1]].astype(float) for k in 'PNU'))
S = {k: tuple(np.concatenate([q[j] for q in v]) for j in range(3)) for k, v in S.items()}; 
for p, n, u in S.values(): f = (np.abs(p[:, 0]) < .003) & (np.abs(n[:, 0]) < .4); n[f, 0] = 0; n[f] /= np.linalg.norm(n[f], axis=1, keepdims=True) # no seam where the two halves meet
DOOR = np.load(D + '/shape_door.npz')['DOOR']; tidy = lambda k: k.replace('_', '')
def grow(p): # the rear arches are opened up for the taller tyre: the metal round them moves outwards, less and less with distance
    p = p.copy(); y, z = p[:, 1] - .330, p[:, 2] + WZ; r = np.hypot(y, z); k = np.clip((r - .30) / .20, 0, 1); w = .034 * (1 - k * k * (3 - 2 * k)) * (np.abs(p[:, 0]) > .70) * (y > -.16) * (r > .28); p[:, 1] += y / np.maximum(r, 1e-6) * w; p[:, 2] += z / np.maximum(r, 1e-6) * w; return p
def halves(p, n, u, dist):
    """Cuts triangles along dist = 0 exactly. Returns those above and those below."""
    t = [a.reshape(-1, 3, a.shape[-1]) for a in (p, n, u)]; d = dist(p).reshape(-1, 3); up = d > 0; c = up.sum(1); A = [[a[c == 3]] for a in t]; B = [[a[c == 0]] for a in t]
    for k, X1, X2 in ((1, A, B), (2, B, A)):
        f = c == k; o = np.argmax(up[f] if k == 1 else ~up[f], 1); r = np.arange(f.sum()); g = lambda a, j: a[f][r, (o + j) % 3]; d0, d1, d2 = (g(d, j) for j in range(3)); s1, s2 = (d0 / (d0 - d1))[:, None], (d0 / (d0 - d2))[:, None]
        for i, a in enumerate(t): a0, a1, a2 = (g(a, j) for j in range(3)); m1, m2 = a0 + (a1 - a0) * s1, a0 + (a2 - a0) * s2; X1[i].append(np.stack([a0, m1, m2], 1)); X2[i] += [np.stack([m1, a1, a2], 1), np.stack([m1, a2, m2], 1)]
    return tuple(tuple(np.concatenate(q).reshape(-1, t[i].shape[-1]) for i, q in enumerate(w)) for w in (A, B))
slash = lambda c: (lambda p: p[:, 2] - .70 * (p[:, 1] - .20) + .56 - c)   # the line where the colour ends: it leans forward from the rear wheel over the roof
def coat(name, p, n, u): # colour in front, a bright stripe, white behind
    if not len(p): return
    front, rest = halves(p, n, u, slash(0)); stripe, rest = halves(*rest, slash(-.034)); gap, white = halves(*rest, slash(-.046)); k = len(car.P); car.put(*front, 'paint', name); car.put(*stripe, 'accent', name); car.put(*gap, 'paint', name); car.put(*white, 'paintw', name); whole.update(range(k, len(car.P)))
def panel(name, p, n, u, fold=.014): e, d = edges(p, n, fold); coat(name, p, n, u); coat(name, e, d, np.zeros((len(e), 2)))
skins = {}; whole = set() # pieces no triangle may be taken from: reflections show every missing point
def lift(p): return p + np.array([0, LIFT, 0])
# ---- the shell, and the doors cut out of it with a gap of four millimetres
def poly(o): # inside an outline seen from the side
    a, b = o, np.roll(o, -1, 0)
    def f(x):
        if abs(x[0]) < .58: return False
        y = x[1]; h = (a[:, 1] > y) != (b[:, 1] > y); q = (b[h, 0] - a[h, 0]) * (y - a[h, 1]) / (b[h, 1] - a[h, 1]) + a[h, 0]; return bool((x[2] < q).sum() % 2)
    return f
def off(o, d): t = np.roll(o, -1, 0) - np.roll(o, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); n = np.stack([t[:, 1], -t[:, 0]], 1); c = o.mean(0); n *= np.sign((n * (o - c)).sum(1, keepdims=True)); return o + n * d
wide, tight = poly(off(DOOR, .0018)), poly(off(DOOR, -.0018)); p, n, u = S[('shell', 'paint')]; c = p.reshape(-1, 3, 3); lo, hi = c.min(1), c.max(1); near = (hi[:, 2] > -.66) & (lo[:, 2] < .72) & (lo[:, 1] < .83) & (np.abs(c[:, :, 0]).max(1) > .6); rest = [tuple(a[np.repeat(~near, 3)] for a in (p, n, u))]
for x, k in ((1, 'L'), (-1, 'R')):
    f = np.repeat(near & (c[:, :, 0].mean(1) * x > 0), 3); inn, out = carve(p[f], n[f], u[f], wide, .04); d, _ = carve(*inn, tight, .04); rest.append(out); skins['door' + k] = d; panel('door' + k, lift(d[0]), d[1], d[2], .016)
p, n, u = (np.concatenate([q[j] for q in rest]) for j in range(3)); belt = lambda p: np.repeat((lambda c: (np.abs(c[:, 0]) > .60) & (c[:, 1] > .74) & (c[:, 1] < .862) & (c[:, 2] > -.565) & (c[:, 2] < .37))(p.reshape(-1, 3, 3).mean(1)), 3)
for x, k in ((1, 'L'), (-1, 'R')): f = belt(p) & np.repeat(p.reshape(-1, 3, 3).mean(1)[:, 0] * x > 0, 3); coat('door' + k, lift(p[f]), n[f], u[f])
f = ~belt(p); p, n, u = p[f], n[f], u[f]; skins['body'] = (p, n, u); panel('body', lift(grow(p)), n, u, .024)
for k in ('boot', 'bumperF', 'bumperR', 'bonnet', 'wing_L', 'wing_R', 'flare_L', 'flare_R'): p, n, u = S[(k, 'paint')]; p = grow(p) if k.startswith('flare') else p; skins[tidy(k)] = (p, n, u); panel(tidy(k), lift(p), n, u, .010 if k.startswith('flare') else .015)
hull = np.concatenate([lift(q[0]) for q in [*skins.values(), S[('lamp_L', 'cover')], S[('lamp_R', 'cover')]]]); near = BVHTree.FromPolygons(hull.tolist(), np.arange(len(hull)).reshape(-1, 3).tolist())
def outside(o, d, far=2.): h = near.ray_cast(V([float(v) for v in o]), V([float(v) for v in d]), far); return None if h[0] is None else (np.array(h[0]), np.array(h[1]) * (1 if np.array(h[1]) @ np.array(d) < 0 else -1))
# ---- what the source model gives besides paint
HOME = dict(diffuser='diffuser', splitter='splitter', spoiler='spoiler', hood='bonnet', arch='body', tray='body', lining='body', tailbox='body', tailbar='bumperR', nosebar='bumperF', seals='body', floor='body', windscreen='windscreen', rearGlass='rearGlass', rear='rearGlass', banner='windscreen', side_L='doorGlassL', side_R='doorGlassR', quarter_L='quarterL', quarter_R='quarterR', exhaust='exhaust', seat='body', crashbar='body', pins='bonnet', stays='splitter', mounts='body', tow='tow', studs=None)
for (part, m), (p, n, u) in S.items():
    if m == 'paint' or part in ('studs', 'steer') or m in ('bowl',) or (part.startswith('tail_') and m == 'cover') : continue
    bone = HOME.get(part, tidy(part)); p = lift(grow(p) if part.startswith(('flare', 'arch')) else p)
    if part == 'lining':
        f = np.repeat(p.reshape(-1, 3, 3)[:, :, 2].mean(1) > .30, 3); car.put(p[f], n[f], u[f], 'flock', bone); p, n, u, m = p[~f], n[~f], u[~f], 'cagep'
    if part == 'seals':
        f = belt(p - [0, LIFT, 0]); c = np.repeat(p.reshape(-1, 3, 3).mean(1)[:, 0] > 0, 3); [car.put(p[f & g], n[f & g], u[f & g], m, b) for g, b in ((c, 'doorL'), (~c, 'doorR'))]; p, n, u = p[~f], n[~f], u[~f]
    if m == 'suede': m = 'flock'
    if m == 'weave' and part.startswith(('diffuser', 'splitter', 'spoiler', 'canard', 'fin', 'sill')): m = 'drycarb' # parts that meet the wind and the kerb are left without lacquer
    if part == 'banner': u = np.stack([.5 + p[:, 0] / 1.24, (p[:, 1].max() - p[:, 1]) / np.ptp(p[:, 1])], 1); d = unit(n); p = p + d * .0004 * np.sign((d * [0, .7, .7]).sum(1, keepdims=True))
    if part == 'mounts' or part == 'tow': # each to the panel it is screwed to
        t = p.reshape(-1, 3, 3).mean(1); front = t[:, 2] > 0; k3 = lambda f: np.repeat(f, 3)
        for f, b in ((front, ('splitter' if part == 'mounts' else 'bumperF')), (~front & (np.abs(t[:, 0]) > .5) & (t[:, 1] < .6), 'diffuser'), (~front & ~((np.abs(t[:, 0]) > .5) & (t[:, 1] < .6)), 'spoiler' if part == 'mounts' else 'bumperR')): car.put(p[k3(f)], n[k3(f)], u[k3(f)], m, b)
        continue
    car.put(p, n, u, m, bone)
    if m in ('glass',) : e, d = edges(p, n, .004); car.put(e, d, None, 'glass', bone)
# ---- lamps: real depth behind the glass
for x, k in ((1, 'L'), (-1, 'R')):
    p, n, u = S[('lamp_' + k, 'cover')]; T = BVHTree.FromPolygons(lift(p).tolist(), np.arange(len(p)).reshape(-1, 3).tolist()); s = Shop(car, 'lamp' + k); front = lambda a, y: (lambda h: None if h[0] is None else h[0].z)(T.ray_cast(V((a * x, y, 3.)), V((0, 0, -1)))); q, nn, uu = S[('lamp_' + k, 'bowl')]; f = np.repeat(np.abs(q.reshape(-1, 3, 3)[:, :, 0].mean(1)) > .648, 3); car.put(lift(q[~f]), nn[~f], uu[~f], 'gloss', 'lamp' + k); car.put(lift(q[f]), nn[f], uu[f], 'bowl', 'lamp' + k) # black round the projector, a bright reflector for the indicator
    span = lambda a: (lambda h: (h[0], h[-1]) if len(h) > 3 else None)([y for y in np.arange(.470, .620, .002) if front(a, y) is not None])
    for a, big in ((.568, .036),):
        lo, hi = max(span(a + e)[0] for e in (-.03, 0, .03)), min(span(a + e)[1] for e in (-.03, 0, .03)); r = min(big, (hi - lo) / 2 / 1.36); y = lo + (hi - lo) * .52; z = min(v for v in (front(a + math.cos(t) * r * 1.3 * e, y + math.sin(t) * r * 1.3 * e) for t in np.arange(16) / 16 * 2 * PI for e in (.5, 1.)) if v is not None) - .010 - r * .62; c = (a * x, y, z); s.lathe([(r * 1.16, -.004), (r * 1.55, -.014), (r * 1.75, -.030), (r * 1.2, -.060), (0, -.075)], 'gloss', c, (0, 0, 1), 40)
        s.lathe([(r * .30, -.070), (r * .72, -.046), (r * .96, -.018), (r * 1.02, .000), (r * .995, .003), (r * .93, -.006), (r * .84, -.010)][::-1], 'bowl', c, (0, 0, 1), 44); s.lathe([(r * 1.02, -.008), (r * 1.20, -.004), (r * 1.26, .003), (r * 1.18, .006), (r * 1.04, .003)], 'alloy', c, (0, 0, 1), 48); s.lathe([(r * .84, -.008), (r * .80, .003), (r * .64, r * .36), (r * .38, r * .54), (0, r * .62)], 'lens', c, (0, 0, 1), 36); s.lathe([(0, -.040), (r * .8, -.036)], 'bowl', c, (0, 0, 1), 30); s.lathe([(r * 1.27, .001), (r * 1.33, .003), (r * 1.34, -.003)], 'led', c, (0, 0, 1), 56, arc=.70, roll=PI * .65)
    pts = []
    for a in np.linspace(.345, .715, 22):
        q = span(a); z = front(a, q[0] + .010) if q else None; z is not None and pts.append((a * x, q[0] + .010, z - .012))
    q = np.array(pts); q[1:-1] = (q[:-2] + q[1:-1] * 2 + q[2:]) / 4; s.tube(q, .0034, 'led', 10, 2); s.tube(q - (0, .0024, .005), .0052, 'gloss', 8, 2)
    for j in range(6): a = .655 + j * .013; q = span(a); y = (q[0] + q[1]) / 2 + .004 if q else 0; z = front(a, y) if q else None; z is not None and s.lathe([(0, 0), (.0052, 0), (.0052, .004), (.0034, .007), (0, .008)], 'amber', (a * x, y, z - .024), (0, 0, 1), 14)
    p, n, u = S[('tail_' + k, 'redcover')]; T2 = BVHTree.FromPolygons(lift(p).tolist(), np.arange(len(p)).reshape(-1, 3).tolist()); s = Shop(car, 'tail' + k); back = lambda a, y: (lambda h: None if h[0] is None else h[0].z)(T2.ray_cast(V((a * x, y, -3.)), V((0, 0, 1)))); q, nn, uu = S[('tail_' + k, 'cover')]; car.put(lift(q), nn, uu, 'cover', 'tail' + k)
    q, nn, uu = S[('tail_' + k, 'bowl')]; car.put(lift(q) + [0, 0, .012], nn, uu, 'gloss', 'tail' + k); B = []
    for a in np.linspace(.32, .74, 12): z = back(a, .700); z is not None and B.append((a * x, z + .050))
    for i in range(len(B) - 1): (a, z), (b, y) = B[i], B[i + 1]; s.box((abs(b - a) + .002, .120, .004), ((a + b) / 2, .700, (z + y) / 2), 'gloss', turn('Y', math.degrees(math.atan2(-(y - z), b - a))) if x > 0 else turn('Y', math.degrees(math.atan2(-(y - z) * -1, -(b - a)))), 0)
    for a, y, r in ((.660, .698, .034), (.560, .700, .034), (.455, .698, .030)):
        z = back(a, y); z1, z2 = back(a - .02, y), back(a + .02, y)
        if z is None: continue
        tilt = ((z2 or z) - (z1 or z)) / .04; d = unit((tilt * x * 1., .06, -1.)); c = np.array([a * x, y, z]) - d * .030; s.lathe([(r, -.004), (r * 1.10, .004), (r * 1.10, .010), (r * .88, .010), (r * .84, .002)], 'ledred', c, d, 40); s.lathe([(r * .82, -.012), (r * .80, .004), (r * .72, .006), (r * .4, -.004), (0, -.006)][::-1], 'bowl', c, d, 34); [s.lathe([(0, .0), (.0036, 0), (.0036, .004), (0, .006)], 'ledred', c + orient(d) @ np.array([math.cos(t) * r * e, .002, math.sin(t) * r * e]), d, 10) for e, m in ((.28, 5), (.56, 10)) for t in np.arange(m) / m * 2 * PI]; s.lathe([(r * 1.10, .004), (r * 1.20, .010), (r * 1.24, .004), (r * 1.24, -.004)], 'chrome', c, d, 40)
# ---- fasteners: the arches are screwed on over the body, bumpers and bonnet held by quick releases
s = Shop(car)
for x, k in ((1, 'L'), (-1, 'R')):
    p = lift(skins['flare' + k][0]); q = p[(p[:, 1] > .23)]; ang = np.arctan2(q[:, 1] - .342, q[:, 2] + WZ); r = np.hypot(q[:, 1] - .342, q[:, 2] + WZ); s.bone = 'flare' + k
    for t in np.radians(np.arange(8, 176, 11.5)):
        m = np.abs(ang - t) < .05
        if not m.any(): continue
        R = r[m].max() - .016; o = outside((x * 1.4, .342 + math.sin(t) * R, -WZ + math.cos(t) * R), (-x, 0, 0)) if t < 2.9 else None
        if o is None or abs(o[0][0]) < .70: continue
        s.lathe([(.0085, 0), (.0085, .0010), (.0060, .0014), (.0058, .0036), (.0040, .0048), (.0026, .0048), (.0024, .0024), (0, .0024)], 'alloyb', o[0], o[1], 18)
for b, spots in (('bumperF', [(x * .72, .470, None) for x in (1, -1)] + [(x * .905, .455, None) for x in (1, -1)]), ('bumperR', [(x * .70, .600, None) for x in (1, -1)] + [(x * .36, .612, None) for x in (1, -1)])):
    s.bone = b
    for X, Y, _ in spots:
        o = outside((X, Y + LIFT, 3. if b == 'bumperF' else -3.), (0, 0, -1 if b == 'bumperF' else 1), 4.)
        if o is not None: s.lathe([(.0165, 0), (.0165, .0014), (.0145, .0022), (.0120, .0022), (.0115, .0012)], 'alloy', o[0], o[1], 28); s.lathe([(.0112, .0008), (.0104, .0026), (.0040, .0032), (0, .0032)], 'accent', o[0], o[1], 26); s.box((.0150, .0014, .0030), o[0] + o[1] * .0036, 'alloyb', orient(o[1]), .0003)
# wiper, aerial, the crew's cut-off switch and the ring to pull it by
s.bone = 'body'; g = []
for t in np.linspace(0, 1, 9): p = S[('windscreen', 'glass')]
W = BVHTree.FromPolygons(lift(S[('windscreen', 'glass')][0]).tolist(), np.arange(len(S[('windscreen', 'glass')][0])).reshape(-1, 3).tolist())
for t in np.linspace(0, 1, 10): x, y = -.02 + .40 * t * -1, .800 + .012 * t; h = W.ray_cast(V((x, y + .4, 2.2)), V((0, -.4, -1.6)).normalized()); h[0] is not None and g.append(np.array(h[0]) + np.array(h[1]) * (.012 if h[1].z > 0 else -.012))
if len(g) > 4: s.tube(g, .0042, 'alloyb', 8, 3); s.tube([q - (0, .004, 0) for q in g], .0026, 'rubber', 6, 2); m = g[len(g) // 2]; s.tube([m + (0, .006, .004), (m + g[0]) / 2 + (.03, .010, .02), (.05, .775, .850), (.05, .765, .860)], [.0036, .005, .0065, .009], 'alloyb', 10, 6)
for X, m in ((.560, 'red'), (.500, 'alloyb')):
    o = outside((X, 2., .800), (0, -1, 0)) or (np.array([X, .79, .80]), np.array([0, 1., 0])); s.lathe([(.017, 0), (.017, .003), (.012, .005), (.012, .012), (0, .013)], m, o[0], o[1], 24)
# ---- stickers: laid over the panels, following every curve. Seen by someone facing the panel, the picture's right is `right`
owner = np.concatenate([np.full(len(q[0]) // 3, i) for i, q in enumerate([*skins.values(), S[('lamp_L', 'cover')], S[('lamp_R', 'cover')]])]); homes = [*skins, 'lampL', 'lampR']
def sticker(at, d, right, w, box, step=.011, bend=0): # bend: the words follow a circle of this radius, as round a wheel arch. It slides a few centimetres by itself if part of it would fall on a gap
    x0, y0, x1, y1 = (v / 1024 for v in box); h = w * (y1 - y0) / (x1 - x0); d = unit(d); right = unit(np.array(right) - d * (np.array(right) @ d)); up = np.cross(right, d); up = up if up @ np.array([0, 1., -.3 if abs(d[1]) > .7 else 0]) > 0 else -up; nx, ny = max(3, int(w / step)), max(3, int(h / step)); best = None
    for a, b in sorted(((a, b) for a in range(-7, 8) for b in range(-7, 8)), key=lambda k: k[0] ** 2 + k[1] ** 2):
        G = {}; good = []; mid = np.array(at) + right * a * .008 + up * b * .008
        for j in range(ny + 1):
            for i in range(nx + 1):
                s, t = (i / nx - .5) * w, (.5 - j / ny) * h; s, t = ((bend + t) * np.sin(s / bend), (bend + t) * np.cos(s / bend) - bend) if bend else (s, t); o = mid + right * s + up * t - d * .6; q = near.ray_cast(V(o.tolist()), V(d.tolist()), 1.2)
                if q[0] is not None: n = np.array(q[1]); G[i, j] = (np.array(q[0]) + n * (.0007 if n @ d < 0 else -.0007), n if n @ d < 0 else -n, homes[owner[q[2]]])
        for j in range(ny):
            for i in range(nx):
                c = [G.get(k) for k in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))]
                if None in c or len({k[2] for k in c}) > 1 or max(np.linalg.norm(c[a_][0] - c[a_ - 1][0]) for a_ in range(4)) > step * 3.2: continue
                good.append((i, j, c))
        if best is None or len(good) > len(best[0]): best = (good, a, b)
        if len(good) == nx * ny: break
    good, a, b = best
    for i, j, c in good: t = [(x0 + (x1 - x0) * p / nx, y0 + (y1 - y0) * q / ny) for p, q in ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))]; k = [0, 1, 2, 0, 2, 3]; f = np.cross(c[1][0] - c[0][0], c[2][0] - c[0][0]); k = k if f @ c[0][1] > 0 else [0, 2, 1, 0, 3, 2]; car.put([c[p][0] for p in k], [c[p][1] for p in k], [t[p] for p in k], 'decal', c[0][2])
    if len(good) < nx * ny or a or b: print('sticker', box, 'at', np.round(at, 2), f'moved {a * 8} {b * 8} mm, {nx * ny - len(good)} of {nx * ny} squares fall outside a panel')
Wt, Bk = (4, 256, 508, 388), (516, 256, 1020, 388); two = lambda k: dict(cigale=(20, 400 + k, 340, 514 + k), vaucluse=(366, 400 + k, 740, 514 + k), mistral=(750, 400 + k, 1016, 514 + k))
for x in (1, -1):
    side, rt = (-x, 0, 0), (0, 0, -x); sticker((x, .545, .20), side, rt, .245, (4, 776, 244, 1016)); sticker((x, .352, .165), side, rt, .42, (258, 776, 644, 884)); sticker((x, .690, -.030), side, rt, .25, two(128)['cigale']); sticker((x, .700, .335), side, rt, .23, two(128)['vaucluse'])
    sticker((x * .98, .765, -1.262), (-x * .72, -.69, 0), rt, .40, (516, 256, 1020, 350), bend=.50); sticker((x * .9, .610, -1.80), (-x * .92, -.1, .30), rt, .26, (356, 656, 700, 770)); sticker((x * .80, .815, -.93), (-x * .96, -.28, 0), rt, .20, (24, 656, 340, 770)); sticker((x * .47, 1.185, -.24), (-x * .30, -.95, 0), rt, .22, (240, 900, 556, 958)); sticker((x * .80, .690, .690), side, rt, .072, (868, 788, 1012, 932)); sticker((x * .80, .690, .790), side, rt, .080, (668, 788, 852, 952))
    sticker((x * .60, .395, 2.3), (-x * .25, 0, -1), (1, 0, 0), .25, two(128)['cigale'])
sticker((0, .75, 1.90), (0, -1, -.12), (1, 0, 0), .62, Wt); sticker((0, .655, -2.6), (0, 0, 1), (-1, 0, 0), .31, two(0)['mistral']); sticker((.50, .95, -1.86), (0, -1, 0), (-1, 0, 0), .26, two(0)['vaucluse'])
# ---- wheels, tyres, brakes, suspension
def unslab(d): J = json.load(open(d + '/out.json')); b = open(d + '/out.bin', 'rb').read(); return [(q['m'], np.frombuffer(b, '<f4', q['v'] * 8, q['at']).reshape(-1, 8).astype(float), np.frombuffer(b, '<u4', q['i'], q['at'] + q['v'] * 32)) for q in J]
from forge_flat import flats
HUBS = [(1, WZ), (-1, WZ), (1, -WZ), (-1, -WZ)]; made = [unslab(D + '/wF'), unslab(D + '/wR')]
for i, (x, z) in enumerate(HUBS):
    e = i // 2; h = np.array([x * TRACK, (RF, RR)[e], z])
    for m, v, t in made[e]:
        m = 'block2' if m == 'tread' else m
        p, n, u = v[t, :3], v[t, 3:6], v[t, 6:8]; n = flats(p) if m == 'rim' else n; q = np.stack([p[:, 0] * x, p[:, 2], p[:, 1]], 1); w = np.stack([n[:, 0] * x, n[:, 2], n[:, 1]], 1); o = np.arange(len(q)).reshape(-1, 3); o = (o[:, ::-1] if x > 0 else o).reshape(-1) # turning b up and a forwards mirrors it once; the right-hand side mirrors it again
        if m == 'side' and x > 0: u = u * [-1, 1] # so that the lettering reads the right way round on both sides
        car.put(q[o] + h, w[o], u[o], m, f'wheel{i}')
    hub = (x * (TRACK + MOUNT[e]), h[1], z); bay.stop(car, i, hub, .178 if e == 0 else .172, 3 if e == 0 else 2, 90 if e == 0 else -62, .56 if e == 0 else .44)
    if e: bay.stop(car, i, hub, .172, 2, -118, .40, 'anod', False)
links = struts(car, [dict(hub=(x * (TRACK + MOUNT[i // 2]), (RF, RR)[i // 2], z), inn=(x * .355, .205 if i < 2 else .235, z), ball=(x * .700, .178 if i < 2 else .200, z), top=(x * .515, .690 if i < 2 else .700, z - .02 * (i < 2))) for i, (x, z) in enumerate(HUBS)], spring='accent', damper='alloyb', shaft=(False, True))
# ---- cabin, engine, boot: drawn in the source's own heights and lifted with the body
class Up: # everything put through it is raised with the body
    def __init__(s, c): s.c = c
    def __getattr__(s, k): return getattr(s.c, k)
    def put(s, p, n, u, m, bone='body'): p = np.asarray(p, float).reshape(-1, 3); s.c.put(lift(p) if len(p) else p, n, u, m, bone)
up = Up(car); s = Shop(up); rim = S[('steer', 'suede')][0]; cen = (rim.min(0) + rim.max(0)) / 2; _, _, vt = np.linalg.svd((rim - rim.mean(0))[::5], full_matrices=False); ax = vt[2] * (-1 if vt[2][2] > 0 else 1); print('steering wheel', cen.round(3), 'faces', ax.round(3)); cen_hub = S[('steer', 'alloyb')][0]; f = np.hypot(*(cen_hub - cen)[:, :2].T) < .03; boss = cen + ax * float(((cen_hub[f] - cen) @ ax).max() if f.any() else 0)
for m, k in (('suede', 'flock'), ('alloyb', 'alloyb')): p, n, u = S[('steer', m)]; car.put(lift(p), n, u, k, 'steer')
h = Shop(up, 'steer'); cab.helm(h, boss, ax); mark = S[('steer', 'suede')][0]; cab.floor(s); cab.cage(s); cab.dash(s); needle = cab.screens(s); cab.console(s); cab.electrics(s); cab.column(s, boss - ax * .03, ax)
tri = S[('seat', 'gloss')][0].reshape(-1, 3, 3), S[('seat', 'seatc')][0].reshape(-1, 3, 3); [cab.seat(up, np.concatenate([t[(t[:, :, 0].mean(1) * x) > 0] for t in tri])) for x in (1, -1)]; [cab.door(up, x, 'door' + k) for x, k in ((1, 'L'), (-1, 'R'))]
top = lambda x, z: (lambda o: 9. if o is None else o[0][1] - LIFT)(outside((x, 2.5, z), (0, -1, 0), 3.)); bay.bay(up, top, (0, .292, 1.090)); bay.tail(up, None); bay.front(up)
# ---- take out triangles nobody would miss: nothing moves by more than a third of a millimetre, painted panels and wheels stay as they are
import subprocess; from forge_flat import slab, weld; keep = [i for i in range(len(car.P)) if i in whole or 1 <= car.B[i][0] <= 4 and MATS[car.M[i][0]] in ('rim', 'rimdark', 'block2', 'groove', 'side') or MATS[car.M[i][0]] in ('glass', 'cover', 'redcover', 'lens', 'decal', 'screen', 'label', 'dial', 'banner', 'mirrorg')]; rest = {}
for i in range(len(car.P)):
    if i not in set(keep): rest.setdefault((int(car.B[i][0]), int(car.M[i][0])), []).append(i)
J, at, was = [], 0, sum(len(p) for p in car.P) // 3; os.makedirs(D + '/thin', exist_ok=True)
with open(D + '/thin/in.bin', 'wb') as f:
    for (b, m), k in rest.items(): p, n, u, t = weld(*(np.concatenate([np.asarray(q[i], float) for i in k]) for q in (car.P, car.N, car.U))); v = np.concatenate([p, n, u], 1).astype('<f4'); f.write(v.tobytes()); f.write(t.astype('<u4').tobytes()); J.append(dict(b=car.names[b], m=MATS[m], v=len(v), i=int(t.size), at=at, tex=bool(np.ptp(u) > 0) and MATS[m] in ('harness', 'label2', 'hose', 'mesh'))); at += v.nbytes + t.size * 4
json.dump(J, open(D + '/thin/in.json', 'w')); bun = os.path.expanduser('~/.bun/bin/bun'); print(subprocess.run([bun if os.path.exists(bun) else 'bun', root + '/tools/slim.ts', D + '/thin'], capture_output=True, text=True, cwd=root).stdout[:900])
P2, N2, U2, M2, B2 = ([q[i] for i in keep] for q in (car.P, car.N, car.U, car.M, car.B)); car.P, car.N, car.U, car.M, car.B = P2, N2, U2, M2, B2; J2 = json.load(open(D + '/thin/out.json')); raw = open(D + '/thin/out.bin', 'rb').read()
for q in J2: v = np.frombuffer(raw, '<f4', q['v'] * 8, q['at']).reshape(-1, 8); t = np.frombuffer(raw, '<u4', q['i'], q['at'] + q['v'] * 32); car.put(v[t, :3], v[t, 3:6], v[t, 6:8], q['m'], q['b'])
print('triangles', was, 'now', sum(len(p) for p in car.P) // 3); json.dump(dict(names=car.names), open(D + '/names.json', 'w'))
# ---- what holds each part on, in newtons
P, B = np.concatenate(car.P), np.concatenate(car.B); box = {k: (P[B == car.names.index(k)].min(0), P[B == car.names.index(k)].max(0)) for k in car.names if (B == car.names.index(k)).any()}; kN = 1000; c = lambda k, a, b, d: tuple(float(box[k][0][j] + (box[k][1][j] - box[k][0][j]) * v) for j, v in enumerate((a, b, d))); hang = car.part; needle['per'] = 600; needle['p'] = [needle['p'][0], round(needle['p'][1] + LIFT, 4), needle['p'][2]]
hang('bonnet', 9, [(c('bonnet', .2, .97, .02), 4 * kN), (c('bonnet', .8, .97, .02), 4 * kN), (c('bonnet', .22, .3, .92), 3.5 * kN), (c('bonnet', .78, .3, .92), 3.5 * kN)], (c('bonnet', .5, .97, .01), (-1, 0, 0), 1.1), soft=.6)
hang('boot', 8, [(c('boot', .2, .95, .95), 5 * kN), (c('boot', .8, .95, .95), 5 * kN), (c('boot', .5, .2, .03), 5 * kN)], (c('boot', .5, .98, .98), (1, 0, 0), 1.2), soft=.6)
for x, k in ((1, 'L'), (-1, 'R')):
    o = .85 if x > 0 else .15; d = 'door' + k; hang(d, 17, [(c(d, o, .50, .97), 9 * kN), (c(d, o, .15, .97), 9 * kN), (c(d, o, .50, .03), 9 * kN)], (c(d, o, .40, .985), (0, -x, 0), 1.15), soft=.5); hang('doorGlass' + k, 1.6, [(c('doorGlass' + k, .5, .1, .5), 2 * kN)], on=d, glass=True); hang('quarter' + k, .8, [(c('quarter' + k, .5, .3, .5), 1.2 * kN)], glass=True)
    w = 'wing' + k; hang(w, 4, [(c(w, .5, .85, .95), 3 * kN), (c(w, .4, .98, .5), 3 * kN), (c(w, o, .9, .05), 3 * kN), (c(w, o, .2, .05), 3 * kN)], soft=.4); hang('flare' + k, 2.2, [(c('flare' + k, .5, v, w_), 1.4 * kN) for v, w_ in ((.3, .97), (.97, .5), (.4, .03))], soft=.3); hang('sill' + k, 2.6, [(c('sill' + k, .5, .6, v), 1.2 * kN) for v in (.05, .5, .95)], soft=.3)
    hang('lamp' + k, 2.2, [(c('lamp' + k, .2, .5, .3), .8 * kN), (c('lamp' + k, .8, .5, .3), .8 * kN)]); hang('tail' + k, 1.2, [(c('tail' + k, .2, .5, .7), .6 * kN), (c('tail' + k, .8, .5, .7), .6 * kN)]); hang('mirror' + k, .5, [(c('mirror' + k, .5 - .4 * x, .2, .5), .4 * kN)], on=d); hang('canard' + k, .3, [(c('canard' + k, .5 - .3 * x, .4, .5), .5 * kN)], on='bumperF'); hang('fin' + k, .7, [(c('fin' + k, .5, .5, .8), .7 * kN), (c('fin' + k, .5, .3, .2), .7 * kN)], on='bumperR')
hang('bumperF', 5, [(c('bumperF', .05, .8, .1), 1.8 * kN), (c('bumperF', .3, .85, .85), 1.8 * kN), (c('bumperF', .7, .85, .85), 1.8 * kN), (c('bumperF', .95, .8, .1), 1.8 * kN)], soft=.4); hang('bumperR', 4.5, [(c('bumperR', .05, .8, .9), 1.8 * kN), (c('bumperR', .3, .9, .1), 1.8 * kN), (c('bumperR', .7, .9, .1), 1.8 * kN), (c('bumperR', .95, .8, .9), 1.8 * kN)], soft=.4)
hang('splitter', 5, [((x * .31, .10 + LIFT, 2.2), 1.5 * kN) for x in (1, -1)] + [((x * .8, .10, 1.7), 1.5 * kN) for x in (1, -1)], on='bumperF', soft=.2); hang('diffuser', 4, [((x * .29, .2, -1.85), 1.3 * kN) for x in (1, -1)] + [((x * .8, .2, -1.75), 1.3 * kN) for x in (1, -1)], soft=.2); hang('spoiler', 7, [((x * .25, .45, -2.24), 3.5 * kN) for x in (1, -1)], soft=.2); hang('exhaust', 9, [((.1, .2, -1.55), 6 * kN), ((-.1, .2, -2.1), 6 * kN)], soft=.5); hang('tow', .4, [(c('tow', .5, .5, .5), 30 * kN)]) if False else None
hang('windscreen', 9, [(c('windscreen', .5, .05, .95), 6 * kN), (c('windscreen', .5, .95, .05), 6 * kN)], glass=True); hang('rearGlass', 3, [(c('rearGlass', .5, .5, .5), 4 * kN)], glass=True); [hang(f'wheel{i}', 23, [((x * .67, .19, z), 30 * kN), ((x * .62, .45, z), 26 * kN)]) for i, (x, z) in enumerate(HUBS)]
wheel = [[round(x * TRACK, 4), (RF, RR)[i // 2], z] for i, (x, z) in enumerate(HUBS)]; tris = {}
for m, k in zip(car.M, car.B): tris[m[0]] = tris.get(m[0], 0) + len(m) // 3
print({MATS[k]: v for k, v in sorted(tris.items(), key=lambda q: -q[1])[:26]}, len(car.names), 'bones')
if 'quick' in more: # shapes only, for looking at
    M = np.concatenate(car.M).reshape(-1, 3)[:, 0]; np.savez(D + '/car.npz', P=P.astype(np.float32), N=np.concatenate(car.N).astype(np.float32), M=np.array(MATS)[M], B=B.reshape(-1, 3)[:, 0], names=np.array(car.names)); raise SystemExit
car.write(root, dict(pivots=[[0, .30, 0], *wheel, lift(cen).round(4).tolist()], steerAxis=ax.round(4).tolist(), wheelRadius=RF, tyre=[RF, .1262, 2], free=FREE[0], rear=[RR, .1438, FREE[1]], lined=0, box=dict(lo=[-.99, .05, -2.24], hi=[.99, 1.22, 2.22]), links=links, needles=[needle], pipes=[[.08, .215, -2.31], [-.08, .215, -2.31]]), eyes=[(-.365, 1.0, -.30), (0, 1.09, .1)], workers=4)
