"""Lets the needles of the two big dials reach in under their caps. They used to end three millimetres short, and seen from close by hung in the air.
usage: python needles.py <car.bin>   (writes the file again in place; running it twice changes nothing)"""
import sys, json, numpy as np
f = sys.argv[1]; b = bytearray(open(f, 'rb').read()); n = int.from_bytes(b[:4], 'little'); h = json.loads(bytes(b[4:4 + n])); N = h['vertices']; o = 4 + n
if not np.isfinite(np.frombuffer(b, '<f4', 30, o)).all() or np.abs(np.frombuffer(b, 'u1', N * 28, o).reshape(-1, 28)[:, :12].copy().view('<f4')).max() > 4: o = (o + 3) & ~3
V = np.frombuffer(b, 'u1', N * 28, o).reshape(-1, 28).copy(); P = V[:, :12].copy().view('<f4'); moved = 0
for k, q in enumerate(h['needles']):
    c, a = np.array(q['p']), np.array(q['a']); v = np.where((V[:, 20] == 11 + k) & (V[:, 21] == 23))[0]; d = P[v] - c; up = (d @ a)[:, None] * a; flat = d - up; r = np.linalg.norm(flat, axis=1); near = (r < .0125) & (r > .005)
    P[v[near]] = c + up[near] + flat[near] / r[near][:, None] * .0045; moved += near.sum()
V[:, :12] = P.astype('<f4').view('u1').reshape(-1, 12); b[o:o + N * 28] = V.tobytes(); open(f, 'wb').write(b); print(moved, 'points moved')
