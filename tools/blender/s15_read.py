# Reads "Nissan Silvia S15 Custom" by Socksthecat (Sketchfab, CC BY 4.0) into plain arrays, in metres and game axes, and lists its pieces. usage: blender -b --factory-startup -P s15_read.py -- <s15.glb> <out.npz>
import bpy, sys, os, numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import arrays, loose; src, out = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src); P, N, U, M, K, O = [], [], [], [], [], []; names, objs, at = [], [], 0
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    p, n, u, mi = arrays(o.data, np.array(o.matrix_world)); objs.append(o.name)
    for i in np.unique(mi):
        k = np.repeat(mi == i, 3); m = o.data.materials[i].name if len(o.data.materials) else '-'; names.append(m) if m not in names else None; q = p[k]; c = loose(q); _, c = np.unique(c, return_inverse=True)
        P.append(q); N.append(n[k]); U.append(u[k]); M.append(np.full(len(c), names.index(m))); K.append(c + at); O.append(np.full(len(c), len(objs) - 1)); at += c.max() + 1
P, N, U, M, K, O = map(np.concatenate, (P, N, U, M, K, O)); g = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1); P, N = g(P), g(N); tyre = np.repeat(np.isin(M, [i for i, m in enumerate(names) if m.startswith('generic_ty')]), 3); t = P[tyre]; mid = np.median(P[:, 0])
hub = lambda f: (P[tyre][f].min(0) + P[tyre][f].max(0)) / 2; zc = (t[:, 2].min() + t[:, 2].max()) / 2; F, R = hub(t[:, 2] > zc), hub(t[:, 2] < zc); base = F[2] - R[2]; s = 2.525 / base; O0 = np.array([F[0], t[:, 1].min(), (F[2] + R[2]) / 2]); P = (P - O0) * s
np.savez(out, P=P.astype(np.float32), N=N.astype(np.float32), U=U.astype(np.float32), M=M.astype(np.int16), K=K.astype(np.int32), O=O.astype(np.int32), names=np.array(names), objs=np.array(objs)); print('scale', s, 'pieces', at, 'triangles', len(M)); t = P[tyre]
print('tyres', [np.round([t[f].min(0), t[f].max(0)], 3).tolist() for f in (t[:, 2] > 0, t[:, 2] < 0)])
for i, m in enumerate(names):
    k = M == i; q = P[np.repeat(k, 3)]; print(f'{m:20} tri {k.sum():6} pieces {len(np.unique(K[k])):4} lo {q.min(0).round(2).tolist()} hi {q.max(0).round(2).tolist()}')
