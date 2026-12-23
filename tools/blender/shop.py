"""The workshop: makes car components from measurements. Sizes in metres, game axes (x to the car's left, y up, z forwards). Nothing here has a razor edge: every edge is rounded the way casting, pressing and machining leave it, because that is what catches the light."""
import bpy, bmesh, math, contextlib
import numpy as np
from mathutils import Vector as V, Matrix as M
from mathutils.geometry import tessellate_polygon
from kit import spline
Y = np.array([0., 1., 0.]); PI = math.pi
def unit(a): a = np.asarray(a, float); return a / max(np.linalg.norm(a), 1e-12)
def orient(d, roll=0.):
    """Turns local up (y) to point along d."""
    q = V(Y).rotation_difference(V(unit(d))); return np.array((q.to_matrix() @ M.Rotation(roll, 3, 'Y')))
def turn(ax, deg): return np.array(M.Rotation(math.radians(deg), 3, ax))
def shade(P, F, angle=34.):
    """Corners of the triangles of a mesh with polygons F: places and directions. A face keeps its own direction where it is flat and large; small faces between two large ones take the turn, so an edge looks rounded and not faceted."""
    P = np.asarray(P, float); T, fi = [], []
    for k, f in enumerate(F):
        if len(f) == 3: T.append(f); fi.append(k)
        elif len(f) == 4: T += [(f[0], f[1], f[2]), (f[0], f[2], f[3])]; fi += [k, k]
        else:
            for t in tessellate_polygon([[V(P[i]) for i in f]]): T.append(tuple(f[i] for i in t)); fi.append(k)
    T = np.array(T); fi = np.array(fi); a, b, c = (P[T[:, k]] for k in range(3)); n = np.cross(b - a, c - a); area = np.linalg.norm(n, axis=1); fn = np.zeros((len(F), 3)); np.add.at(fn, fi, n)
    # polygons that were tessellated may have come out wound the other way: go by the polygon's own direction
    own = np.array([sum((np.cross(P[f[i]] - P[f[0]], P[f[i + 1]] - P[f[0]]) for i in range(1, len(f) - 1)), np.zeros(3)) if len(f) > 4 else (0, 0, 0) for f in F]); s = np.sum(fn * own, 1) < 0; fn[s] *= -1; flip = s[fi]; T[flip] = T[flip][:, ::-1]; fa = np.linalg.norm(fn, axis=1); fu = fn / np.maximum(fa[:, None], 1e-15)
    cv, cf = T.reshape(-1), np.repeat(fi, 3); key = np.unique(cv.astype(np.int64) * (len(F) + 1) + cf); kv, kf = key // (len(F) + 1), key % (len(F) + 1); start = np.searchsorted(kv, np.arange(len(P))); stop = np.searchsorted(kv, np.arange(len(P)), 'right'); cnt = (stop - start)[cv]; ci = np.repeat(np.arange(len(cv)), cnt); off = np.arange(len(ci)) - np.repeat(np.cumsum(cnt) - cnt, cnt); g = kf[start[cv][ci] + off]; near = np.sum(fu[g] * fu[cf[ci]], 1) > math.cos(math.radians(angle)); N = np.zeros((len(cv), 3)); np.add.at(N, ci[near], fu[g[near]] * (fa[g[near]] ** 1.6)[:, None] + fu[g[near]] * 1e-14); L = np.linalg.norm(N, axis=1, keepdims=True); N = np.where(L > 1e-30, N / np.maximum(L, 1e-30), fu[cf]); return P[cv], N
