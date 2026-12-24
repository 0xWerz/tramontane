"""Finishes a car file after Blender has written it: measures the shape of its windscreen, turns the wipers modelled on it into parts that can move, and finds (or makes) the glass of its mirrors.
usage: uv run --no-project --with numpy --with scipy python tools/finish.py z|s15|mistral      Running it twice does no harm."""
import json, struct, sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
who = sys.argv[1]; path = f'public/assets/cars/{who}.bin'; b = open(path, 'rb').read(); n = struct.unpack('<I', b[:4])[0]; h = json.loads(b[4:4 + n]); at, S = 4 + n, 28
V = np.frombuffer(b, np.uint8, h['vertices'] * S, at).reshape(-1, S).copy(); I = np.frombuffer(b, '<u4', h['indices'], at + h['vertices'] * S).reshape(-1, 3).copy(); rest = b[at + h['vertices'] * S + h['indices'] * 4:]; P = V[:, :12].copy().view('<f4')
# the pane: a flat sheet through its middle, and how far the real glass stands off it, bowed both ways
bone = next(p['bone'] for p in h['parts'] if p['name'] == 'windscreen'); g = P[(V[:, 20] == bone) & (V[:, 21] == 1)].astype(float); c = g.mean(0); c[0] = 0; N = np.linalg.svd(g - g.mean(0), full_matrices=False)[2][2]; N[0] = 0; N /= np.linalg.norm(N); N *= np.sign(N[1]); E = np.array([0, N[2], -N[1]])
u, v, w = g[:, 0], (g - c) @ E, (g - c) @ N; k = np.linalg.lstsq(np.c_[np.ones_like(u), u * u, v, v * v, u * u * v], w, rcond=None)[0]; off = np.c_[np.ones_like(u), u * u, v, v * v, u * u * v] @ k - w
h['pane'] = dict(at=c.round(4).tolist(), n=N.round(5).tolist(), bow=k.round(5).tolist(), low=round(float(v.min()), 3), top=round(float(v.max()), 3), wide=[round(float(np.abs(u)[np.abs(v - y) < .04].max()), 3) for y in (v.min() + .05, (v.min() + v.max()) / 2, v.max() - .03)]); print(who, h['pane'], 'fits to', round(float(np.abs(off).max() * 1000)), 'mm, on average', round(float(np.abs(off).mean() * 1000), 1))
if who == 'z' and 'wipers' not in h:
    _, weld = np.unique((P * 4000).round().astype(int), axis=0, return_inverse=True); weld = weld.ravel(); C = P[I].mean(1); near = (np.abs(C[:, 0]) < .55) & (C[:, 1] > .81) & (C[:, 1] < .90) & (C[:, 2] > .35) & (C[:, 2] < .56) & (V[I[:, 0], 20] == 0) & (V[I[:, 0], 21] == 9); T = weld[I[near]]; W = weld.max() + 1
    lab = connected_components(coo_matrix((np.ones(len(T) * 2), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), (W, W)), False)[1][T[:, 0]]; bits = [np.nonzero(near)[0][lab == q] for q in np.unique(lab) if (lab == q).sum() in (56, 60)]; assert len(bits) == 4, [len(q) for q in bits]
    span = [P[np.unique(I[q])] for q in bits]; arms = [i for i in range(4) if len(bits[i]) == 60]; h['wipers'] = []
    for a in sorted(arms, key=lambda i: -span[i][:, 0].max()): # the pair as made was for a driver on the left: seen in a glass it is right for this car
        tip = span[a][span[a][:, 0].argmin()]; blade = min((i for i in range(4) if i not in arms), key=lambda i: np.linalg.norm(span[i].mean(0) - tip)); low = span[a][span[a][:, 1] < .835]; hub = low[low[:, 0] > low[:, 0].max() - .012].mean(0); ids = np.unique(I[np.r_[bits[a], bits[blade]]]); SIZE = 1.14 # to the 380 mm blades it had
        q = hub + (P[ids] - hub) * SIZE; q[:, 0] *= -1; nn = V[ids, 12:20].copy().view('<i2'); nn[:, 0] = np.maximum(nn[:, 0], -32767) * -1; V[ids, 12:20] = nn.view(np.uint8).reshape(-1, 8); V[ids, :12] = q.astype('<f4').view(np.uint8).reshape(-1, 12); V[ids, 20] = h['bones']; f = np.r_[bits[a], bits[blade]]; I[f] = I[f][:, [0, 2, 1]]
        B = hub + (span[blade] - hub) * SIZE; B[:, 0] *= -1; hub = hub * [-1, 1, 1]; m = B.mean(0); d = np.array([B[:, 0] - hub[0], (B - hub) @ E]); r = np.hypot(*d); h['wipers'].append(dict(bone=h['bones'], hub=hub.round(4).tolist(), mid=m.round(4).tolist(), r=[round(float(r.min()), 3), round(float(r.max()), 3)])); h['bones'] += 1
    print(h['wipers'], h['bones'], 'bones')
