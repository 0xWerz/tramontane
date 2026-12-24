# Fits new trim into the finished Mistral, the way s15_refit.py does for the S15: gives the cloth, carpet and lining their own materials, takes out the old wheel, winders and lever, puts in what mistral_trim.py makes, and bakes the cabin's light again.
# usage: blender -b --factory-startup -P mistral_refit.py -- <project>      reads art/source/models/mistral-shell.bin (the car before this), writes art/source/models/cars/mistral.bin; then: bun tools/thin.mjs cars mistral and tools/finish.py mistral
import bpy, sys, os, json, struct, time, numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import Car, MATS, FIXED, V, loose; from shop import Shop; import mistral_trim as trim; root = sys.argv[sys.argv.index('--') + 1]; t0 = time.time()
raw = open(root + '/art/source/models/mistral-shell.bin', 'rb').read(); k = struct.unpack('<I', raw[:4])[0]; H = json.loads(raw[4:4 + k]); o = 4 + k; v = np.frombuffer(raw, np.dtype([('p', '<f4', 3), ('n', '<i2', 4), ('i', 'u1', 4), ('u', '<f2', 2)]), H['vertices'], o); T = np.frombuffer(raw, '<u4', H['indices'], o + 28 * H['vertices']).reshape(-1, 3); P, N = v['p'].astype(np.float32), (v['n'][:, :3] / 32767).astype(np.float32); M, B = v['i'][:, 1], v['i'][:, 0]; m, b = M[T[:, 0]].copy(), B[T[:, 0]]; c = P[T].mean(1); ID = {k: i for i, k in enumerate(MATS)}; of = lambda *k: np.isin(m, [ID[q] for q in k]); ax, y, z = np.abs(c[:, 0]), c[:, 1], c[:, 2]; FN = N[T].mean(1)
# ---- the light the old file already holds
label = lambda P, N, M, B: (np.concatenate([np.round(P * 2000), np.round(N * 40), M[:, None], B[:, None]], 1).astype(np.int64).astype(np.uint64) * np.random.default_rng(5).integers(1, 2 ** 63, 8, dtype=np.uint64)).sum(1, dtype=np.uint64)
L = label(P, N, M, B); near = (np.abs(P[:, 0]) < .80) & (P[:, 1] > .14) & (P[:, 1] < 1.21) & (P[:, 2] > -1.40) & (P[:, 2] < .84); far = ~near; keep_tri = far[T].all(1); seal = L[T[:, 0]] + L[T[:, 1]] * np.uint64(3) + L[T[:, 2]] * np.uint64(7); seen = np.zeros(len(T), np.uint8); seen[:H['seen'] // 3] = 1; seen[H['solid'] // 3:] = 1; tmp = os.environ.get('TMP_LIGHT', '/private/tmp/mistrallight.npz'); np.savez(tmp, label=L[far], shut=(v['n'][far, 3] / 32767).astype(np.float32), free=(v['i'][far, 2] / 255).astype(np.float32), lid=v['i'][far, 3], lit=np.zeros(far.sum(), np.uint8), seal=seal[keep_tri], seen=seen[keep_tri]); os.environ['KEEP'] = tmp
# ---- the exhaust ran two centimetres through the carpet, and nine behind the seats: it goes under the floor, and climbs over the axle only once it is behind the back seat's wall
from sculpt import step
P = P.copy(); e = np.where((B == [q['bone'] for q in H['parts'] if q['name'] == 'exhaust'][0]) & (P[:, 0] > .07) & (P[:, 0] < .29) & (P[:, 2] > -1.0) & (P[:, 2] < .75) & (P[:, 1] < .36))[0]; zz = P[e, 2]; bins = np.linspace(-1.0, .75, 71); top = np.array([P[e, 1][np.abs(zz - k) < .045].max(initial=.12) for k in bins]); top = np.convolve(np.pad(top, 2, 'edge'), np.ones(5) / 5, 'valid'); low = np.maximum(np.interp(zz, bins, top) + .004 - .152, 0) * step(-.96, -.72, zz) * step(.75, .58, zz); P[e, 1] -= low.astype(np.float32); print('exhaust lowered by up to', low.max().round(3)); c = P[T].mean(1); y = c[:, 1]
# ---- the loose pieces inside, and what is done with each
box = lambda x0, x1, y0, y1, z0, z1: (c[:, 0] > x0) & (c[:, 0] < x1) & (y > y0) & (y < y1) & (z > z0) & (z < z1); gone = (b == 5) & of('helm'); new = m.copy(); sheet = (b == 0) & of('plastic', 'plastic2') & (y > 1.0) & (ax < .66) & (z > -1.1) & (z < .43)
def pieces(f):
    f = np.where(f)[0]; L = loose(P[T[f]].reshape(-1, 3))
    for k in np.unique(L): s = f[L == k]; q = P[T[s]].reshape(-1, 3); yield s, q.min(0), q.max(0)
for s, lo, hi in pieces(np.isin(b, (14, 20)) & of('plastic')): # the winders
    if lo[2] > .20 and hi[2] < .29 and hi[1] < .70 and len(s) < 200: gone[s] = True; print('winder out', len(s))
for s, lo, hi in pieces((b == 0) & of('plastic', 'interior') & (ax < .07) & (y > .34) & (z > .24) & (z < .42)): # the lever, its ball and its rubber
    if hi[1] < .56 and lo[1] > .34 and len(s) > 20: gone[s] = True; print('lever out', len(s), lo.round(3), hi.round(3))
UV = v['u'].astype(np.float32)
def panels(f): # the pieces the cloth was cut into: every one is an island in its picture
    for s, lo, hi in pieces(f):
        L = loose(np.concatenate([UV[T[s]].reshape(-1, 2), np.zeros((len(s) * 3, 1), np.float32)], 1))
        for k in np.unique(L): q = s[L == k]; w = P[T[q]].reshape(-1, 3); yield q, w.min(0), w.max(0)
plaid = 0
for s, lo, hi in panels((b == 0) & of('interior') & (ax > .09) & (ax < .60) & (y > .28) & (y < .84) & (z > -.52) & (z < .26)): # front seats: what lies between the two outer seams
    mid = abs((lo[0] + hi[0]) / 2); wide = hi[0] - lo[0]
    if abs(mid - .355) < .100 and mid - wide / 2 > .225 and mid + wide / 2 < .485 and hi[1] < .800 and len(s) > 20: new[s] = ID['plaid']; plaid += len(s)
for s, lo, hi in pieces((b == 0) & of('interior') & (ax > .09) & (ax < .49) & (y > .40) & (y < .53) & (z > -1.15) & (z < -.76)): # the back seat's pleats
    if len(s) > 150 and hi[0] - lo[0] < .42: new[s] = ID['plaid']; plaid += len(s)
print('check cloth', plaid)
new[np.isin(b, (14, 20)) & of('interior') & (z > -.60)] = ID['plaid']
for s, lo, hi in pieces(np.isin(b, (14, 20)) & of('interior')):
    if len(s) < 90: new[s] = ID['chrome'] # the lever that opens the door
new[(b == 0) & of('interior') & (y > 1.12) & (ax > .13)] = ID['trimpad'] # sun visors
for s, lo, hi in pieces((b == 0) & of('interior') & (y < .56)):
    if hi[0] - lo[0] > 1.2 and lo[1] < .18: new[s] = ID['pile']; print('carpet', len(s), lo.round(2), hi.round(2))
# the wing on the boot has two skins in one place, facing opposite ways, and the chip would pick one or the other tile by tile: the inner one goes
from mathutils.bvhtree import BVHTree
f = np.where(of('weave') & (b == [q['bone'] for q in H['parts'] if q['name'] == 'spoiler'][0]))[0]; t = BVHTree.FromPolygons(P[T[f]].reshape(-1, 3).tolist(), np.arange(len(f) * 3).reshape(-1, 3).tolist()); vis = v['n'][T[:, 0], 3] / 32767. + v['n'][T[:, 1], 3] / 32767. + v['n'][T[:, 2], 3] / 32767.; U = FN / np.maximum(np.linalg.norm(FN, axis=1, keepdims=True), 1e-9); twins = 0
for a in f:
    for g in (1, -1):
        d = V((U[a] * g).tolist()); h = t.ray_cast(V(c[a].tolist()) - d * .0004, d, .0012); q = f[h[2]] if h[0] is not None else a
        if q == a and h[0] is not None: h = t.ray_cast(h[0] + d * 1e-6, d, .0008); q = f[h[2]] if h[0] is not None else a
        if q != a and U[a] @ U[q] < -.8 and vis[a] < vis[q]: gone[a] = True; twins += 1; break
print('inner skin of the wing', twins, 'of', len(f)); print('taken out', {MATS[i]: int((m[gone] == i).sum()) for i in np.unique(m[gone])}, 'changed', {MATS[i]: int(((new == i) & (new != m)).sum()) for i in np.unique(new[new != m])}, flush=True)
car = Car('mistral'); names = [f'x{i}' for i in range(H['bones'])]; names[:len(FIXED)] = FIXED
for q in H['parts']: names[q['bone']] = q['name']
for i, q in enumerate(H['links']):
    for j, w in zip(q['bones'], ('arm', 'strut', 'spring')): names[j] = f'{w}{i}'
print('names', [n for n in names if n.startswith('x')]); car.names = names; F = T[~gone].reshape(-1); car.P, car.N, car.U, car.M, car.B, car.pieces = [P[F]], [N[F]], [v['u'][F].astype(np.float32)], [np.repeat(new[~gone], 3).astype(np.uint8)], [B[F].astype(np.uint8)], 1
car.parts = [dict(name=q['name'], mass=q['mass'], hold=q['hold'], hinge=q['hinge'], on=names[q['on']], glass=q['glass'], soft=q['soft']) for q in H['parts']]
# ---- what comes
s = Shop(car); tri = P[T].astype(float); trim.lining(s, tri[sheet]); trim.bulkhead(s); trim.pedals(s); trim.under(s); print('roof and floor', round(time.time() - t0), 's', flush=True)
for x, name in ((1, 'doorL'), (-1, 'doorR')): trim.door(car, x, name, tri[(b == names.index(name)) & ~of('glass') & ~gone])
trim.beside(s); trim.lever(s); trim.badge(s, tri[(b == 0) & of('plastic') & (y > .70) & (y < .88) & (z > .40) & (z < .80)]); trim.wheel(Shop(car, 'steer'), np.array(H['pivots'][-1], float), np.array(H['steerAxis'], float)); print('all made', round(time.time() - t0), 's', flush=True)
head = {k: H[k] for k in ('pivots', 'steerAxis', 'wheelRadius', 'tyre', 'free', 'lined', 'box', 'needles', 'pipes')}; head['links'] = [{**q, 'bones': [names[j] for j in q['bones']]} for q in H['links']]
car.write(root, head, eyes=[(-.367, 1.015, -.28), (0, 1.12, .66), (.367, 1.015, -.28), (0, .95, -.30)], workers=4, room=((-.77, .14, -1.36), (.77, 1.21, .82)))
