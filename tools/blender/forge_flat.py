"""Directions for solids that have lost most of their points."""
import numpy as np
def flats(p, angle=36., power=1.):
    """Directions for the corners of triangles, from the triangles that meet there, the large ones counting most: flat faces stay flat and only the narrow ones between them turn."""
    t = p.reshape(-1, 3, 3).astype(float); f = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); a = np.linalg.norm(f, axis=1); u = f / np.maximum(a, 1e-14)[:, None]; _, v = np.unique(np.round(p * 1e5).astype(np.int64), axis=0, return_inverse=True); v = v.reshape(-1); fi = np.repeat(np.arange(len(t)), 3); o = np.argsort(v, kind='stable'); s = np.searchsorted(v[o], np.arange(v.max() + 2)); n = s[v + 1] - s[v]; c = np.repeat(np.arange(len(v)), n); k = o[np.repeat(s[v], n) + np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)]; g = fi[k]; w = np.where((u[fi[c]] * u[g]).sum(1) > np.cos(np.radians(angle)), a[g] ** power, 0); N = np.stack([np.bincount(c, w * u[g, j], len(v)) for j in range(3)], 1); return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-14)
def slab(dir_, bone, parts):
    """Writes shapes for tools/slim.ts, which takes the needless triangles out. parts: (material, places, directions, picture places, triangles)."""
    import os, json; os.makedirs(dir_, exist_ok=True); info, at = [], 0
    with open(dir_ + '/in.bin', 'wb') as f:
        for m, p, n, u, t in parts: v = np.concatenate([p, n, u], 1).astype('<f4'); f.write(v.tobytes()); f.write(t.astype('<u4').tobytes()); info.append(dict(b=bone, m=m, v=len(v), i=int(t.size), at=at, tex=bool(np.ptp(u) > 0))); at += v.nbytes + t.size * 4
    json.dump(info, open(dir_ + '/in.json', 'w'))
def weld(p, n, u):
    q = np.concatenate([np.round(p * 50000), np.round(n * 200), np.round(u * 4096)], 1).astype(np.int64); _, i, j = np.unique(q, axis=0, return_index=True, return_inverse=True); return p[i], n[i], u[i], j.reshape(-1, 3)
def unslab(dir_):
    import json; J = json.load(open(dir_ + '/out.json')); b = open(dir_ + '/out.bin', 'rb').read(); o = []
    for q in J: v = np.frombuffer(b, '<f4', q['v'] * 8, q['at']).reshape(-1, 8); i = np.frombuffer(b, '<u4', q['i'], q['at'] + q['v'] * 32); o.append((q['b'], q['m'], v[i, :3], v[i, 3:6], v[i, 6:8]))
    return o
