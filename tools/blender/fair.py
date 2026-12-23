"""Makes painted metal run true. The directions a surface faces, as the model has them, wander by a degree or two from point to point: too little to see in the shape, but a reflection doubles it, and the mirrored horizon comes out lumpy.
A pressed panel curves evenly. So round every point the directions of its neighbours are fitted with a plane (they change steadily as you move along the metal), leaving out whatever lies past a crease."""
import numpy as np
from scipy.spatial import cKDTree
def fair(p, n, reach=.035, crease=3., rounds=2, most=64):
    """p, n: places and directions of triangle corners, three to a triangle. Returns better directions; the shape is not touched."""
    q = np.round(np.concatenate([p * 10000, n * 40], 1)).astype(np.int32); _, first, iv = np.unique(q, axis=0, return_index=True, return_inverse=True); iv = iv.reshape(-1); X = p[first].astype(np.float64); N = n[first].astype(np.float64); N /= np.linalg.norm(N, axis=1, keepdims=True); O = N.copy()
    t = p.reshape(-1, 3, 3); area = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 6; W = np.bincount(iv, np.repeat(area, 3), len(X)) + 1e-9; T = cKDTree(X); lim = np.radians(crease)
    for r in range(rounds):
        out = N.copy()
        for a in range(0, len(X), 6000):
            i = np.arange(a, min(a + 6000, len(X))); d, j = T.query(X[i], k=most, distance_upper_bound=reach * 2); hit = np.isfinite(d); j = np.where(hit, j, 0); ang = np.arccos(np.clip(np.einsum('ij,ikj->ik', N[i], N[j]), -1, 1)); up = np.abs(np.einsum('ij,ikj->ik', N[i], X[j] - X[i][:, None])); w = W[j] * np.exp(-.5 * (d.clip(0, 9) / reach) ** 2) * np.exp(-.5 * (ang / lim) ** 2 * (1 / (1 + (d.clip(0, 9) / reach)) ** 2)) * (up < .02 + .15 * d.clip(0, 9)) * hit * (ang < .5)
            e = np.eye(3)[np.argmin(np.abs(N[i]), 1)]; u = np.cross(N[i], e); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(N[i], u); r_ = X[j] - X[i][:, None]; A = np.stack([np.ones_like(d), np.einsum('ikj,ij->ik', r_, u) / reach, np.einsum('ikj,ij->ik', r_, v) / reach], -1); s = w.sum(1, keepdims=True); w = w / s; G = np.einsum('ika,ik,ikb->iab', A, w, A) + np.eye(3) * [1e-9, .02, .02]; b = np.einsum('ika,ik,ikc->iac', A, w, N[j]); c = np.linalg.solve(G, b)[:, 0]; L = np.linalg.norm(c, axis=1, keepdims=True); good = (hit.sum(1) > 6) & (L[:, 0] > .5); out[i[good]] = (c / np.maximum(L, 1e-9))[good]
        N = out
    turned = np.degrees(np.arccos(np.clip((N * O).sum(1), -1, 1))); print(f'fair: {len(X)} points, turned {np.median(turned):.2f} degrees in the middle, {np.percentile(turned, 95):.2f} at 95%, {turned.max():.1f} at most'); return N[iv].astype(np.float32)
