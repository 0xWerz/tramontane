"""Splits the full Mistral into one indexed mesh for each moving part and material, for slim.ts. usage: export.py <models folder> <out folder>"""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from fair import fair
R, OUT = sys.argv[1:3]; Z = np.load(R + '/.cache/car.npz', allow_pickle=False); M, B = Z['M'].copy(), Z['B']; M[M == 'groove'] = 'tread'; # one skin: the shader knows a groove by how deep it lies
P, N, U = (Z[k].astype(np.float32) for k in 'PNU')
if 'rough' not in sys.argv: k = np.repeat(M == 'paint', 3); N[k] = fair(P[k], N[k])
# the flat ring the wheel's bolts sit in: where the spokes run into it the model is a little lumpy, and on polished metal a lump of a tenth of a millimetre is a dent. It is turned true, as on a lathe, and kept clear of the lip in front of it
k = np.flatnonzero(np.repeat(M == 'rim', 3)); p = P[k]; n = N[k]; d = np.stack([p[:, 1] - .327, p[:, 2] - np.where(p[:, 2] > 0, 1.2796, -1.1946)], 1); r = np.hypot(*d.T); sx = np.sign(p[:, 0]); x = np.abs(p[:, 0]) - np.where(p[:, 2] > 0, 0, 0); off = np.median(x[(r > .204) & (r < .210) & (n[:, 0] * sx > .97) & (x > .85)]) - .8715
x = x - off; face = (r > .2003) & (r < .2142) & (x > .8703); hid = (r >= .2142) & (x > .869); x[face] = .8715; x[hid] = .869; p[:, 0] = (x + off) * sx; out = d / np.maximum(r, 1e-6)[:, None]; flat = face & (n[:, 0] * sx > .80); lean = np.clip((r - .2125) / .0017, 0, 1) - np.clip((.2020 - r) / .0017, 0, 1); n[flat] = np.stack([sx, out[:, 0] * lean * .6, out[:, 1] * lean * .6], 1)[flat]; P[k] = p; N[k] = n / np.linalg.norm(n, axis=1, keepdims=True); print('ring', face.sum(), hid.sum(), 'offset', off)
um, im = np.unique(M, return_inverse=True); ub, ib = np.unique(B, return_inverse=True); g = ib.astype(np.int64) * 256 + im; o = np.argsort(g, kind='stable'); gs = g[o]; cut = np.flatnonzero(np.diff(gs)) + 1; meta = []
P, N, U = (a.reshape(len(M), 3, -1) for a in (P, N, U)); f = open(OUT + '/in.bin', 'wb'); at = 0
for t in np.split(o, cut):
    b, m = str(ub[ib[t[0]]]), str(um[im[t[0]]]); p, n, u = P[t].reshape(-1, 3), N[t].reshape(-1, 3), U[t].reshape(-1, 2); n = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    fl = np.cross(p[1::3] - p[0::3], p[2::3] - p[0::3]); ok = np.linalg.norm(fl, axis=1) > 1e-11; k = np.repeat(ok, 3); p, n, u = p[k], n[k], u[k]
    if not len(p): continue
    wrong = np.einsum('ij,ij->i', np.cross(p[1::3] - p[0::3], p[2::3] - p[0::3]), n[0::3] + n[1::3] + n[2::3]) < 0; o_ = np.arange(len(p)).reshape(-1, 3); o_[wrong] = o_[wrong][:, ::-1]; o_ = o_.reshape(-1); p, n, u = p[o_], n[o_], u[o_]   # every triangle is wound the way its surface faces
    key = np.concatenate([np.round(p * 20000), np.round(n * (12 if m == 'tread' else 60)), np.round(u * 4096)], 1).astype(np.int32); _, first, iv = np.unique(key, axis=0, return_index=True, return_inverse=True); v = np.concatenate([p, n, u], 1)[first].astype('<f4'); i = iv.reshape(-1).astype('<u4'); f.write(v.tobytes()); f.write(i.tobytes()); meta.append(dict(b=b, m=m, v=len(v), i=len(i), at=at, tex=bool(np.ptp(u, axis=0).max() > 1e-4))); at += v.nbytes + i.nbytes
f.close(); json.dump(meta, open(OUT + '/in.json', 'w')); print(len(meta), 'meshes', sum(q['i'] for q in meta) // 3, 'triangles', round(at / 1e6), 'MB'); w = P[ib == list(ub).index('wheel0')].reshape(-1, 3); wm = M[ib == list(ub).index('wheel0')]
for k in ('tread', 'side', 'rim', 'lipmetal'): q = w.reshape(-1, 3, 3)[wm == k].reshape(-1, 3); r = np.hypot(q[:, 1] - .327, q[:, 2] - 1.2796); print(k, 'x', q[:, 0].min().round(4), q[:, 0].max().round(4), 'r', r.min().round(4), r.max().round(4))
