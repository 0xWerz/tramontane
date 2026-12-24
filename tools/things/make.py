"""Builds what stands beside the coast road: the stone bus shelter, the road sign, the barrier, the rag on a post, the lighthouse with the keeper's house.
usage: blender -b --python make.py -- <out folder> [name ...]      writes <name>.npz for pack.py. Metres, y up, front towards +z."""
import bpy, bmesh, sys, os, math, random, numpy as np
from mathutils import Vector as V, Matrix, noise as N3; from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; OUT = a[0]; ONLY = a[1:]
# what a surface is made of; the same numbers as `thing` in geo.wgsl
LIME, STONE, WOOD, SLATE, IRON, RED, WORDS, ZINC, CLOTH, PANE, LENS, FLOOR, WHITE, GRASS, WALL = range(15)
class Build:
    def __init__(s, seed): s.P, s.F, s.K, s.U, s.L, s.S = [], [], [], [], [], []; s.R = random.Random(seed); s.parts = {}; s.reach = 1.5
    def add(s, bm, kind, light=.5, uv=None, smooth=True, scale=2.1, off=None):
        """takes a bmesh in game axes (y up); every face gets corners of its own unless it is smooth"""
        bm.normal_update(); off = off or (s.R.random() * 9, s.R.random() * 9); lay = bm.loops.layers.uv.active; seen = {}
        for f in bm.faces:
            ids = []; n = f.normal; ax = max(range(3), key=lambda k: abs(n[k]))
            for l in f.loops:
                p = l.vert.co; q = (l[lay].uv[:] if lay else (p.z, p.y) if ax == 0 else (p.x, p.z) if ax == 1 else (p.x, p.y)); u = q if lay else (q[0] / scale + off[0], q[1] / scale + off[1]); m = l.vert.normal if smooth else n; key = (l.vert.index, ax, round(u[0], 4), round(u[1], 4)) if smooth else None
                if key is None or key not in seen: s.P.append(p[:]); s.K.append(kind); s.U.append(u); s.L.append(light); s.S.append(m[:]); i = len(s.P) - 1; seen[key] = i
                else: i = seen[key]
                ids.append(i)
            for k in range(1, len(ids) - 1): s.F.append((ids[0], ids[k], ids[k + 1]))
        bm.free()
    def mark(s, name): s.parts[name] = [len(s.P), len(s.F)]
    def end(s, name): a = s.parts[name]; s.parts[name] = [a[0], len(s.P) - a[0], a[1], len(s.F) - a[1]]
    def save(s, name):
        P, F = np.array(s.P, 'f4'), np.array(s.F, 'i4'); T = BVHTree.FromPolygons(P.tolist(), F.tolist()); S = np.array(s.S, 'f4'); S /= np.linalg.norm(S, axis=1, keepdims=True).clip(1e-6); r = np.random.default_rng(3); D = r.normal(size=(40, 3)); D /= np.linalg.norm(D, axis=1, keepdims=True); A = np.ones(len(P), 'f4'); memo = {}
        for i, (p, n) in enumerate(zip(P, S)):
            key = (*np.round(p, 2), *np.round(n, 1)); 
            if key in memo: A[i] = memo[key]; continue
            d = D * np.sign(D @ n)[:, None]; o = V((p + n * .015).tolist()); w = 0.; g = 0.
            for q in d: c = float(q @ n); w += c; g += c * (T.ray_cast(o, V(q.tolist()), s.reach)[0] is None)
            A[i] = memo[key] = g / max(w, 1e-6)
        np.savez(f'{OUT}/{name}.npz', P=P, N=S, F=F, K=np.array(s.K, 'u1'), U=np.array(s.U, 'f4'), L=np.array(s.L, 'f4'), A=A, parts=np.array(repr(s.parts))); print('DONE', name, len(P), 'points', len(F), 'triangles', s.parts, 'size', P.min(0).round(2).tolist(), P.max(0).round(2).tolist(), flush=True)
    # ---- shapes
    def box(s, lo, hi, kind, bevel=.008, light=.5, jitter=0., seg=1, turn=None, scale=2.1):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.); c = [(p + q) / 2 for p, q in zip(lo, hi)]; e = [q - p for p, q in zip(lo, hi)]
        for v in bm.verts: v.co = V([v.co[k] * e[k] + (s.R.random() - .5) * jitter * min(e) for k in range(3)])
        if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(e) * .3), segments=seg, profile=.5, affect='EDGES')
        if turn: bm.transform(turn.to_4x4())
        bmesh.ops.translate(bm, verts=bm.verts, vec=c); s.add(bm, kind, light, smooth=False, scale=scale)
    def rod(s, p, q, r0, r1, kind, seg=10, light=.5, caps=True):
        p, q = V(p), V(q); bm = bmesh.new(); d = q - p; bmesh.ops.create_cone(bm, cap_ends=caps, segments=seg, radius1=r0, radius2=r1, depth=d.length); bm.transform(Matrix.Translation((p + q) / 2) @ V((0, 0, 1)).rotation_difference(d).to_matrix().to_4x4()); s.add(bm, kind, light)
    def turned(s, prof, kind, seg=48, light=.5, c=(0, 0), a0=0., a1=2 * math.pi):
        """a shape turned on a lathe: list of (radius, height)"""
        bm = bmesh.new(); lay = bm.loops.layers.uv.new('u'); rows = []; run = 0; full = abs(a1 - a0 - 2 * math.pi) < 1e-6
        for i, (r, h) in enumerate(prof):
            if i: run += math.hypot(r - prof[i - 1][0], h - prof[i - 1][1])
            rows.append(([bm.verts.new((c[0] + math.sin(a0 + (a1 - a0) * k / seg) * r, h, c[1] + math.cos(a0 + (a1 - a0) * k / seg) * r)) for k in range(seg if full else seg + 1)], run))
        R0 = max(r for r, _ in prof)
        for (r, u), (q, w) in zip(rows, rows[1:]):
            for k in range(seg):
                j = (k + 1) % len(r); f = bm.faces.new((r[k], r[j], q[j], q[k])); 
                for l, (x, y) in zip(f.loops, ((k, u), (k + 1, u), (k + 1, w), (k, w))): l[lay].uv = (x / seg * (a1 - a0) * R0 / 2.1, y / 2.1)
        s.add(bm, kind, light)
    def stones(s, x0, x1, y0, y1, z0, z1, out, hole=None, top=None, size=1., kind=STONE):
        """a wall of single stones laid in courses, both faces, between two planes; `out` is 0 when it runs along x and 2 when it runs along z"""
        R = s.R; y = y0
        while y < y1 - .02:
            h = min(R.uniform(.12, .25) * size, y1 - y); h = y1 - y if y1 - y - h < .08 else h
            for face in (0, 1):
                x = x0 + R.uniform(-.2, 0)
                while x < x1 - .01:
                    w = R.uniform(.18, .52) * size; a, b = max(x, x0), min(x + w, x1); x += w
                    if b - a < .05: continue
                    m = (a + b) / 2; t = y + h
                    if top and t > top(m): t = top(m)
                    if t - y < .04 or hole and hole(m, y + h / 2): continue
                    d = (z1 - z0) * R.uniform(.50, .54); lo, hi = (z0 - R.uniform(0, .022), z0 + d) if face == 0 else (z1 - d, z1 + R.uniform(0, .022)); g = .007; A = [a + g, y + g, lo]; B = [b - g, t - g, hi]
                    if out == 2: A, B = [A[2], A[1], A[0]], [B[2], B[1], B[0]]
                    s.box(A, B, kind, bevel=R.uniform(.012, .03), light=R.uniform(.30, .72), jitter=.10)
            y += h
        # what shows between them
        A, B = [x0 + .03, y0, z0 + .03], [x1 - .03, y1 if not top else min(top(x0), top(x1)) - .03, z1 - .03]
        if out == 2: A, B = [A[2], A[1], A[0]], [B[2], B[1], B[0]]
        if not hole: s.box(A, B, kind, bevel=0, light=.12)
    def wall(s, lo, hi, step=.14, push=.022, top=None, skip=(), seed=0.):
        """a dry-stone wall as one body: the stones and the joints between them come from a scan, the uneven outline is real. `top`: how high it is at each z (or x)"""
        lo, hi = V(lo), V(hi); q = lambda p: V((N3.noise(V((p.x * 2.3 + seed, p.y * 2.7, p.z * 2.3))), .3 * N3.noise(V((p.x * 3 + 7, p.y * 3, p.z * 3 + seed))), N3.noise(V((p.x * 2.3, p.y * 2.7 + 5, p.z * 2.3 + seed))))) * push * 1.6
        for ax in range(3):
            u, v = [k for k in range(3) if k != ax]
            for sd in (0, 1):
                if (ax, sd) in skip or (ax == 1 and sd == 0): continue
                nu, nv = max(1, round((hi[u] - lo[u]) / step)), max(1, round((hi[v] - lo[v]) / step)); bm = bmesh.new(); lay = bm.loops.layers.uv.new('u'); g = []
                for j in range(nv + 1):
                    row = []
                    for i in range(nu + 1):
                        p = V((0, 0, 0)); p[ax] = hi[ax] if sd else lo[ax]; p[u] = lo[u] + (hi[u] - lo[u]) * i / nu; p[v] = lo[v] + (hi[v] - lo[v]) * j / nv
                        if top: p.y = lo.y + (p.y - lo.y) * (top(p) - lo.y) / (hi.y - lo.y)
                        row.append((bm.verts.new(p + q(p)), p))
                    g.append(row)
                for j in range(nv):
                    for i in range(nu):
                        c = [g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]]; f = bm.faces.new([a for a, _ in c])
                        for l, (_, p) in zip(f.loops, c): l[lay].uv = ((p.z if ax == 0 else p.x) / 2.1 + seed, (p.y if ax != 1 else p.z) / 2.1 + (.31 if ax == 1 else 0))
                bm.normal_update(); n = sum((f.normal for f in bm.faces), V()); 
                if (n[ax] > 0) != bool(sd): bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
                s.add(bm, WALL, .5)
    def quoins(s, x, z, sx, sz, y0, y1, a=.40, b=.21):
        """the big squared stones that hold a corner, laid the long way round in turns"""
        R = s.R; y = y0; k = 0
        while y < y1 - .10:
            h = min(R.uniform(.20, .30), y1 - y); A, B = (a, b) if k % 2 else (b, a); A *= R.uniform(.88, 1.1); B *= R.uniform(.9, 1.1); o = R.uniform(.004, .016); lo = [min(x + sx * o, x - sx * A), y + .006, min(z + sz * o, z - sz * B)]; hi = [max(x + sx * o, x - sx * A), y + h - .006, max(z + sz * o, z - sz * B)]; s.box(lo, hi, STONE, bevel=R.uniform(.014, .024), light=R.uniform(.25, .75), jitter=.035, seg=2); y += h; k += 1
    def slates(s, w, a, b, over=.10, step=.21, thick=.011, wide=.26):
        """rows of slates from the eaves (a) up to the ridge (b), each point given as (y, z), centred on x = 0"""
        R = s.R; a, b = V((0, *a)), V((0, *b)); L = (b - a).length; d = (b - a) / L; n = V((0, d.z, -d.y)); n = -n if n.y < 0 else n; rows = int(L / step) + 1
        for i in range(rows):
            x = -w / 2 - (wide / 2 if i % 2 else 0)
            while x < w / 2:
                g = R.uniform(.92, 1.0) * wide; l, r = max(x, -w / 2), min(x + g, w / 2); x += g + .004
                if r - l < .06: continue
                t0 = i * step - over + R.uniform(-.012, .012); t1 = min(t0 + step * 1.9, L + .02); tilt = R.uniform(.012, .020); q = []; slip = R.random() < .015
                for (u, t, h) in ((l, t0, tilt + thick), (r, t0, tilt + thick + R.uniform(-.004, .006)), (r, t1, thick * .5), (l, t1, thick * .5)): q.append(a + d * t + n * h + V((u + (.03 if slip else 0), 0, 0)))
                bm = bmesh.new(); up = [bm.verts.new(p) for p in q]; lo = [bm.verts.new(p - n * thick) for p in q]; bm.faces.new(up); bm.faces.new(lo[::-1])
                for k in range(4): bm.faces.new((up[k], lo[k], lo[(k + 1) % 4], up[(k + 1) % 4]))
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); s.add(bm, SLATE, R.uniform(.25, .75), smooth=False)
    def card(s, pts, uv, kind, light=.5):
        bm = bmesh.new(); lay = bm.loops.layers.uv.new('u'); f = bm.faces.new([bm.verts.new(p) for p in pts])
        for l, u in zip(f.loops, uv): l[lay].uv = u
        s.add(bm, kind, light, smooth=False)
