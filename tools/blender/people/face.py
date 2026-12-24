"""What a face can do: how far every point of it moves for a blink, a frown, each shape a mouth makes in speaking. usage: blender -b <who>-seated.blend --python face.py -- <who>
Out comes <who>-face.npz, for the points that out.py has written: names, and for each the moved points, by how much, and how their normals turn. Movements: Faceunits 01 and Visemes 02 by Mika Suominen."""
import bpy, sys, os, numpy as np
from importlib import import_module
from mathutils.kdtree import KDTree
K = next(k for k in sys.modules if k.endswith('.mpfb')); T = import_module(K + '.services.targetservice').TargetService; R = os.path.dirname(os.path.abspath(__file__)); who = sys.argv[sys.argv.index('--') + 1]; body = bpy.data.objects[who]; d = np.load(f'{R}/{who}.npz')
U = R + '/packs/faceunits01/targets/faceunits/'; W = R + '/packs/visemes02/targets/visemes/viseme_'; LR = lambda n: [U + n + 'Left', U + n + 'Right']
DO = {'blinkL': [U + 'eyeBlinkLeft'], 'blinkR': [U + 'eyeBlinkRight'], 'squint': LR('eyeSquint'), 'wide': LR('eyeWide'), 'down': LR('eyeLookDown'), 'up': LR('eyeLookUp'), 'browUp': [U + 'browInnerUp'], 'browDown': LR('browDown'), 'jaw': [U + 'jawOpen'], 'frown': LR('mouthFrown'), 'smile': LR('mouthSmile'), 'press': LR('mouthPress'), **{q: [W + q] for q in ('aa', 'E', 'I', 'O', 'U', 'PP', 'FF', 'SS', 'CH', 'DD', 'kk', 'nn', 'RR', 'TH')}}
def shape():
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = body.evaluated_get(dg); me = ev.to_mesh(); M = np.array(body.matrix_world); n = len(me.vertices); p = np.empty(n * 3, 'f4'); me.vertices.foreach_get('co', p); q = np.empty(n * 3, 'f4'); me.vertices.foreach_get('normal', q); ev.to_mesh_clear()
    p = p.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; q = q.reshape(-1, 3) @ M[:3, :3].T; q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9); g = lambda v: np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1); return g(p), g(q)
P0, N0 = shape(); print('POINTS', len(P0)); kd = KDTree(len(P0)); [kd.insert(v, i) for i, v in enumerate(P0.tolist())]; kd.balance()
# which point of the body each written point is, or for lashes, brows and teeth which ones it hangs on
k = d['k'].astype(int); p = d['p']; near = {}; far = 0.; sys.path.insert(0, R)
# teeth are bone: the upper row never moves, the lower row goes with the jaw, turning about its hinge
ti = np.where(k == 8)[0]; tp = p[ti]; mz, my = tp[:, 2].min(), None
import itertools
q8 = d['tris'][k[d['tris'][:, 0]] == 8].astype(int); par = {}
def root(a):
    while par.setdefault(a, a) != a: par[a] = par[par[a]]; a = par[a]
    return a
key = {i: tuple(np.round(p[i], 5)) for i in ti}
for a, b, c in q8: par[root(key[a])] = root(key[b]); par[root(key[b])] = root(key[c])
cl = {}
for i in ti: cl.setdefault(root(key[i]), []).append(i)
teeth = [np.array(v) for v in cl.values() if len(v) < 400]; cen = np.array([p[v].mean(0) for v in teeth]); mx = cen[:, 0].mean(); Q = np.c_[cen[:, 2], np.abs(cen[:, 0] - mx), np.ones(len(cen))]; pl = np.linalg.lstsq(Q, cen[:, 1], rcond=None)[0]
bite = lambda v: v[:, 1] - np.c_[v[:, 2], np.abs(v[:, 0] - mx), np.ones(len(v))] @ pl
low = np.zeros(len(p)); low[ti] = np.clip(.5 - bite(p[ti]) / .004, 0, 1)
for v, r in zip(teeth, bite(cen)): low[v] = 1. if r < 0 else 0.
print('TEETH', len(teeth), 'lower', int((bite(cen) < 0).sum())); front = cen[:, 2].max(); hinge = front - .078; turn = np.clip((p[:, 2] - hinge) / (front - hinge), 0, 1.1)
chin = [i for i in range(len(p)) if k[i] == 0 and abs(p[i, 0] - mx) < .018 and p[i, 2] > front - .004 and -.052 < p[i, 1] - cen[:, 1].min() < -.022]; print('CHIN', len(chin))
head = [i for i in range(len(p)) if k[i] in (0, 6, 7)]
for i in head:
    if k[i] == 0: _, j, dist = kd.find(p[i]); far = max(far, dist); near[i] = [(j, 1.)]
    else: q = kd.find_n(p[i], 10 if k[i] == 8 else 4); w = [1 / (x[2] + .001) for x in q]; near[i] = [(x[1], a / sum(w)) for x, a in zip(q, w)]
print('the furthest a skin point is from its own', far); out = {}; names = []
for name, files in DO.items():
    keys = []
    for f in files:
        before = set(q.name for q in body.data.shape_keys.key_blocks) if body.data.shape_keys else set(); T.load_target(body, f + '.target', weight=1.0); keys += [q for q in body.data.shape_keys.key_blocks if q.name not in before]
    for q in keys: q.slider_max = 1.; q.value = 1.
    P1, N1 = shape(); dP = P1 - P0; dN = N1 - N0
    for q in keys: q.value = 0.
    I, A, B = [], [], []; go = np.mean([dP[near[i][0][0]] for i in chin], axis=0) * np.array([1, 1, .6]) * 1.08; print('  jaw goes', np.round(go * 1000, 1), 'mm')
    if np.linalg.norm(go) > .0004:
        for i in ti:
            if low[i] > .02: I.append(i); A.append(go * low[i] * turn[i]); B.append(np.zeros(3))
    for i in head:
        a = sum(dP[j] * w for j, w in near[i])
        if np.dot(a, a) > 1e-8 * .6: I.append(i); A.append(a); B.append(sum(dN[j] * w for j, w in near[i]) if k[i] == 0 else np.zeros(3))
    names.append(name); out[name + '_i'] = np.array(I, 'u4'); out[name + '_p'] = np.array(A, 'f4').reshape(-1, 3); out[name + '_n'] = np.array(B, 'f4').reshape(-1, 3); print(f'{name:9s} {len(I):5d} points, up to {np.linalg.norm(out[name + "_p"], axis=1).max() * 1000 if I else 0:.1f} mm', len(keys))
e = p[k == 5]; mid = (e[:, 0].min() + e[:, 0].max()) / 2; eyes = [((q.min(0) + q.max(0)) / 2).tolist() for q in (e[e[:, 0] > mid], e[e[:, 0] <= mid])]; print('EYES', eyes)
np.savez(f'{R}/{who}-face.npz', low=low, names=np.array(names), eyes=np.array(eyes, 'f4'), **out); print('FACE DONE', who)
