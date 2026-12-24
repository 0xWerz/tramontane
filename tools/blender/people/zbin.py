"""Reads one of the game's cars: points, normals, triangles, the part each point moves with and what it is made of."""
import json, numpy as np
def load(path):
    b = open(path, 'rb').read(); n = int.from_bytes(b[:4], 'little'); h = json.loads(b[4:4 + n]); N = h['vertices']
    for o in (4 + n, (4 + n + 3) & ~3):
        V = np.frombuffer(b, 'u1', N * 28, o).reshape(-1, 28); P = V[:, :12].copy().view('<f4')
        if np.isfinite(P).all() and np.abs(P).max() < 4: break
    T = np.frombuffer(b, '<u4', h['indices'], o + N * 28).reshape(-1, 3); return h, P, V[:, 12:18].copy().view('<i2')[:, :3] / 32767., T, V[:, 20], V[:, 21]