def shelter():
    """Three walls and a lintel, open to the road. A bench along the back, and on the plaster above it somebody has kept count."""
    b = Build(11); R = b.R; W, D, H0, H1, T = 3.5, 2.05, 2.62, 2.12, .42; top = lambda z: H1 + (H0 - H1) * (z + D / 2) / D
    x0, x1, z0, z1 = -W / 2, W / 2, -D / 2, D / 2; b.wall((x0, -.5, z0), (x1, H1 - .02, z0 + T), seed=.1); [b.wall((x, -.5, z0 + .02), (x + T, H0, z1), top=lambda p: top(p.z) - .02 if p.y > 0 else p.y, seed=.3 + k * .2) for k, x in enumerate((x0, x1 - T))]
    [b.wall((x, -.5, z1 - T), (x + .34, 2.02, z1), seed=.7 + k * .2) for k, x in enumerate((x0 + T - .02, x1 - T - .32))]; b.wall((x0 + .02, 2.27, z1 - T + .01), (x1 - .02, H0 - .01, z1 - .005), seed=.55); b.box((x0 + .06, 2.02, z1 - T + .03), (x1 - .06, 2.27, z1 + .012), WOOD, bevel=.018, jitter=.05, light=.38)
    [b.quoins(sx * W / 2, sz * D / 2, sx, sz, -.4, 2.25 if sz > 0 else H1 - .05) for sx in (-1, 1) for sz in (-1, 1)]; [b.quoins(s * (W / 2 - T - .32), z1, -s, 1, -.4, 2.01, a=.27, b=.20) for s in (-1, 1)]
    b.slates(W + .34, (H0 + .03 + .05, D / 2 + .16), (H1 + .03 - .05, -D / 2 - .16)[0:2], over=0.) if False else b.slates(W + .34, (H1 - .02, -D / 2 - .20), (H0 + .06, D / 2 + .18), over=0.); b.box((-W / 2 - .10, H1 - .06, -D / 2 - .10), (-W / 2 - .02, H1 - .0, -D / 2), WOOD)
    for x in np.linspace(-W / 2 + .5, W / 2 - .5, 5): bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.); [setattr(v, 'co', V((x + v.co.x * .08, top(v.co.z * (D + .1)) - .055 + v.co.y * .10, v.co.z * (D + .1)))) for v in bm.verts]; b.add(bm, WOOD, .3, smooth=False) # rafters
    bm = bmesh.new(); q = [bm.verts.new((x, top(z) + .0, z)) for x, z in ((-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2), (-W / 2, D / 2))]; bm.faces.new(q); b.add(bm, WOOD, .22, smooth=False)
    b.box((-W / 2 + .1, -.30, -D / 2 + .1), (W / 2 - .1, .035, D / 2 + .28), FLOOR, bevel=.02, jitter=.02); xi, zi = W / 2 - T, -D / 2 + T
    for i, z in enumerate((zi + .07, zi + .20, zi + .33)): b.box((-xi + .02, .44 + R.uniform(-.003, .003), z - .058), (xi - .02, .482 + R.uniform(-.003, .003), z + .058), WOOD, bevel=.006, light=.50 + .08 * i, jitter=.03)
    [b.box((x - .05, .03, zi + .03), (x + .05, .44, zi + .34), WOOD, bevel=.01, light=.35) for x in (-1.05, 0, 1.05)]
    # limewashed inside, worn to the stone lower down; the count is on it
    n = 26; m = 14; bm = bmesh.new(); lay = bm.loops.layers.uv.new('u'); g = [[bm.verts.new((-xi + 2 * xi * i / n, .50 + 1.52 * j / m, zi + .030 + .010 * N3.noise(V((i * .5, j * .5, 2))))) for i in range(n + 1)] for j in range(m + 1)]
    for j in range(m):
        for i in range(n):
            f = bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
            for l, (u, v) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[lay].uv = (u / n, v / m)
    b.add(bm, WORDS, 1.); b.save('shelter')
