# Builds the game's car from "Nissan Fairlady Z S30" by Lexyc16 (Sketchfab, CC BY 4.0). Maker's badges and brand names are removed; a plate, live dials and baked shading are added.
import bpy, sys, os, math, json, time
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
root = sys.argv[sys.argv.index('--') + 1]; T0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=root + '/art/source/zcar/zcar.glb')
S, XC, YC, GROUND, MID = 1.53, 1.481, -.733, .505, .04; WR = .2005 * S
ID = dict(paint=0, glass=1, black=2, trim=3, tyre=4, spoke=5, lip=6, disc=7, caliper=8, chrome=9, head=10, lamp=11, signal=12, dial=13, leather=14, belt=15, seat=16, metal=17, mat=18, under=19, console=20, radio=21, plate=22, needle=23, tick=24, pipe=25, soot=26, cage=27, bulb=28)
MAT = {'Material': 'glass', 'Material.001': 'paint', 'Material.002': 'signal', 'Material.003': 'black', 'Material.005': 'spoke', 'Material.006': 'lamp', 'Material.007': 'metal', 'Material.009': 'head', 'Material.011': 'tyre', 'Material.012': 'soot', 'Material.013': 'belt', 'Material.016': 'leather', 'Material.017': 'console', 'Material.018': 'lip', 'Material.019': 'radio', 'Material.021': 'spoke', 'Material.023': 'lip', 'Material.025': 'trim', 'Material.028': 'caliper', 'Material.030': 'under', 'Material.034': 'mat', 'Material.035': 'chrome', 'Material.037': 'bulb', 'Material.039': 'cage', 'Material.042': 'caliper', 'Material.043': 'disc', 'Material.044': 'trim', 'Material.046': 'needle', 'Material.048': 'tick', 'plate_d-dds': 'plate'}
DROP = {'Material.024', 'Material.026', 'Material.029', 'Material.039'}; SPIN = {'tyre', 'spoke', 'lip', 'disc'}; STAY = {'Material.042', 'Material.044'}
G = lambda p: np.stack([(p[..., 0] - XC) * S, (p[..., 2] - GROUND) * S, -(p[..., 1] - YC) * S + MID], -1); GN = lambda n: np.stack([n[..., 0], n[..., 2], -n[..., 1]], -1)
RIM_K, BRAKE_K = .806, .88
P, N, U, M, B = [], [], [], [], []; wheelpts, dials, pieces, hubs, marks = [], [], 0, {}, ([], [])
def put(p, n, u, m, b): P.append(np.asarray(p, np.float32)); N.append(np.asarray(n, np.float32)); U.append(np.asarray(u, np.float32)); M.append(np.full(len(p), ID[m], np.uint8)); B.append(np.full(len(p), b, np.uint8))
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    name = o.data.materials[0].name
    if name in DROP: continue
    me = o.data; me.calc_loop_triangles(); n = len(me.loop_triangles); li = np.zeros(n * 3, np.int32); me.loop_triangles.foreach_get('loops', li); vi = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); cn = np.zeros(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3); uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2).copy(); uv[:, 1] = 1 - uv[:, 1]
    W = np.array(o.matrix_world); co = co @ W[:3, :3].T + W[:3, 3]; cn = cn @ np.linalg.inv(W[:3, :3]); cn /= np.maximum(np.linalg.norm(cn, axis=1, keepdims=True), 1e-9); tv = vi[li].reshape(-1, 3)
    # loose pieces, so merged parts can be told apart
    _, inv = np.unique(np.round(co * 20000).astype(np.int64), axis=0, return_inverse=True); inv = inv.reshape(-1); par = np.arange(inv.max() + 1)
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for a, b, c in inv[tv]:
        r = find(a); par[find(b)] = r; par[find(c)] = find(r)
    comp = np.array([find(a) for a in inv[tv[:, 0]]])
    for c in np.unique(comp):
        k = np.where(comp == c)[0]; l = (k[:, None] * 3 + np.arange(3)).reshape(-1); p = co[vi[li[l]]]; q = cn[li[l]]; t = uv[li[l]]; lo, hi = p.min(0), p.max(0); mid = (lo + hi) / 2; m = MAT[name]; bone = 0; pieces += 1
        near = [i for i, (wx, wy) in enumerate([(1, -1.522), (-1, -1.522), (1, .056), (-1, .056)]) if (mid[0] - XC) * wx > .3 and math.hypot(mid[1] - wy, mid[2] - .7055) < .16]
        if m in SPIN or name in STAY:
            if not near: raise SystemExit(f'{name} piece is not on a wheel: {mid}')
            bone = near[0] + (6 if name in STAY else 1)
        if lo[0] > 1.07 and hi[0] < 1.34 and lo[1] > -.765 and hi[1] < -.63 and lo[2] > .85 and hi[2] < 1.09 and m in ('metal', 'leather'):
            bone = 5; wheelpts.append(p) if m == 'leather' and len(k) > 300 else None
            if m == 'leather' and len(k) < 300: m = 'trim'
        if m == 'needle' and hi[2] < .995: # pivot on the middle of the blunt end
            bone = 11 if mid[0] > 1.2 else 12; tip = p[np.argmax(p[:, 0] - p[:, 2])]; far = np.linalg.norm((p - tip)[:, [0, 2]], axis=1); w = p[far > far.max() - .0065]; hubs[bone] = (w.min(0) + w.max(0)) / 2
        if m == 'tick' and lo[1] > -.85: marks[0 if mid[0] > 1.2 else 1].append(mid)
        if name == 'Material.003' and hi[0] - lo[0] < .09 and lo[2] > .94 and hi[2] < 1.03 and hi[1] < -.83: dials.append(p)
        if m == 'leather' and lo[1] > -.60 and hi[2] < 1.16 and hi[2] - lo[2] > .12 and abs(mid[0] - XC) > .09: m = 'seat'
        if m == 'black' and lo[1] > -.62 and hi[1] < .25 and hi[2] < 1.16 and .07 < abs(mid[0] - XC) < .40 and hi[2] - lo[2] > .15 and hi[0] - lo[0] < .45: m = 'seat'
        if m == 'metal' and lo[1] > .28 and hi[2] < .72 and hi[0] - lo[0] < .06: m = 'pipe'
        if m == 'plate': f = 1 if mid[1] > 0 else -1; t = np.stack([.5 - f * (p[:, 0] - mid[0]) / (hi[0] - lo[0]), .5 - (p[:, 2] - mid[2]) / (hi[2] - lo[2])], 1) * [.5, .5]
        if m == 'glass' and hi[0] - lo[0] < .12 and lo[2] < 1.04 and hi[1] < -.8: continue  # flat covers over the gauges only add haze
        if m == 'tyre': continue  # the model's tyres are a stretched band with almost no sidewall: new ones are turned below
        if near and (m in ('spoke', 'lip', 'disc', 'caliper') or name in STAY):  # 19 inch rims come down to 16, and the brakes shrink to sit inside them, so the tyre can have a real sidewall
            kk = RIM_K if m in ('spoke', 'lip') else BRAKE_K; wy = (-1.522, -1.522, .056, .056)[near[0]]; p = p.copy(); p[:, 1] = wy + (p[:, 1] - wy) * kk; p[:, 2] = .7055 + (p[:, 2] - .7055) * kk
        put(G(p), GN(q), t, m, bone)