class Shop:
    def __init__(s, car, bone='body'): s.car, s.bone, s.T, s.seed = car, bone, np.eye(4), 1
    @contextlib.contextmanager
    def at(s, p=(0, 0, 0), r=None, k=1., bone=None):
        """Everything made inside is placed at p, turned by r, scaled by k."""
        old, ob = s.T, s.bone; m = np.eye(4); m[:3, :3] = (np.eye(3) if r is None else r) @ (np.diag(k) if np.ndim(k) else np.eye(3) * k); m[:3, 3] = p; s.T = s.T @ m; s.bone = bone or s.bone
        try: yield s
        finally: s.T, s.bone = old, ob
    def soup(s, p, n, m, uv=None):
        A = s.T[:3, :3]; q = p @ A.T + s.T[:3, 3]; d = n @ np.linalg.inv(A); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-12)
        if np.linalg.det(A) < 0: k = np.arange(len(q)).reshape(-1, 3)[:, ::-1].reshape(-1); q, d, uv = q[k], d[k], None if uv is None else uv[k]
        s.car.put(q, d, uv, m, s.bone)
    def mesh(s, P, F, m, angle=34.): s.soup(*shade(P, F, angle), m)
    def bm(s, b, m, angle=34.): b.verts.ensure_lookup_table(); b.verts.index_update(); s.mesh([tuple(v.co) for v in b.verts], [tuple(v.index for v in f.verts) for f in b.faces], m, angle); b.free()
    # ---- basic shapes
    def box(s, size, p=(0, 0, 0), m='black', r=None, bevel=.003, seg=2, taper=(1, 1)):
        """A block with rounded edges. taper: size of the top against the bottom, in x and z."""
        b = bmesh.new(); bmesh.ops.create_cube(b, size=1.)
        for v in b.verts: t = v.co.y > 0; v.co.x *= size[0] * (taper[0] if t else 1); v.co.z *= size[2] * (taper[1] if t else 1); v.co.y *= size[1]
        e = min(bevel, min(size) * .45)
        if e > 1e-5: bmesh.ops.bevel(b, geom=list(b.edges), offset=e, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
        with s.at(p, r): s.bm(b, m)
    def lathe(s, prof, m, p=(0, 0, 0), d=(0, 1, 0), seg=28, angle=34., roll=0., arc=1.):
        """Turned on a lathe: prof is (radius, height) from bottom to top, round the axis d."""
        n = len(prof); full = arc >= 1.; c = seg if full else seg + 1; P, F, ring = [], [], []
        for r, h in prof:
            if r < 1e-6: ring.append([len(P)] * c); P.append((0, h, 0)); continue
            ring.append([len(P) + i for i in range(c)]); P += [(r * math.cos(a := i / seg * 2 * PI * arc), h, -r * math.sin(a)) for i in range(c)]
        for j in range(n - 1):
            for i in range(seg):
                k = (i + 1) % c; f = [ring[j][i], ring[j][k], ring[j + 1][k], ring[j + 1][i]]; f = [x for q, x in enumerate(f) if x not in f[:q]]
                if len(f) > 2: F.append(tuple(f))
        with s.at(p, orient(d, roll)): s.mesh(P, F, m, angle)
    def rod(s, a, b, r, m, seg=14, edge=.0012): a, b = np.array(a, float), np.array(b, float); L = float(np.linalg.norm(b - a)); e = min(edge, r * .4, L * .4); s.lathe([(0, 0), (r - e, 0), (r, e), (r, L - e), (r - e, L), (0, L)], m, a, b - a, seg)
    def tube(s, pts, r, m, seg=10, n=6, caps=True, wave=0., pitch=.006, flat=1.):
        """A pipe or cable along a smooth curve through pts. r: one radius or one for each point; wave: ribs, for corrugated hoses."""
        pts = np.array(pts, float); C = spline(pts, n) if n > 1 and len(pts) > 2 else pts; R = np.interp(np.linspace(0, 1, len(C)), np.linspace(0, 1, len(pts)), r) if np.ndim(r) else np.full(len(C), r)
        if wave: arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); k = max(4, int(arc[-1] / pitch * 4)); u = np.linspace(0, arc[-1], k); C = np.stack([np.interp(u, arc, C[:, i]) for i in range(3)], 1); R = np.interp(u, arc, R) * (1 + wave * np.sin(u / pitch * 2 * PI))
        t = np.gradient(C, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12); u = np.cross(t[0], (0, 1, 0) if abs(t[0][1]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u); P, Nn = [], []; a = np.arange(seg) / seg * 2 * PI
        for i in range(len(C)): u = u - t[i] * (u @ t[i]); u /= np.linalg.norm(u); w = np.cross(t[i], u); o = np.outer(np.cos(a), u) + np.outer(np.sin(a), w) * flat; P.append(C[i] + o * R[i]); Nn.append(o)
        P, Nn = np.array(P), np.array(Nn); i, j = np.meshgrid(np.arange(len(C) - 1), np.arange(seg), indexing='ij'); i, j = i.reshape(-1), j.reshape(-1); k = (j + 1) % seg; q = np.stack([(i, j), (i, k), (i + 1, k), (i, j), (i + 1, k), (i + 1, j)], 0); s.soup(P[q[:, 0], q[:, 1]].transpose(1, 0, 2).reshape(-1, 3), Nn[q[:, 0], q[:, 1]].transpose(1, 0, 2).reshape(-1, 3), m)
        if caps:
            for e, d in ((0, -t[0]), (-1, t[-1])): ring = P[e]; c = C[e]; x = np.concatenate([[c, ring[g], ring[(g + 1) % seg]] if (e == -1) else [c, ring[(g + 1) % seg], ring[g]] for g in range(seg)]); s.soup(np.array(x).reshape(-1, 3), np.tile(d, (seg * 3, 1)), m)
        return C, t
    def hose(s, pts, r, m='hose', clamps=True, **k):
        C, t = s.tube(pts, r, m, seg=k.pop('seg', 14), **k); R = r if not np.ndim(r) else r[0]
        if clamps:
            for e, o in ((0, 1), (-1, -1)): s.clamp(C[e] + t[e] * o * R * .55, t[e], R * 1.04)
    def clamp(s, p, d, r): # a band with its worm screw
        s.lathe([(r, -.0045), (r + .0012, -.0045), (r + .0012, .0045), (r, .0045)], 'zinc', p, d, 20)
        with s.at(p, orient(d, .7)): s.box((.009, .0085, .015), (r + .004, 0, 0), 'zinc', bevel=.0012); s.rod((r + .005, 0, -.0125), (r + .005, 0, .012), .0032, 'zinc', 6)
    def bolt(s, p, d=(0, 1, 0), a=.010, m='zinc', washer=True, stud=0., head=.62):
        """Hexagon head, `a` across the flats, with its washer; a stud's end if it is a nut."""
        r = a / 1.732; h = a * head; s.seed = s.seed * 16807 % 2147483647; w = .12 * a if washer else 0
        if washer: s.lathe([(0, 0), (a * .98, 0), (a * .98, w * .8), (a * .9, w), (0, w)], m, p, d, 16)
        s.lathe([(r, w), (r, w + h * .84), (r * .87, w + h), (0, w + h)], m, p, d, 6, 20., s.seed / 2147483647 * 6)
        if stud: s.lathe([(a * .29, w + h), (a * .29, w + h + stud - .001), (a * .22, w + h + stud), (0, w + h + stud)], m, p, d, 10)
    def prism(s, poly, depth, m, p=(0, 0, 0), r=None, bevel=.003, seg=2, angle=34.):
        """A flat outline (x, y) given thickness along z, from -depth/2 to depth/2, edges rounded."""
        b = bmesh.new(); area = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly))); poly = poly if area > 0 else poly[::-1]; f = b.faces.new([b.verts.new((x, y, -depth / 2)) for x, y in poly]); f.normal_flip(); g = bmesh.ops.extrude_face_region(b, geom=[f]); top = [v for v in g['geom'] if isinstance(v, bmesh.types.BMVert)]
        for v in top: v.co.z = depth / 2
        b.normal_update(); bmesh.ops.recalc_face_normals(b, faces=b.faces)
        if bevel: rim = [e for e in b.edges if len(e.link_faces) == 2 and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-9 and e.calc_face_angle(0) > .6]; bmesh.ops.bevel(b, geom=rim, offset=bevel, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
        with s.at(p, r): s.bm(b, m, angle)
    def sheet(s, f, nu, nv, m, angle=40., back=None):
        """Pressed metal: f(u, v) gives the place for u and v from 0 to 1."""
        P = [f(i / nu, j / nv) for i in range(nu + 1) for j in range(nv + 1)]; F = [(i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1) for i in range(nu) for j in range(nv)]; s.mesh(P, F, m, angle)
    def spring(s, a, b, R, r, turns, m='spring', seg=8):
        """A coil spring from a to b, its ends ground flat."""
        a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); O = orient(d); n = int(turns * 18); t = np.arange(n + 1) / n; e = .75 / turns; h = np.clip((t - e * .5) / (1 - e), 0, 1); h = np.where(t < e, h * .5 * (t / e), h); h = np.clip(h, 0, 1); pts = np.stack([R * np.cos(t * turns * 2 * PI), r + h * (L - 2 * r), R * np.sin(t * turns * 2 * PI)], 1) @ O.T + a; s.tube(pts, r, m, seg, 1)
    def belt(s, wheels, w, z, m='rubber', t=.007):
        """A belt round pulleys lying in one plane: wheels are (x, y, radius), in order round the loop, belt outside all of them."""
        k = len(wheels); out = []
        for i in range(k):
            (x0, y0, r0), (x1, y1, r1), (x2, y2, r2) = wheels[i - 1], wheels[i], wheels[(i + 1) % k]
            def tangent(xa, ya, ra, xb, yb, rb): D = math.hypot(xb - xa, yb - ya); a = math.atan2(yb - ya, xb - xa); return a - math.acos(max(-1, min(1, (ra - rb) / D)))
            a, b = tangent(x0, y0, r0, x1, y1, r1), tangent(x1, y1, r1, x2, y2, r2)
            while b < a: b += 2 * PI
            q = max(2, int((b - a) / .2)); out += [(x1 + r1 * math.cos(a + (b - a) * j / q), y1 + r1 * math.sin(a + (b - a) * j / q)) for j in range(q + 1)]
        out = np.array(out); d = np.roll(out, -1, 0) - np.roll(out, 1, 0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9); nr = np.stack([d[:, 1], -d[:, 0]], 1); n = len(out); sec = [(-.5, 0), (.5, 0), (.5, 1), (-.5, 1)]; sec = [(-.32, -.6), (.32, -.6), (.5, .4), (-.5, .4)]; P = [(out[i][0] + nr[i][0] * b * t, out[i][1] + nr[i][1] * b * t, z + a * w) for i in range(n) for a, b in sec]; F = [(i * 4 + j, i * 4 + (j + 1) % 4, ((i + 1) % n) * 4 + (j + 1) % 4, ((i + 1) % n) * 4 + j) for i in range(n) for j in range(4)]; s.mesh(P, F, m)
    def pulley(s, p, r, w=.018, m='zinc', d=(0, 0, 1), hub=.35): s.lathe([(0, -w * .5), (r * hub, -w * .5), (r * .9, -w * .5), (r, -w * .5 + .001), (r, -w * .34), (r * .86, 0), (r, w * .34), (r, w * .5 - .001), (r * .93, w * .5), (r * .86, w * .12), (r * hub * 1.1, w * .12), (r * hub, w * .5), (0, w * .5)], m, p, d, 36)
    # ---- whole components
    def radiator(s, w, h, t, p, top=.045, m='black'):
        """Core of tubes and fins between two tanks, held in a frame, filler cap on top. p: middle of the core."""
        x, y, z = p; s.box((w, h, t * .72), p, 'mesh', bevel=.0008); n = int(w / .0105); [s.box((.0022, h, t), (x - w / 2 + (i + .5) * w / n, y, z), 'black', bevel=.0006, seg=1) for i in range(n)]
        for e in (1, -1): s.box((w + .012, top, t * 1.18), (x, y + e * (h / 2 + top / 2), z), m, bevel=.011, seg=3, taper=(.985, .8) if e > 0 else (1, 1)); s.box((w + .018, .006, t * 1.3), (x, y + e * h / 2, z), m, bevel=.001); s.box((.016, h, t * 1.15), (x + e * (w / 2 + .006), y, z), m, bevel=.002)
        q = (x - w * .30, y + h / 2 + top, z); s.lathe([(.018, -.004), (.018, .008), (.026, .009), (.027, .013), (.024, .019), (.012, .021), (0, .021)], 'zinc', q); s.box((.062, .004, .014), (q[0], q[1] + .019, z), 'zinc', bevel=.0015)
    def battery(s, p, size=(.17, .19, .24)):
        w, h, l = size; x, y, z = p; s.box((w, h * .86, l), (x, y, z), 'black', bevel=.004); s.box((w + .006, h * .14, l + .006), (x, y + h * .5, z), 'black', bevel=.004); top = y + h * .57
        for i in range(6): s.lathe([(.011, 0), (.011, .005), (.009, .007), (0, .007)], 'yellow', (x - w * .12, top, z - l * .40 + i * l * .16), seg=16); s.box((.017, .003, .003), (x - w * .12, top + .008, z - l * .40 + i * l * .16), 'yellow', bevel=.0008)
        for e, c in ((1, 'red'), (-1, 'black')): q = (x + w * .30, top, z + e * l * .36); s.lathe([(.0095, 0), (.0085, .019), (0, .019)], 'zinc', q, seg=16); s.box((.030, .012, .026), (q[0], q[1] + .009, q[2]), 'brass', bevel=.003); s.bolt((q[0] + .017, q[1] + .009, q[2]), (1, 0, 0), .010); s.tube([(q[0], q[1] + .012, q[2] - e * .012), (q[0] - .01, q[1] + .03, q[2] - e * .05), (q[0] + .05, q[1] + .01, q[2] - e * .10), (q[0] + .06, q[1] - .12, q[2] - e * .12)], .0065, c)
        for e in (1, -1): s.rod((x, y - h * .4, z + e * (l / 2 + .008)), (x, top + .02, z + e * (l / 2 + .008)), .003, 'zinc', 8); s.bolt((x, top + .008, z + e * (l / 2 + .008)), a=.010)
        s.box((.020, .004, l + .035), (x, top + .005, z), 'zinc', bevel=.0015)
    def alternator(s, p, r=.066, L=.10):
        """Finned aluminium halves on a laminated ring, pulley and cooling fan in front."""
        x, y, z = p; s.lathe([(0, -L * .5), (r * .55, -L * .5), (r * .9, -L * .44), (r, -L * .32), (r, -L * .16)], 'alloy', p, (0, 0, 1), 32); s.lathe([(r * 1.02, -L * .16), (r * 1.02, L * .12)], 'cast', p, (0, 0, 1), 32); s.lathe([(r, L * .12), (r, L * .3), (r * .88, L * .42), (r * .4, L * .46), (0, L * .46)], 'alloy', p, (0, 0, 1), 32)
        for i in range(14): a = i / 14 * 2 * PI; c, q = math.cos(a), math.sin(a); s.box((.026, .004, .003), (x + c * r * .72, y + q * r * .72, z + L * .435), 'soot', turn('Z', math.degrees(a)), bevel=.001, seg=1)
        s.lathe([(0, L * .47), (r * .5, L * .47), (r * .98, L * .52), (r * .98, L * .535), (r * .5, L * .5), (0, L * .5)], 'zinc', p, (0, 0, 1), 32); s.pulley((x, y, z + L * .66), r * .58, .02); s.bolt((x, y, z + L * .78), (0, 0, 1), .016)
        for a in (.6, 2.7, 4.8): s.rod((x + math.cos(a) * r * .97, y + math.sin(a) * r * .97, z - L * .42), (x + math.cos(a) * r * .97, y + math.sin(a) * r * .97, z + L * .36), .0052, 'zinc', 8)
    def weber(s, p, spread=.09, stack=.075, side=1):
        """A twin-choke side-draught carburettor, 45 mm, with its bell mouths. The air comes in along x from `side`. p: middle of the flange face."""
        with s.at(p, None if side > 0 else np.diag([-1., 1., 1.])):
            for e in (-.5, .5): z = e * spread; s.lathe([(.0225, .0), (.031, 0), (.031, .010), (.0285, .016), (.0285, .072), (.0315, .078), (.0315, .092), (.023, .092)], 'alloy', (0, 0, z), (1, 0, 0), 28); s.lathe([(.0232, .0), (.0232, .092)][::-1], 'soot', (0, 0, z), (1, 0, 0), 24); s.lathe([(.0233, .092), (.0236, .092 + stack * .55), (.0275, .092 + stack * .82), (.0350, .092 + stack * .97), (.0385, .092 + stack), (.0402, .092 + stack - .003), (.0385, .092 + stack - .0055), (.0345, .092 + stack * .92), (.0265, .092 + stack * .72), (.0255, .092 + stack * .5), (.0255, .095)][::-1], 'chrome', (0, 0, z), (1, 0, 0), 36); s.lathe([(0, .012), (.0225, .012)], 'brass', (.012, 0, z), (1, 0, .25), 24)
            s.box((.066, .050, spread + .034), (.045, .002, 0), 'alloy', bevel=.007, seg=3); s.box((.060, .038, spread * .92), (.044, .040, 0), 'alloy', bevel=.006, seg=3, taper=(.92, .96)); s.box((.054, .007, spread * .86), (.044, .061, 0), 'alloy', bevel=.003); s.box((.034, .026, .046), (.040, -.030, 0), 'alloy', bevel=.006, seg=3)
            s.lathe([(.0235, 0), (.0235, .006), (.021, .009), (.007, .011), (.006, .020), (0, .021)], 'alloy', (.044, .064, 0), seg=28); s.box((.030, .008, .0045), (.044, .083, 0), 'brass', bevel=.002)
            for a in (-1, 1):
                for b in (-1, 1): s.lathe([(.0036, 0), (.0036, .003), (0, .003)], 'brass', (.044 + a * .020, .0645, b * spread * .36), seg=10)
            for e in (-1, 1): s.lathe([(.0062, 0), (.0062, .006), (.0045, .010), (.0045, .013), (0, .013)], 'brass', (.060, .004, e * (spread / 2 + .017)), (0, 0, e), 12); s.bolt((.006, .031, e * spread * .5), (1, 0, 0), .010); s.bolt((.006, -.031, e * spread * .5), (1, 0, 0), .010)
            s.rod((.018, 0, -spread / 2 - .034), (.018, 0, spread / 2 + .034), .004, 'zinc', 10); s.box((.009, .040, .003), (.018, -.014, spread / 2 + .030), 'zinc', bevel=.0012); s.spring((.018, -.030, spread / 2 + .030), (.060, -.050, spread / 2 + .030), .0045, .0007, 12, 'zinc', 5)
            s.lathe([(.009, 0), (.009, .012), (.006, .014), (0, .014)], 'brass', (.066, .050, -.012), (1, .2, 0), 6, 20.) # the fuel's banjo bolt
    def strut_top(s, p, tilt=(0, 1, 0), r=.062):
        """Where a damper meets the body: plate, rubber, three studs and the big nut in the middle."""
        with s.at(p, orient(tilt)): s.lathe([(0, .002), (r * .42, .002), (r * .42, .006), (r * .5, .007), (r * .78, .007), (r, .003), (r, 0)][::-1], 'zinc', seg=36); s.lathe([(0, .012), (r * .30, .011), (r * .40, .006)][::-1], 'rubber', seg=28); s.bolt((0, .009, 0), a=.019, stud=.012); [s.bolt((math.cos(a) * r * .74, .006, math.sin(a) * r * .74), a=.012, stud=.007) for a in (.5, .5 + 2 * PI / 3, .5 + 4 * PI / 3)]
    def horn(s, p, d=(0, 0, 1), r=.042, m='black'): s.lathe([(0, -.030), (r * .4, -.030), (r * .45, -.012), (r * .9, -.008), (r, -.004), (r, .003), (r * .92, .006), (r * .5, .008), (r * .3, .004), (0, .005)], m, p, d, 32)
    def bottle(s, p, size, m='bottle', cap='black', level=.6): w, h, l = size; x, y, z = p; s.box((w, h, l), p, m, bevel=.012, seg=3); s.lathe([(.016, 0), (.016, .010), (.020, .011), (.020, .024), (.017, .027), (0, .027)], cap, (x, y + h / 2 - .003, z), seg=20)