def sign():
    """An enamel plate on two iron posts. Somebody hit one corner of it, long ago."""
    b = Build(5); [b.rod((x, -.6, 0), (x, 2.36, 0), .032, .032, IRON, 12) for x in (-.62, .62)]; [b.turned([(.0, 2.40), (.026, 2.392), (.036, 2.37), (.036, 2.35)], IRON, 12, c=(x, 0)) for x in (-.62, .62)]
    W, H, y0, z = 1.72, .54, 1.72, .050; n, m = 34, 12; bent = lambda x, y: -.115 * max(0, (x / (W / 2) - .55) / .45) ** 1.6 * max(0, 1 - (y - y0) / .40) ** 1.2 + .0035 * N3.noise(V((x * 3, y * 3, 1)))
    b.mark('face'); bm = bmesh.new(); lay = bm.loops.layers.uv.new('u'); g = [[bm.verts.new((-W / 2 + W * i / n, y0 + H * j / m, z + bent(-W / 2 + W * i / n, y0 + H * j / m))) for i in range(n + 1)] for j in range(m + 1)]
    for j in range(m):
        for i in range(n):
            f = bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i]))
            for l, (u, v) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[lay].uv = (u / n, v / m)
    b.add(bm, WORDS, 0.); b.end('face'); bm = bmesh.new(); g = [[bm.verts.new((-W / 2 + W * i / n, y0 + H * j / m, z - .004 + bent(-W / 2 + W * i / n, y0 + H * j / m))) for i in range(n + 1)] for j in range(m + 1)]
    [bm.faces.new((g[j][i], g[j + 1][i], g[j + 1][i + 1], g[j][i + 1])) for j in range(m) for i in range(n)]; b.add(bm, ZINC, .5)
    for y in (y0 + .10, y0 + H - .10): b.box((-W / 2 + .06, y - .018, .026), (W / 2 - .30, y + .018, .044), ZINC, bevel=.004); [b.rod((x, y, -.036), (x, y, z + .008), .006, .006, ZINC, 6) for x in (-.62, .62)]
    b.save('sign')
