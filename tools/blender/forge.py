"""Shapes for wheels: solids whose joints are filled the way forged metal is, turned parts, and sheets. Axes: w outwards along the axle, a and b across it, metres."""
import numpy as np
from skimage.measure import marching_cubes
PI = np.pi; sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1)); lerp = lambda a, b, t: a + (b - a) * t
def join(a, b, k): h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)   # two solids, with the corner between them filled
def cut(a, b, k): return -join(-a, b, k)
def block(x, y, hx, hy, r): qx, qy = np.abs(x) - hx + r, np.abs(y) - hy + r; return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
def solid(face, lo, hi, h=.0011):
    lo, hi = np.array(lo), np.array(hi); n = np.ceil((hi - lo) / h).astype(int); ax = [lo[i] + np.arange(n[i]) * h for i in range(3)]; V = np.empty(n, np.float32)
    for i in range(n[0]): A, B = np.meshgrid(ax[1], ax[2], indexing='ij'); V[i] = face(np.full_like(A, ax[0][i]), A, B)
    p, t, _, _ = marching_cubes(V, 0., spacing=(h,) * 3); p = p + lo
    for _ in range(2): e = 2e-4; g = np.stack([face(*(p + np.eye(3)[k] * e).T) - face(*(p - np.eye(3)[k] * e).T) for k in range(3)], 1) / (2 * e); p = p - g * face(*p.T)[:, None] / np.maximum((g * g).sum(1, keepdims=True), .2)   # onto the true surface
    e = 7e-4; g = np.stack([face(*(p + np.eye(3)[k] * e).T) - face(*(p - np.eye(3)[k] * e).T) for k in range(3)], 1); g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
    c = p[t]; flat = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]); bad = np.einsum('ij,ij->i', flat, g[t].sum(1)) < 0; t[bad] = t[bad][:, ::-1]; return p, g, t
def sheet(P, N, U):
    a, b = P.shape[0] - 1, P.shape[1] - 1; i, j = np.meshgrid(np.arange(a), np.arange(b), indexing='ij'); k = np.stack([(i, j), (i + 1, j), (i + 1, j + 1), (i, j), (i + 1, j + 1), (i, j + 1)]).reshape(6, 2, -1).transpose(2, 0, 1).reshape(-1, 2); g = lambda X: X[k[:, 0], k[:, 1]]; p, n = g(P), g(N); t = p.reshape(-1, 3, 3); f = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); bad = np.repeat(np.einsum('ij,ij->i', f, n.reshape(-1, 3, 3).sum(1)) < 0, 3); o = np.arange(len(p)); o[bad] = o[bad] // 3 * 3 + 2 - o[bad] % 3; return p[o], n[o], g(U)[o]
def curve(q, n):
    """A smooth line through (w, r) points."""
    q = np.array(q, float); q = np.concatenate([[2 * q[0] - q[1]], q, [2 * q[-1] - q[-2]]]); o = []
    for i in range(1, len(q) - 2):
        for t in np.arange(n) / n: a, b, c, d = q[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(o + [q[-2]])
def lathe(prof, seg, out=1, around=1.):
    prof = np.asarray(prof, float); d = np.gradient(prof, axis=0); n = np.stack([-d[:, 1], d[:, 0]], 1) * out; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); th = np.linspace(0, 2 * PI, seg + 1); ca, sa = np.cos(th), np.sin(th); arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]); arc /= arc[-1]
    P = np.stack([np.tile(prof[:, 0], (seg + 1, 1)), np.outer(sa, prof[:, 1]), np.outer(ca, prof[:, 1])], -1); N = np.stack([np.tile(n[:, 0], (seg + 1, 1)), np.outer(sa, n[:, 1]), np.outer(ca, n[:, 1])], -1); U = np.stack(np.broadcast_arrays((th / (2 * PI) * around)[:, None], arc[None]), -1); return sheet(P, N, U)
def face_out(p, n, u, way):
    """Every triangle seen from the side it should be."""
    n = n.copy(); k = np.repeat((n * way(p)).reshape(-1, 3, 3).sum((1, 2)) < 0, 3); n[k] *= -1; t = p.reshape(-1, 3, 3); f = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); b = np.repeat(np.einsum('ij,ij->i', f, n.reshape(-1, 3, 3).sum(1)) < 0, 3); o = np.arange(len(p)); o[b] = o[b] // 3 * 3 + 2 - o[b] % 3; return p[o], n[o], u[o]

from forge_flat import flats, slab, weld, unslab