def loose(mats, bone): # the separate pieces made of these stuffs that hang on this bone: their triangles, biggest first
    _, weld = np.unique((P * 4000).round().astype(int), axis=0, return_inverse=True); weld = weld.ravel(); W = weld.max() + 1; f = np.nonzero(np.isin(V[I[:, 0], 21], mats) & (V[I[:, 0], 20] == bone))[0]; T = weld[I[f]]
    lab = connected_components(coo_matrix((np.ones(len(T) * 2), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), (W, W)), False)[1][T[:, 0]]; return sorted((f[lab == q] for q in np.unique(lab)), key=len, reverse=True)
MATS = "chrome rubber alloyb interior trimtex mirrorg".split(); names = {p['name']: p['bone'] for p in h['parts']}
import re; listed = re.search(r"MATS = '([^']*)'", open('tools/blender/kit.py').read()).group(1).split(); MATS = {k: listed.index(k) for k in MATS}
flat = lambda p: np.c_[p[:, 0] - c[0], (p - c) @ E, (p - c) @ N]
if who != 'z' and 'wipers' not in h:
    def near(f): # lies on the lower half of the glass, or just below it
        q = flat(P[np.unique(I[f])]); return q[:, 2].min() > -.06 and q[:, 2].max() < .11 and q[:, 1].max() < -.08 and q[:, 1].min() > v.min() - .18 and np.abs(q[:, 0]).max() < .70 and np.ptp(q[:, 0]) < .62
    bits = [f for f in loose([MATS['alloyb'], MATS['rubber']], 0) if near(f) and P[I[f]][:, :, 0].max() < .08 and len(f) > 100] if who == 's15' else [f for f in loose([MATS['trimtex']], names['bonnet']) if near(f)]; h['wipers'] = []
    for side in ([bits] if who == 's15' else [[f for f in bits if P[I[f]].reshape(-1, 3)[:, 0].mean() < .05], [f for f in bits if P[I[f]].reshape(-1, 3)[:, 0].mean() >= .05]]):
        pts = [P[np.unique(I[f])] for f in side]; arm = min(range(len(side)), key=lambda i: pts[i][:, 1].min()); blade = max((i for i in range(len(side)) if i != arm), key=lambda i: np.ptp(pts[i][:, 0])); a = pts[arm]; hub = a[a[:, 1] < a[:, 1].min() + .014].mean(0); q = pts[blade]; far = np.linalg.norm(q - hub, axis=1)
        ax = np.linalg.svd(q - q.mean(0), full_matrices=False)[2][0]; s = (q - q.mean(0)) @ ax; ends = [q.mean(0) + ax * s.min(), q.mean(0) + ax * s.max()]; ends.sort(key=lambda e: np.linalg.norm(e - hub)); e = flat(np.array([hub, *ends])); lie = np.arctan2(e[2, 1] - e[1, 1], e[2, 0] - e[1, 0]) % (2 * np.pi); lie -= 2 * np.pi * (lie > 1.5 * np.pi); up = np.radians(86 if e[0, 0] < -.2 or who == 's15' else 93)
        V[np.unique(I[np.concatenate(side)]), 20] = h['bones']; h['wipers'].append(dict(bone=h['bones'], hub=hub.round(4).tolist(), mid=q.mean(0).round(4).tolist(), r=[round(float(np.linalg.norm(e[k, :2] - e[0, :2])), 3) for k in (1, 2)], ends=[k.round(4).tolist() for k in ends], turn=round(float(up - lie), 3))); h['bones'] += 1; print('wiper of', len(side), 'pieces,', sum(map(len, side)), 'triangles, lies at', round(np.degrees(lie)), 'degrees', h['wipers'][-1])