# ---- tyres, turned on a lathe from the cross-section of a real 245/45 R16: bead tucked behind the rim's flange, a sidewall that bulges past it, a rounded shoulder, a tread with a slight crown.
# Sizes in metres from the wheel's centre: (how far out along the axle, radius). The radius at the crown is that of the tyre off the car; the game flattens it where it stands on the road.
def spline(pts, n):
    pts = np.array(pts, float); out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for t in np.arange(n) / n: out.append(.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1]); return np.array(out)
half = spline([(.113, .199), (.1215, .212), (.1285, .245), (.1265, .275), (.117, .300), (.104, .3135), (.06, .3178), (0, .3188)], 6); prof = np.concatenate([half, half[-2::-1] * [-1, 1]]); arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]); pv = arc / arc[-1]
tg = np.gradient(prof, axis=0); pn = np.stack([tg[:, 1], -tg[:, 0]], 1); pn /= np.linalg.norm(pn, axis=1, keepdims=True); pn *= np.sign(np.sum(pn * (prof - [0, .262]), axis=1, keepdims=True)); SEG = 100; print('tyre: tread runs from', round(float(pv[30]), 4), 'to', round(float(1 - pv[30]), 4), 'across; section', round(float(prof[:, 0].max() * 2), 3), 'm wide,', len(prof), 'points round the section')
for w, (sx, wy) in enumerate([(1, -1.522), (-1, -1.522), (1, .056), (-1, .056)]):
    c = G(np.array([1.981 if sx > 0 else .981, wy, .7055])); out = 1. if c[0] > 0 else -1.; ang = np.arange(SEG + 1) / SEG * 2 * math.pi; ca, sa = np.cos(ang), np.sin(ang)
    grid = np.stack([np.broadcast_to(c[0] + out * prof[:, 0][None], (SEG + 1, len(prof))), c[1] + prof[:, 1][None] * ca[:, None], c[2] + prof[:, 1][None] * sa[:, None]], -1); gn = np.stack([np.broadcast_to(out * pn[:, 0][None], (SEG + 1, len(prof))), pn[:, 1][None] * ca[:, None], pn[:, 1][None] * sa[:, None]], -1); gu = np.stack([np.broadcast_to((np.arange(SEG + 1) / SEG)[:, None], (SEG + 1, len(prof))), np.broadcast_to(pv[None], (SEG + 1, len(prof)))], -1)
    i, j = np.meshgrid(np.arange(SEG), np.arange(len(prof) - 1), indexing='ij'); quad = np.stack([(i, j), (i + 1, j), (i + 1, j + 1), (i, j), (i + 1, j + 1), (i, j + 1)], 0).reshape(6, 2, -1).transpose(2, 0, 1).reshape(-1, 2); put(grid[quad[:, 0], quad[:, 1]], gn[quad[:, 0], quad[:, 1]], gu[quad[:, 0], quad[:, 1]], 'tyre', w + 1); pieces += 1