def barrier():
    """A red and white pole across the old road to the light. The pole is a piece of its own, so that it can lie open."""
    b = Build(7); b.box((-.17, -.5, -.17), (.17, .10, .17), FLOOR, bevel=.02); [b.box((x - .012, .08, -.09), (x + .012, 1.16, .09), IRON, bevel=.004) for x in (-.09, .09)]; b.rod((-.12, 1.05, 0), (.12, 1.05, 0), .022, .022, ZINC, 10); b.box((5.93, -.5, -.05), (6.03, .98, .05), IRON, bevel=.01); [b.box((5.90, .98, s * .07 - .008), (6.06, 1.12, s * .07 + .008), IRON, bevel=.003) for s in (-1, 1)]
    b.mark('pole'); n = 12; [b.rod((-.9 + i * 7.0 / n, 1.05, 0), (-.9 + (i + 1) * 7.0 / n, 1.05, 0), .052 - .0012 * i, .052 - .0012 * (i + 1), RED if i % 2 else WHITE, 12, caps=i in (0, n - 1)) for i in range(n)]; b.box((-1.32, .86, -.13), (-.86, 1.24, .13), IRON, bevel=.02)
    bm = bmesh.new(); lay = bm.loops.layers.uv.new('u'); f = bm.faces.new([bm.verts.new(p) for p in ((2.35, .74, .066), (3.55, .74, .066), (3.55, 1.0, .066), (2.35, 1.0, .066))]); [setattr(l[lay], 'uv', u) for l, u in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1)))]; b.add(bm, WORDS, 0., smooth=False); b.box((2.35, .74, .055), (3.55, 1.0, .064), ZINC, bevel=0); b.end('pole'); b.save('barrier')