if 'glasses' not in h:
    # inside, right, left. k: how much the glass bulges (1 / metres). reach: how far to the sides the picture of the road behind has to go (tangent), wide: how many points across
    face = lambda f: np.cross(P[I[f][:, 1]] - P[I[f][:, 0]], P[I[f][:, 2]] - P[I[f][:, 0]]); glasses = []
    def turnTo(mat, bone, box=None): # a plate that is already there becomes mirror glass
        f = np.nonzero((V[I[:, 0], 21] == MATS[mat]) & (V[I[:, 0], 20] == bone))[0]; n_ = face(f); f = f[(n_[:, 2] < -.9 * np.maximum(np.linalg.norm(n_, axis=1), 1e-12))]; m_ = P[I[f]].mean(1); f = f[((m_ > box[0]) & (m_ < box[1])).all(1)] if box else f; ids = np.unique(I[f]); V[ids, 21] = MATS['mirrorg']; lo, hi = P[ids].min(0), P[ids].max(0); print('glass', mat, len(f), 'triangles', lo.round(3), hi.round(3)); return ((lo + hi) / 2).round(4).tolist()
    if who == 'z': glasses = [dict(at=[-.002, .972, -.081], k=.62)] + [dict(at=turnTo('chrome', names['mirror' + s]), k=.55) for s in 'RL']; view = (.26, 512)
    if who == 'mistral': glasses = [dict(at=turnTo('interior', 0, ((-.12, 1.05, .09), (.12, 1.13, .16))), k=.35)] + [dict(at=turnTo('chrome', names['mirror' + s]), k=.5) for s in 'RL']; view = (.34, 640)
    if who == 's15': # the shells of its door mirrors came empty: a plate is cut to the hole in each
        ids = np.unique(I[V[I[:, 0], 21] == MATS['mirrorg']]); glasses = [dict(at=((P[ids].min(0) + P[ids].max(0)) / 2).round(4).tolist(), k=.10)]; view = (.62, 1024); newV, newI = [], []; rng = np.random.default_rng(1)
        for s in 'RL':
            f = np.nonzero(V[I[:, 0], 20] == names['mirror' + s])[0]; n_ = face(f); a_ = np.linalg.norm(n_, axis=1); f = f[(n_[:, 2] < -.9 * a_) & (a_ > 0)]; n_ = face(f); a_ = np.linalg.norm(n_, axis=1); Z = n_.sum(0); Z /= np.linalg.norm(Z); X = np.cross([0, 1, 0], Z); X /= np.linalg.norm(X); Y = np.cross(Z, X)
            w_ = rng.dirichlet((1, 1, 1), 400); pt = (P[I[f]][:, None] * w_[None, :, :, None]).sum(2).reshape(-1, 3); o_ = (pt.min(0) + pt.max(0)) / 2; d_ = (pt - o_) @ Z; front = np.percentile(d_, 80); pt = pt[d_ > front - .006]; o_ = o_ + Z * (front - .007); x_, y_ = (pt - o_) @ X, (pt - o_) @ Y; an = np.arctan2(y_, x_); K = 64; rad = np.array([np.hypot(x_, y_)[np.abs((an - 2 * np.pi * i / K + np.pi) % (2 * np.pi) - np.pi) < np.pi / K * 1.5].min() for i in range(K)]) + .0015
            base = len(P) + sum(map(len, newV)); rows = np.zeros(1 + 3 * K, np.dtype([('p', '<f4', 3), ('n', '<i2', 4), ('i', 'u1', 4), ('u', '<f2', 2)])); th = 2 * np.pi * np.arange(K) / K; rows['p'][0] = o_
            for j in range(3): rows['p'][1 + j * K:1 + (j + 1) * K] = o_ + (np.cos(th) * rad * (j + 1) / 3)[:, None] * X + (np.sin(th) * rad * (j + 1) / 3)[:, None] * Y
            rows['n'][:, :3] = (Z * 32767).round(); rows['n'][:, 3] = 27000; rows['i'] = (names['mirror' + s], MATS['mirrorg'], 210, 0); newV.append(rows.view(np.uint8).reshape(-1, S)); t_ = [(0, 1 + i, 1 + (i + 1) % K) for i in range(K)] + [t for j in range(2) for i in range(K) for a, b_ in [(1 + j * K + i, 1 + j * K + (i + 1) % K)] for t in ((a, a + K, b_), (b_, a + K, b_ + K))]; newI.append(np.array(t_, '<u4') + base); glasses.append(dict(at=o_.round(4).tolist(), k=.5)); print('glass made', s, 'at', o_.round(3), 'faces', Z.round(2), 'half width', rad[0].round(3), rad[K // 2].round(3), 'half height', rad[K // 4].round(3), rad[3 * K // 4].round(3))
        V = np.concatenate([V, *newV]); more = np.concatenate(newI); I = np.concatenate([more, I]); h['vertices'] = len(V)
        for k in ('indices', 'seen', 'solid'): h[k] += more.size
    h['glasses'] = glasses; h['rear'] = h.get('rear'); h['behind'] = dict(reach=view[0], wide=view[1])
    if h['rear'] is None: del h['rear']
    print(h['glasses'], h['behind'])
head = json.dumps(h, separators=(',', ':')).encode(); head += b' ' * (-len(head) % 4); open(path, 'wb').write(struct.pack('<I', len(head)) + head + V.tobytes() + I.astype('<u4').tobytes() + rest)