rim = np.concatenate(wheelpts); cen = (rim.min(0) + rim.max(0)) / 2; ev, ew = np.linalg.eigh(np.cov((rim - cen).T)); ax = GN(ew[:, 0]); ax = ax * np.sign(-ax[2]); pivot = G(cen)
needles = []
for p in sorted(dials, key=lambda p: -p[:, 0].mean()): # rev counter on the left, speed on the right, numbers printed on the face
    if p[:, 0].max() - p[:, 0].min() < .07: continue
    c = (p.min(0) + p.max(0)) / 2; e, w = np.linalg.eigh(np.cov((p - c).T)); n = w[:, 0] * np.sign(w[1, 0]); r = .0405; i = len(needles); tk = np.array(marks[i]); R = (tk[:, 0].max() - tk[:, 0].min()) / 2; mid = np.array([(tk[:, 0].max() + tk[:, 0].min()) / 2, c[1], tk[:, 2].max() - R]); mid[1] = c[1] - (n[0] * (mid[0] - c[0]) + n[2] * (mid[2] - c[2])) / n[1]; hub = hubs[11 + i]; print('dial', i, 'centre', mid.round(4), 'needle hub', hub.round(4)); c = mid; r0 = np.array([-1., 0, 0]); up = np.cross(n, r0); up *= np.sign(up[2]); tp, tu = [], []; o = c + n * .0012
    for k in range(40):
        a, b = k / 40 * 2 * math.pi, (k + 1) / 40 * 2 * math.pi
        for x, y in ((0, 0), (math.cos(a), math.sin(a)), (math.cos(b), math.sin(b))): tp.append(o + (r0 * x + up * y) * r); tu.append([.625 + i * .25 + x * .125, .25 - y * .25])
    put(G(np.array(tp)), np.tile(GN(n), (len(tp), 1)), tu, 'dial', 0); needles.append({'p': G(hub).round(4).tolist(), 'a': GN(n).round(4).tolist()})
for x, z in ((1.8595, .6225), (1.8595, .6755)): # dark throats inside the tailpipes
    tp = []; [tp.extend([[x, .52, z], [x + .0235 * math.cos(a), .52, z + .0235 * math.sin(a)], [x + .0235 * math.cos(b), .52, z + .0235 * math.sin(b)]]) for a, b in ((k / 24 * 2 * math.pi, (k + 1) / 24 * 2 * math.pi) for k in range(24))]; put(G(np.array(tp)), np.tile([0, 0, -1], (len(tp), 1)), np.zeros((len(tp), 2)), 'soot', 0)