def rag():
    """A strip torn from a shirt, knotted round a roadside post with a small tin under the knot. The ends fly: the further from the knot (light), the more."""
    b = Build(9); y = .90
    for k in range(2): b.turned([(.066 + .004 * math.sin(i * 1.3 + k), y - .035 + .05 * k + i * .011) for i in range(5)], CLOTH, 14, light=0.)
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=.034); [setattr(v, 'co', V((v.co.x * 1.2, v.co.y + y + .01, v.co.z + .075)) * (1 + 0)) for v in bm.verts]; b.add(bm, CLOTH, 0.)
    for k, (L, w, s) in enumerate(((.62, .075, 1), (.44, .06, -1))):
        bm = bmesh.new(); lay = bm.loops.layers.uv.new('u'); n = 18; rows = [[bm.verts.new((s * .02 + .03 * s * i / n + .012 * math.sin(i * .7 + k), y - L * i / n * .92 + (j - 1) * 0, .085 + .05 * math.sin(i / n * 3) + (j - 1) * w / 2)) for j in range(3)] for i in range(n + 1)]; light = []
        for i in range(n):
            for j in range(2):
                for flip in (0, 1):
                    q = [rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]]; 
                    if flip: continue
                    f = bm.faces.new(q); [setattr(l[lay], 'uv', (u / n, v / 2)) for l, (u, v) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)))]
        at = len(b.P); b.add(bm, CLOTH, 0.); 
        for i in range(at, len(b.P)): b.L[i] = b.U[i][0]
    b.box((-.052, y - .16, .066), (.052, y - .085, .092), ZINC, bevel=.006); b.save('rag')
