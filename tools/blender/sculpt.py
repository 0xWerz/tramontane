"""Soft and moulded things: padding, foam, leather over a frame, plastic out of a mould. They have no flat faces and no corners, so they are not built out of polygons but described by how far any point in space is from their surface, melted together, carved, and only then turned into triangles.
The directions the light uses come from the description itself, so a curve stays a curve however few triangles are left. Metres, game axes: x to the car's left, y up, z forwards."""
import bpy, math
import numpy as np, openvdb as vdb
f4 = np.float32; cl = np.clip; A = lambda v: np.asarray(v, f4)
def join(a, b, k=0.):
    """Two shapes as one; k: how wide the fillet where they meet."""
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def both(a, b, k=0.): return -join(-a, -b, k)
def less(a, b, k=0.): return -join(-a, b, k)
def step(a, b, x): t = cl((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def ln(v): return np.sqrt(np.einsum('...i,...i->...', v, v))
def box(p, c, h, r=0., R=None):
    """c: middle, h: half sizes with the rounding, R: its own axes as columns."""
    q = p - A(c); q = q @ A(R) if R is not None else q; q = np.abs(q) - (A(h) - r); return ln(np.maximum(q, 0)) + np.minimum(q.max(-1), 0) - r
def cone(p, a, b, ra, rb=None, r=0.):
    """A round bar from a to b, radius ra at a and rb at b, its rims rounded by r."""
    a, b = A(a), A(b); rb = ra if rb is None else rb; ax = b - a; L = float(np.linalg.norm(ax)); ax = ax / L; q = p - a; t = q @ ax; s = ln(q - t[..., None] * ax); k = (rb - ra) / L; w = (s - (ra + k * cl(t, 0, L)) + r) / math.sqrt(1 + k * k); e = np.abs(t - L / 2) - L / 2 + r; return np.sqrt(np.maximum(w, 0) ** 2 + np.maximum(e, 0) ** 2) + np.minimum(np.maximum(w, e), 0) - r
def poly(u, v, P):
    """Distance in a plane to a closed outline."""
    P = A(P); d = np.full(u.shape, 1e9, f4); s = np.ones(u.shape, f4); n = len(P)
    for i in range(n):
        ax, ay = P[i]; bx, by = P[i - 1]; ex, ey = bx - ax, by - ay; wx, wy = u - ax, v - ay; t = cl((wx * ex + wy * ey) / max(ex * ex + ey * ey, 1e-12), 0, 1); d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2); c1, c2, c3 = v >= ay, v < by, ex * wy > ey * wx; s = np.where((c1 & c2 & c3) | (~c1 & ~c2 & ~c3), -s, s)
    return s * np.sqrt(d)
def slab(d2, w, half, r=0.):
    """An outline (its distance d2) given thickness: w runs across, half is half of it, r rounds the rims."""
    a, b = d2 + r, np.abs(w) - half + r; return np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2) + np.minimum(np.maximum(a, b), 0) - r
def frame(u, v, hu, hv, r): a, b = np.abs(u) - hu + r, np.abs(v) - hv + r; return np.sqrt(np.maximum(a, 0) ** 2 + np.maximum(b, 0) ** 2) + np.minimum(np.maximum(a, b), 0) - r
def rope(p, C, r, flat=None):
    """Along a line of points; r: one radius or one for each point. Also gives how far along (0 to 1) every place is."""
    C = A(C); R = np.broadcast_to(A(r), (len(C),)); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; best = np.full(p.shape[:-1], 1e9, f4); along = np.zeros_like(best)
    for i in range(len(C) - 1): a, e = C[i], C[i + 1] - C[i]; q = p - a; t = cl(q @ e / max(float(e @ e), 1e-12), 0, 1); d = ln(q - t[..., None] * e) - (R[i] + (R[i + 1] - R[i]) * t); m = d < best; best = np.where(m, d, best); along = np.where(m, (L[i] + (L[i + 1] - L[i]) * t) / L[-1], along)
    return best, along
def slope(f, p, e):
    g = np.empty_like(p)
    for k in range(3): d = np.zeros(3, f4); d[k] = e; g[:, k] = f(p + d) - f(p - d)
    return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12)
def solid(f, lo, hi, step_=.003, tris=None, sharp=.25, keep=None):
    """The triangles of the surface f = 0 inside a box: corners and directions. tris: about how many to leave; keep(p): throw away the triangles whose middle is not wanted, before counting."""
    lo, hi, B = np.array(lo, float), np.array(hi, float), 8; n = (np.ceil((hi - lo) / step_ / B).astype(int) + 1) * B; grid = np.empty(n, f4); nb = n // B; I = np.stack(np.meshgrid(*[np.arange(k) for k in nb], indexing='ij'), -1).reshape(-1, 3); mid = np.concatenate([f((lo + (I[i:i + 400000] * B + (B - 1) / 2) * step_).astype(f4)) for i in range(0, len(I), 400000)]); near = np.abs(mid) < step_ * B * .87 * 1.35 + step_ * 3
    big = np.where(mid > 0, step_ * 3, -step_ * 3).astype(f4).reshape(nb); grid[:] = big.repeat(B, 0).repeat(B, 1).repeat(B, 2); o = np.stack(np.meshgrid(*[np.arange(B)] * 3, indexing='ij'), -1).reshape(-1, 3); K = I[near]
    for i in range(0, len(K), 3000): k = K[i:i + 3000]; q = (k[:, None] * B + o).reshape(-1, 3); v = f((lo + q * step_).astype(f4)); grid[q[:, 0], q[:, 1], q[:, 2]] = cl(v, -step_ * 3, step_ * 3)
    g = vdb.FloatGrid(step_ * 3); g.copyFromArray(grid); P, Q = g.convertToQuads(isovalue=0.); P = lo + np.asarray(P, float) * step_; Q = np.asarray(Q); T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    if keep is not None: T = T[keep(P[T].mean(1))]
    use, inv = np.unique(T, return_inverse=True); P, T = P[use], inv.reshape(-1, 3)
    if tris and len(T) > tris:
        me = bpy.data.meshes.new('t'); me.from_pydata(P.tolist(), [], T.tolist()); ob = bpy.data.objects.new('t', me); bpy.context.scene.collection.objects.link(ob); m = ob.modifiers.new('d', 'DECIMATE'); m.ratio = tris / len(T); m.use_collapse_triangulate = True; e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); P = np.zeros(len(e.vertices) * 3); e.vertices.foreach_get('co', P); P = P.reshape(-1, 3); T = np.zeros(len(e.loop_triangles) * 3, np.int32); e.loop_triangles.foreach_get('vertices', T); T = T.reshape(-1, 3); bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    p = P.astype(f4)
    for _ in range(2): p = p - slope(f, p, step_ * .5) * cl(f(p), -step_, step_)[:, None]
    N = slope(f, p, step_ * sharp); c = p[T]; nn = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]); bad = np.einsum('ij,ij->i', nn, N[T].sum(1)) < 0; T[bad] = T[bad][:, ::-1]; return p[T].reshape(-1, 3), N[T].reshape(-1, 3)
def hit(f, o, d, far=3.):
    """Where a straight line from o along d meets the surface, and the direction the surface faces there."""
    o, d = A(o), A(d) / np.linalg.norm(d); t = 0.
    for _ in range(200):
        v = float(f((o + d * t)[None])[0])
        if v < 2e-5 or t > far: break
        t += v * .8
    q = (o + d * t)[None]; return q[0].astype(float), slope(f, q, .0008)[0].astype(float)
