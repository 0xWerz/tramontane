# Fits new trim into the finished S15: takes the old seats, belts and door insides out of its file and puts those of s15_trim.py in, then bakes the light only where something changed.
# usage: blender -b --factory-startup -P s15_refit.py -- <project>      reads art/source/models/s15-shell.bin (the car before this), writes art/source/models/cars/s15.bin; then: bun tools/thin.mjs cars s15 and tools/finish.py s15
import bpy, sys, os, json, struct, time, numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import Car, MATS, FIXED, V; from shop import Shop; import s15_trim as trim; root = sys.argv[sys.argv.index('--') + 1]; t0 = time.time()
raw = open(root + '/art/source/models/s15-shell.bin', 'rb').read(); k = struct.unpack('<I', raw[:4])[0]; H = json.loads(raw[4:4 + k]); o = 4 + k; v = np.frombuffer(raw, np.dtype([('p', '<f4', 3), ('n', '<i2', 4), ('i', 'u1', 4), ('u', '<f2', 2)]), H['vertices'], o); T = np.frombuffer(raw, '<u4', H['indices'], o + 28 * H['vertices']).reshape(-1, 3); P, N = v['p'].astype(np.float32), (v['n'][:, :3] / 32767).astype(np.float32); M, B = v['i'][:, 1], v['i'][:, 0]; m, b = M[T[:, 0]], B[T[:, 0]]; c = P[T].mean(1); ID = {k: i for i, k in enumerate(MATS)}; of = lambda *k: np.isin(m, [ID[q] for q in k]); ax, y, z = np.abs(c[:, 0]), c[:, 1], c[:, 2]
# ---- the light the old file already holds, so that it need not be worked out again
label = lambda P, N, M, B: (np.concatenate([np.round(P * 2000), np.round(N * 40), M[:, None], B[:, None]], 1).astype(np.int64).astype(np.uint64) * np.random.default_rng(5).integers(1, 2 ** 63, 8, dtype=np.uint64)).sum(1, dtype=np.uint64)
L = label(P, N, M, B); near = (np.abs(P[:, 0]) < .80) & (P[:, 1] > .20) & (P[:, 1] < 1.22) & (P[:, 2] > -.90) & (P[:, 2] < .72); far = ~near; keep_tri = far[T].all(1); seal = L[T[:, 0]] + L[T[:, 1]] * np.uint64(3) + L[T[:, 2]] * np.uint64(7); seen = np.zeros(len(T), np.uint8); seen[:H['seen'] // 3] = 1; seen[H['solid'] // 3:] = 1; tmp = os.environ.get('TMP_LIGHT', '/private/tmp/s15light.npz'); np.savez(tmp, label=L[far], shut=(v['n'][far, 3] / 32767).astype(np.float32), free=(v['i'][far, 2] / 255).astype(np.float32), lid=v['i'][far, 3], lit=np.zeros(far.sum(), np.uint8), seal=seal[keep_tri], seen=seen[keep_tri]); os.environ['KEEP'] = tmp
# ---- what goes
box = (ax > .085) & (ax < .660) & (z > -.60) & (z < .150); sx = np.abs(ax - trim.SEAT); seat = (b == 0) & box & ((of('gloss', 'weave', 'seatc') & (y > .215) & (y < 1.125) & (sx < .275)) | (of('flock') & (y > .56) & (y < .76) & (sx < .13)) | (of('accent') & (y > .30) & (y < .40) & (sx < .05)) | (of('alloyb') & (y > .305) & (y < .60) & (sx < .13))) | of('harness') | ((b == 0) & box & of('zinc') & (np.abs(ax - trim.SEAT) > .26) & (y > .20) & (y < .26) & (np.abs(z + .330) < .02))
# the seats' own mounts stay: plates, rails, bolts
from kit import loose
hang = np.where((b == 0) & of('cagep') & (y > 1.00))[0]; piece = loose(P[T[hang]].reshape(-1, 3)); old = np.zeros(len(T), bool)
for k in np.unique(piece):
    q = P[T[hang[piece == k]]].reshape(-1, 3)
    if np.ptp(q[:, 0]) > .55 and np.ptp(q[:, 2]) > 1.: old[hang[piece == k]] = True; print('old ceiling', len(q) // 3, q.min(0).round(3), q.max(0).round(3))
rim = np.isin(b, (14, 15)) & (ax < .7665) & of('weave', 'flock', 'harness', 'anod', 'alloyb') & (y < .80) & (z > -.60) & (z < .66); gone = seat | rim | (b == 5) | old; print('taken out', {MATS[i]: int((m[gone] == i).sum()) for i in np.unique(m[gone])}, 'doors', int(rim.sum()), flush=True)
car = Car('s15'); names = [f'x{i}' for i in range(H['bones'])]; names[:len(FIXED)] = FIXED
for q in H['parts']: names[q['bone']] = q['name']
for i, q in enumerate(H['links']):
    for j, w in zip(q['bones'], ('arm', 'strut', 'spring')): names[j] = f'{w}{i}'
print('names', [n for n in names if n.startswith('x')]); car.names = names; F = T[~gone].reshape(-1); car.P, car.N, car.U, car.M, car.B, car.pieces = [P[F]], [N[F]], [v['u'][F].astype(np.float32)], [M[F].astype(np.uint8)], [B[F].astype(np.uint8)], 1
part = np.array([q['bone'] for q in H['parts']]); car.parts = [dict(name=q['name'], mass=q['mass'], hold=q['hold'], hinge=q['hinge'], on=names[q['on']], glass=q['glass'], soft=q['soft']) for q in H['parts']]
# ---- what comes
one = Car('one'); s1 = Shop(one); store = os.environ.get('SEAT', ''); s = Shop(car) # SEAT=<file>: keep the finished seat there, and use it next time
if store and os.path.exists(store): q = np.load(store); at = np.r_[0, np.cumsum(q['size'])]; one.P, one.N, one.U, one.M = ([q[k][at[i]:at[i + 1]] for i in range(len(q['size']))] for k in 'PNUM')
else: trim.seat(s1); trim.harness(s1, 0); store and np.savez(store, size=[len(p) for p in one.P], **{k: np.concatenate(getattr(one, k)) for k in 'PNUM'})
print('seat made', round(time.time() - t0), 's', flush=True)
for cx in (trim.SEAT, -trim.SEAT):
    for p, n, u, mm in zip(one.P, one.N, one.U, one.M): car.put(p + np.array([cx, 0, 0], np.float32), n, u, MATS[int(mm[0])], 'body')
trim.door(car, 1, 'doorL'); trim.door(car, -1, 'doorR'); roof = P[T[old]]; trim.ceiling(s, roof.astype(float)); trim.floorwork(s); trim.wheel(Shop(car, 'steer'), np.array(H['pivots'][-1], float), np.array(H['steerAxis'], float)); print('all made', round(time.time() - t0), 's', flush=True)
head = {k: H[k] for k in ('pivots', 'steerAxis', 'wheelRadius', 'tyre', 'free', 'rear', 'lined', 'box', 'needles', 'pipes')}; head['links'] = [{**q, 'bones': [names[j] for j in q['bones']]} for q in H['links']]; eyes = [(-.365, 1.0, -.30), (0, 1.09, .1), (.365, 1.0, -.30), (0, .85, -.35)]
car.write(root, head, eyes=eyes, workers=4, room=((-.77, .20, -.90), (.77, 1.20, .72)))