P, N, U, M, B = map(np.concatenate, (P, N, U, M, B)); print(f'{pieces} pieces, {len(P) // 3} triangles, {len(needles)} live dials, size {P.min(0).round(2)} to {P.max(0).round(2)}')
key = np.concatenate([np.round(P * 4000), np.round(N * 80), np.round(U * 2048), M[:, None], B[:, None]], 1).astype(np.int32); u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); ok = M != ID['glass']; RAY = 44; g = (1 + 5 ** .5) / 2
H = [(math.sqrt(1 - (z := math.sqrt((i + .5) / RAY)) ** 2) * math.cos(2 * math.pi * i / g), math.sqrt(1 - z * z) * math.sin(2 * math.pi * i / g), z) for i in range(RAY)]; tree = lambda s: BVHTree.FromPolygons(P[s].tolist(), [(i, i + 1, i + 2) for i in range(0, int(s.sum()), 3)])
spin = (B >= 1) & (B <= 4); whole = tree(ok); own = {b: tree(ok & (B == b)) for b in range(1, 5)}; ao = np.ones(len(u), np.float32); cabin = [ID[k] for k in ('leather', 'seat', 'belt', 'console', 'radio', 'mat', 'cage', 'dial', 'needle', 'tick')]
for k, i in enumerate(first): # a spinning wheel may only be shaded by itself, or its shadows would spin with it
    cast = (own[int(B[i])] if spin[i] else whole).ray_cast; n = V(N[i].tolist()); t = V((0, 1, 0) if abs(n.y) < .9 else (1, 0, 0)).cross(n).normalized(); b = n.cross(t); o = V(P[i].tolist()) + n * .002; c = 0
    for hx, hy, hz in H:
        r = cast(o, t * hx + b * hy + n * hz, 6.)
        if r[0] is None: c += 1
        elif r[3] > .015: c += min(.22, r[3] * .16)
    ao[k] = c / RAY * (.72 if spin[i] else 1)
print(f'{len(u)} points lit, {time.time() - T0:.0f} s'); gw, gh, gx, gz = 48, 96, 1.6, 3.2; under = np.zeros((gh, gw), np.uint8)
for j in range(gh):
    for i in range(gw): o = V(((i + .5) / gw * 2 * gx - gx, .004, (j + .5) / gh * 2 * gz - gz)); under[j, i] = int(sum(1 for hx, hy, hz in H if whole.ray_cast(o, V((hx, hz, hy)), 8.)[0] is None) / RAY * 255)
v = np.zeros(len(u), np.dtype([('p', '<f4', 3), ('n', '<i2', 4), ('i', 'u1', 4), ('u', '<f2', 2)])); v['p'] = P[first]; v['n'][:, :3] = np.round(N[first] * 32767); v['n'][:, 3] = np.round(ao * 32767); v['i'][:, 0] = B[first]; v['i'][:, 1] = M[first]; v['u'] = U[first]
tri = inv.reshape(-1, 3); good = (tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2]); glass = M.reshape(-1, 3)[:, 0] == ID['glass']; t = np.concatenate([tri[good & ~glass], tri[good & glass]]).astype('<u4'); wheel = lambda x, y: G(np.array([x, y, .7055])).round(4).tolist()
hd = json.dumps({'vertices': len(v), 'indices': int(t.size), 'solid': int((good & ~glass).sum() * 3), 'stride': 28, 'pivots': [[0, .28, 0], wheel(1.981, -1.522), wheel(.981, -1.522), wheel(1.981, .056), wheel(.981, .056), pivot.round(4).tolist()], 'steerAxis': ax.round(4).tolist(), 'wheelRadius': round(WR, 4), 'needles': needles, 'pipes': [G(np.array([1.8595, .615, z])).round(3).tolist() for z in (.6225, .6755)], 'under': {'w': gw, 'h': gh, 'x': gx, 'z': gz}}).encode(); hd += b' ' * (-len(hd) % 4)
with open(root + '/public/assets/car.bin', 'wb') as f: f.write(np.uint32(len(hd)).tobytes() + hd + v.tobytes() + t.tobytes() + under.tobytes())
d = json.loads(hd); print('wheel centres', d['pivots'][1:5], 'steering', d['pivots'][5], d['steerAxis'], 'needles', d['needles'], 'pipes', d['pipes'], round(os.path.getsize(root + '/public/assets/car.bin') / 1e6, 1), 'MB')