def light():
    """The lighthouse and the house beside it. Twenty-three metres of whitewashed stone; six small windows follow the stairs up."""
    b = Build(21); b.reach = 5.; R = b.R; H = 18.6; rad = lambda y: 3.05 - .95 * (y / H) ** .85
    b.turned([(3.62, -3.0), (3.62, .30), (3.50, .42), (3.18, .48)], STONE, 40, .55); b.turned([(rad(y), y) for y in np.linspace(.40, H, 30)], LIME, 64, .6)
    # the head of the tower: corbels, the gallery and its railing
    b.turned([(rad(H), H - .05), (rad(H) + .10, H + .02), (rad(H) + .16, H + .22), (rad(H) + .52, H + .55), (rad(H) + .60, H + .60), (rad(H) + .60, H + .84), (1.2, H + .86)], LIME, 64, .55); G = H + .86; rr = rad(H) + .50
    for k in range(20): t = k / 20 * 2 * math.pi; b.rod((math.sin(t) * rr, G - .05, math.cos(t) * rr), (math.sin(t) * rr, G + 1.05, math.cos(t) * rr), .018, .018, IRON, 6)
    for y in (.38, .72, 1.05): n = 40; [b.rod((math.sin(i / n * 2 * math.pi) * rr, G + y, math.cos(i / n * 2 * math.pi) * rr), (math.sin((i + 1) / n * 2 * math.pi) * rr, G + y, math.cos((i + 1) / n * 2 * math.pi) * rr), .015 if y < 1 else .024, .015 if y < 1 else .024, IRON, 6, caps=False) for i in range(n)]
    b.turned([(1.62, G - .05), (1.62, G + .72), (1.68, G + .76), (1.68, G + .84), (1.56, G + .86)], IRON, 32, .5); L0, L1 = G + .86, G + 3.05
    b.mark('glass'); b.turned([(1.55, L0), (1.55, L1)], PANE, 16, 0.); b.end('glass')
    for k in range(16): # slanting bars, as old lanterns have
        t = k / 16 * 2 * math.pi
        for s in (1, -1): q = [(math.sin(t + s * u * 2 * math.pi / 16 * 2) * 1.565, L0 + (L1 - L0) * u, math.cos(t + s * u * 2 * math.pi / 16 * 2) * 1.565) for u in (0, .5, 1)]; [b.rod(q[i], q[i + 1], .021, .021, IRON, 5, caps=False) for i in (0, 1)]
    b.turned([(1.60, L1 - .03), (1.86, L1), (1.86, L1 + .10), (1.70, L1 + .16), (1.62, L1 + .34), (1.36, L1 + .78), (.92, L1 + 1.12), (.42, L1 + 1.30), (.30, L1 + 1.34), (.30, L1 + 1.62), (.40, L1 + 1.66), (.36, L1 + 1.84), (.10, L1 + 1.96), (.0, L1 + 1.97)], IRON, 32, .42); b.rod((0, L1 + 1.9, 0), (0, L1 + 3.3, 0), .018, .008, IRON, 6)
    # the lens: rings of glass round where the lamp is
    b.turned([(.55, G), (.42, G + .1), (.36, G + .8), (.62, L0 + .12), (.62, L0 + .18), (.0, L0 + .19)], IRON, 20, .4); b.mark('lens'); rings = []
    for i in range(13): u = (i - 6) / 6; y = L0 + 1.08 + u * .80; r = .60 * math.sqrt(max(.08, 1 - (abs(u) * .93) ** 2.2)); rings += [(r, y - .055), (r + .045, y), (r, y + .055)]
    b.turned(rings, LENS, 28, .5); b.end('lens')
    def window(t, y, w, h, name):
        r = rad(y) ; c = V((math.sin(t), 0, math.cos(t))); s = V((math.cos(t), 0, -math.sin(t))); at = lambda x, yy, d: c * (r + d) + s * x + V((0, yy, 0)); m = Matrix((s, V((0, 1, 0)), c)).transposed()
        for lo, hi, k in (((-w / 2 - .13, -.12, -.18), (w / 2 + .13, 0, .09), STONE), ((-w / 2 - .13, 0, -.18), (-w / 2, h, .045), STONE), ((w / 2, 0, -.18), (w / 2 + .13, h, .045), STONE), ((-w / 2 - .16, h, -.18), (w / 2 + .16, h + .16, .06), STONE), ((-.018, 0, -.03), (.018, h, .0), WHITE), ((-w / 2, h * .5 - .018, -.03), (w / 2, h * .5 + .018, .0), WHITE)):
            bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.); [setattr(v, 'co', V([lo[i] + (hi[i] - lo[i]) * (v.co[i] + .5) for i in range(3)])) for v in bm.verts]; bmesh.ops.bevel(bm, geom=bm.edges[:], offset=.010, segments=1, affect='EDGES'); bm.transform(Matrix.Translation(c * r + V((0, y, 0))) @ m.to_4x4()); b.add(bm, k, .5, smooth=False)
        b.mark(name); b.card([at(-w / 2, y, .004), at(w / 2, y, .004), at(w / 2, y + h, .004), at(-w / 2, y + h, .004)], ((0, 0), (1, 0), (1, 1), (0, 1)), PANE, 0.); b.end(name)
    for i in range(6): window(.35 + i * 1.02 - 1.7, 3.4 + i * 2.55, .52, .92, f'w{i}')
    # the door, up two steps
    t = 0.; r = rad(.5); [b.box((-.95 - .25 * k, -.4, r - .2), (.95 + .25 * k, .48 - .17 * k, r + .55 + .34 * k), STONE, bevel=.02, light=.6) for k in range(2)]; [b.box(q0, q1, STONE, bevel=.02, light=.62) for q0, q1 in (((-.72, .48, r - .35), (-.50, 2.62, r + .12)), ((.50, .48, r - .35), (.72, 2.62, r + .12)), ((-.80, 2.62, r - .5), (.80, 2.90, r + .16)))]
    for i in range(5): b.box((-.50 + i * .2, .48, r - .02), (-.305 + i * .2, 2.62, r + .025), RED, bevel=.006, light=.40 + .06 * (i % 2)); 
    b.rod((.36, 1.45, r + .02), (.36, 1.45, r + .075), .022, .022, IRON, 8); [b.box((-.48, y, r + .02), (.34, y + .05, r + .034), IRON, bevel=.004) for y in (.86, 2.14)]; b.mark('fan'); b.end('fan')
    # the keeper's house
    cx, cz, W, D, h, up = 7.6, .4, 8.6, 5.0, 2.75, 2.05; z0, z1, x0, x1 = cz - D / 2, cz + D / 2, cx - W / 2, cx + W / 2
    bm = bmesh.new(); wall = [bm.verts.new(p) for p in ((x0, -2, z0), (x1, -2, z0), (x1, -2, z1), (x0, -2, z1), (x0, h, z0), (x1, h, z0), (x1, h, z1), (x0, h, z1))]; g0, g1 = bm.verts.new((x0, h + up, cz)), bm.verts.new((x1, h + up, cz)); [bm.faces.new([wall[i] for i in q]) for q in ((1, 0, 4, 5), (3, 2, 6, 7))]; bm.faces.new((wall[0], wall[3], wall[7], g0, wall[4])); bm.faces.new((wall[2], wall[1], wall[5], g1, wall[6]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=9, use_grid_fill=True); b.add(bm, LIME, .55, smooth=False)
    b.box((x0 - .07, -2, z0 - .07), (x1 + .07, .38, z1 + .07), STONE, bevel=.03, light=.5); keep = len(b.P)
    for s in (1, -1): c = Build(31 + s); c.slates(W + .5, (h - .16, D / 2 + .34), (h + up + .03, 0.), over=.0, step=.24, wide=.30); base = len(b.P); b.P += [(p[0] + cx, p[1], p[2] * s + cz) for p in c.P]; b.S += [(n[0], n[1], n[2] * s) for n in c.S]; b.F += [tuple(i + base for i in (f if s > 0 else f[::-1])) for f in c.F]; b.K += c.K; b.U += c.U; b.L += c.L
    [b.box((x - .10, h + up - .02, cz - .13), (x + .42, h + up + .10, cz + .13), SLATE, bevel=.03, light=.4) for x in np.arange(x0 - .2, x1 - .1, .5)]
    for x in (x0 + .45, x1 - .55): b.stones(x - .42, x + .42, h + up - .9, h + up + .95, cz - .32, cz + .32, 0, size=.8); b.box((x - .50, h + up + .95, cz - .40), (x + .50, h + up + 1.05, cz + .40), STONE, bevel=.02); b.turned([(.15, h + up + 1.0), (.13, h + up + 1.42), (.16, h + up + 1.46), (.10, h + up + 1.46)], RED, 14, .3, c=(x, cz))
    def pane(x, y, w, hh, f, name):
        z = z1 if f > 0 else z0; o = lambda a0, a1, b0, b1, d0, d1, k, l=.5: b.box((a0, b0, min(z + f * d0, z + f * d1)), (a1, b1, max(z + f * d0, z + f * d1)), k, bevel=.008, light=l)
        o(x - w / 2 - .13, x + w / 2 + .13, y - .13, y, -.10, .09, STONE); o(x - w / 2 - .10, x + w / 2 + .10, y + hh, y + hh + .15, -.10, .04, STONE); [o(x + s * (w / 2 + .05) - .05, x + s * (w / 2 + .05) + .05, y, y + hh, -.10, .03, STONE) for s in (1, -1)]; [o(x - w / 2 + k * w / 2 - .02, x - w / 2 + k * w / 2 + .02, y, y + hh, -.02, .020, WHITE) for k in (0, 1, 2)]; [o(x - w / 2, x + w / 2, y + q * hh - .02, y + q * hh + .02, -.02, .020, WHITE) for q in (0, .5, 1)]
        b.mark(name); q = [(x - w / 2, y, z + f * .006), (x + w / 2, y, z + f * .006), (x + w / 2, y + hh, z + f * .006), (x - w / 2, y + hh, z + f * .006)]; b.card(q if f > 0 else [q[1], q[0], q[3], q[2]], ((0, 0), (1, 0), (1, 1), (0, 1)), PANE, 0.); b.end(name)
    pane(cx - 2.6, 1.0, .95, 1.2, 1, 'h0'); pane(cx + 2.6, 1.0, .95, 1.2, 1, 'h1'); pane(cx - 1.6, 1.0, .85, 1.1, -1, 'h2'); pane(cx + 1.9, 1.0, .85, 1.1, -1, 'h3')
    for i in range(5): b.box((cx - .45 + i * .18, .30, z1 - .01), (cx - .275 + i * .18, 2.25, z1 + .03), RED, bevel=.006, light=.42 + .07 * (i % 2))
    b.box((cx - .62, 2.25, z1 - .1), (cx + .62, 2.45, z1 + .10), STONE, bevel=.015); [b.box((cx + s * .53 - .08, .3, z1 - .1), (cx + s * .53 + .08, 2.25, z1 + .06), STONE, bevel=.012) for s in (1, -1)]; b.box((cx - .9, -.3, z1 - .1), (cx + .9, .28, z1 + .62), STONE, bevel=.02, light=.6)
    # a bench against the wall, and the low wall round the yard
    [b.box((cx + 3.55 - .75, .72 + k * 0, z1 + .16 + k * .13), (cx + 3.55 + .75, .76, z1 + .28 + k * .13), WOOD, bevel=.006, light=.5) for k in range(3)] and [b.box((cx + 3.55 + s * .6 - .05, .0, z1 + .16), (cx + 3.55 + s * .6 + .05, .72, z1 + .52), WOOD, bevel=.008, light=.4) for s in (1, -1)]
    # the yard: a low whitewashed wall with a rounded top, open towards the road
    def low(p, q):
        p, q = V((p[0], 0, p[1])), V((q[0], 0, q[1])); L = (q - p).length; d = (q - p) / L; o = V((d.z, 0, -d.x)); n = int(L / .55); ring = [(-.24, -1.6), (-.23, .0), (-.215, .55), (-.20, .74), (-.13, .86), (0., .905), (.13, .86), (.20, .74), (.215, .55), (.23, .0), (.24, -1.6)]
        bm = bmesh.new(); rows = [[bm.verts.new(p + d * (L * i / n) + o * (x + .022 * N3.noise(V((p.x + i * .43, h * 2.1, x * 4 + p.z)))) + V((0, h + .03 * N3.noise(V((i * .31, p.x, 3))), 0))) for x, h in ring] for i in range(n + 1)]
        [bm.faces.new((a[k], a[k + 1], c[k + 1], c[k])) for a, c in zip(rows, rows[1:]) for k in range(len(ring) - 1)]; bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); b.add(bm, LIME, .5)
    low((-9.2, -7.2), (17.2, -7.2)); low((-9.0, -7.4), (-9.0, 9.6)); low((17.0, -7.4), (17.0, 9.6)); low((-9.2, 9.4), (-3.4, 9.4)); low((4.2, 9.4), (17.2, 9.4)); [(b.box((x - .30, -1.6, 9.1), (x + .30, 1.32, 9.7), LIME, bevel=.03), b.box((x - .36, 1.32, 9.04), (x + .36, 1.42, 9.76), STONE, bevel=.03)) for x in (-3.4, 4.2)]
    b.save('light')
def lantern():
    """A storm lantern, for the shelter's bench and the keeper's step."""
    b = Build(3); b.turned([(.0, .0), (.075, .0), (.078, .03), (.06, .045), (.045, .05)], IRON, 18, .4); b.turned([(.042, .055), (.060, .10), (.060, .13), (.040, .19)], PANE, 16, 0.); b.turned([(.045, .19), (.050, .20), (.030, .235), (.034, .25), (.0, .26)], IRON, 18, .4); n = 12; [b.rod((math.cos(i / n * math.pi) * .085, .05 + (.27 * math.sin(i / n * math.pi)), 0), (math.cos((i + 1) / n * math.pi) * .085, .05 + (.27 * math.sin((i + 1) / n * math.pi)), 0), .003, .003, IRON, 5) for i in range(n)]; b.save('lantern')
os.makedirs(OUT, exist_ok=True)
for f in (shelter, sign, barrier, rag, light):
    if not ONLY or f.__name__ in ONLY: f()
