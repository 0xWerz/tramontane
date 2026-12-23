# Builds the game's Lancia Delta Integrale. The outside is "Lancia Delta HF Integrale" by begemot.988888 (Sketchfab, CC BY 4.0), widened to the real car's 1.77 m; badges, stickers and brand names are left out. Tyres, brakes, suspension, dials and everything under the skin are ours.
# usage: blender -b --factory-startup -P delta.py -- <project>
import bpy, bmesh, sys, os, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import Car, BVHTree, V, arrays, loose, edges, tyre; from shop import Shop, turn, orient; from running import brake, struts; from bay_delta import bay; from cab_delta import cab; root = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=root + '/art/source/cars/lancia/lancia.glb'); car = Car('delta')
WIDE, UP, MID, RW, TRACK, WB = 1.054, .022, .0075, .318, .759, 1.24; G = lambda p: np.stack([p[..., 0] * WIDE, p[..., 2] + UP, -p[..., 1] + MID], -1); GN = lambda n: (lambda q: q / np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-9))(np.stack([n[..., 0] / WIDE, n[..., 2], -n[..., 1]], -1)); g = lambda x, y, z: G(np.array([x, y, z], float)); LR = lambda x: 'L' if x > 0 else 'R'
HUBS = [(1, WB), (-1, WB), (1, -WB), (-1, -WB)]
# ---- the painted body: spread from face to face and stop where the metal folds inward into a gap
o = bpy.data.objects['Body_Paint_0']; bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bm.normal_update(); bm.faces.ensure_lookup_table(); wall = {e.index for e in bm.edges if len(e.link_faces) != 2 or math.degrees(e.calc_face_angle_signed(0)) < -25}; lab = np.full(len(bm.faces), -1); groups = []
for f in bm.faces:
    if lab[f.index] >= 0: continue
    lab[f.index] = len(groups); q, mem = [f], []
    while q:
        a = q.pop(); mem.append(a)
        for e in a.edges:
            if e.index not in wall:
                for b in e.link_faces:
                    if lab[b.index] < 0: lab[b.index] = len(groups); q.append(b)
    groups.append(mem)
def panel(lo, hi, area): # which part of the car a piece of bodywork is, by where it lies
    c, w = (lo + hi) / 2, hi - lo; s = LR(c[0])
    if area > 2: return 'body'
    if c[1] < -1.9 and abs(c[0]) < .1 and lo[2] > .55 and w[0] < .75: return 'pod'
    if hi[1] < -1.4 and hi[2] < .57: return 'bumperF'
    if lo[1] > 1.4 and hi[2] < .58: return 'bumperR'
    if w[0] > 1.2 and lo[2] > .7 and hi[2] < .92 and hi[1] < -.85: return 'bonnet'
    if lo[2] > 1.14 and lo[1] > 1.1: return 'spoiler'
    if lo[1] > 1.1 and w[0] > .5: return 'hatch'
    if hi[2] < .30 and w[1] > 1.5: return 'sill' + s
    if w[1] < .16 and lo[2] > .82 and abs(c[0]) > .7: return 'mirror' + s
    if w[1] > .8 and hi[1] < -.7 and w[2] > .4: return 'wing' + s
    if w[1] > .8 and lo[1] < -.7 and w[2] > .4: return 'door' + s
    if w[1] > .8 and w[2] > .4: return 'rdoor' + s
size = [sum(a.calc_area() for a in m) for m in groups]; box = [(lambda P: (P.min(0), P.max(0)))(np.array([v.co for a in m for v in a.verts])) for m in groups]; who = [panel(*box[i], size[i]) for i in range(len(groups))]
from mathutils.kdtree import KDTree
known = [(a.calc_center_median(), who[i]) for i, m in enumerate(groups) if who[i] for a in m]; tree = KDTree(len(known)); [tree.insert(c, i) for i, (c, _) in enumerate(known)]; tree.balance()
for i, m in enumerate(groups): # slivers go with whatever they touch
    if not who[i]: k = [known[tree.find(a.calc_center_median())[1]][1] for a in m]; who[i] = max(set(k), key=k.count)
tag = np.array(who)[lab]; centre = KDTree(len(bm.faces)); [centre.insert(a.calc_center_median(), a.index) for a in bm.faces]; centre.balance()
p, n, u, _ = arrays(o.data, np.array(o.matrix_world)); home = np.array([tag[centre.find(c)[1]] for c in p.reshape(-1, 3, 3).mean(1)]); skin = G(p)
for k in np.unique(home): w = np.repeat(home == k, 3); car.put(skin[w], GN(n[w]), u[w], 'paint', str(k)); e, d = edges(skin[w], GN(n[w]), .030 if k == 'body' else .014); car.put(e, d, None, 'paint', str(k)); print('  panel', k, int((home == k).sum()))
near = BVHTree.FromPolygons(skin.tolist(), (np.arange(len(home))[:, None] * 3 + np.arange(3)).tolist())
def on(q): q = q[:: max(1, len(q) // 60)]; k = [str(home[near.find_nearest(V(x.tolist()))[2]]) for x in q]; return max(set(k), key=k.count)
# ---- trim, lamps, glass, cabin
KEEP = {'Detail_detail 1_0': 'trim', 'Black_Black_0': 'under', 'Light Front_Chrome Detail_0': 'chrome', 'Light Rear.001_Chrome Detail_0': 'chrome', 'Light glass_Light_0': 'head', 'Light glass.001_Light Rear_0': 'lamp', 'Light glass.002_Light Rear_0': 'signal', 'Exhaust_Chrome Detail_0': 'pipe', 'Glass_glass_0': 'glass', 'Frame_Alpha mask_0': 'mesh', 'Number Plate_Number_0': 'plate'}; told = {}; wheelpts = []
for nm, base in KEEP.items():
    o = bpy.data.objects[nm]; P, N, U, _ = arrays(o.data, np.array(o.matrix_world)); L = loose(P)
    if nm == 'Light glass.001_Light Rear_0': # the model's own picture says which part of the lens is red, orange or clear; the game's lamp picture has real lens glass in those three colours
        im = next(k.image for k in o.data.materials[0].node_tree.nodes if k.type == 'TEX_IMAGE'); w, h = im.size; px = np.array(im.pixels[:]).reshape(h, w, 4); e = U.reshape(-1, 3, 2).mean(1); col = px[(e[:, 1] % 1 * (h - 1)).astype(int), (e[:, 0] % 1 * (w - 1)).astype(int), :3]; kind = np.where(col[:, 0] - col[:, 2] < .25, 2, np.where(col[:, 1] < .10, 0, 1)); box_ = np.array([[.090, .215, .225, .285], [.740, .03, .985, .55], [.525, .035, .685, .125]])[np.repeat(kind, 3)]; fold = lambda x: np.abs((x % 2) - 1); U = np.stack([box_[:, 0] + (box_[:, 2] - box_[:, 0]) * fold((P[:, 0] - P[:, 1]) * 9), box_[:, 1] + (box_[:, 3] - box_[:, 1]) * fold(P[:, 2] * 14)], 1); print('  lens: red, orange, clear', np.bincount(kind, minlength=3))
    for l in np.unique(L):
        w = np.repeat(L == l, 3); q, d, t = P[w], N[w], U[w]; lo, hi = q.min(0), q.max(0); c, z, k = (lo + hi) / 2, hi - lo, len(q) // 3; m, b, s = base, 'body', LR(c[0]); far = abs(c[0])
        if m == 'glass': b = ('windscreen' if hi[1] < 0 else 'rearGlass') if z[0] > .9 else ('doorGlass' if hi[1] < .29 else 'rdoorGlass') + s
        elif m == 'plate': b = 'plateR'; t = np.stack([.5 - (q[:, 0] - c[0]) / z[0], .5 - (q[:, 2] - c[2]) / z[2]], 1) * [.5, .5]
        elif m == 'pipe': b = 'exhaust' if k > 150 else 'hatch'; m = 'pipe' if k > 150 else 'chrome'
        elif nm == 'Black_Black_0':
            if lo[2] > .6 and hi[1] < -.39 and z[0] < .4 and k > 900: b, m = 'steer', 'hose'; wheelpts.append(q)
            elif k in (182, 158, 146, 142): m = 'seat'
            elif k in (812, 160, 360, 60): m = 'cage'
            elif k == 12 and lo[2] > .75: m, b = 'black', 'bonnet' # what shows through the bonnet's vents
            elif k == 72: continue # a dummy panel where the radiator now is
            elif lo[2] > 1.1 and far < .1: m = 'trim'
            elif far > .6 and lo[2] > .8 and z[1] < .2: m, b = 'trim', 'mirror' + s
        elif c[1] < -1.985 and lo[2] > .6 and far < .36: b = 'pod'
        elif c[1] < -1.80 and lo[2] > .54 and far > .33 and z[0] < .4: b = 'lamp' + s
        elif c[1] < -1.80 and hi[2] < .56: b = 'bumperF'; m = 'signal' if m == 'head' and far > .57 else m
        elif c[1] < -1.80: b = 'grille' if z[0] > .5 else on(G(q))
        elif m == 'lamp' or m == 'chrome' and c[1] > 1.6 and far > .4: b = 'tail' + s
        elif m == 'signal': b = on(G(q))
        elif lo[2] > .83 and z[0] > 1.2 and hi[1] < -.25: b, m = 'windscreen', 'rubber'
        elif lo[2] > .9 and z[0] > 1.0 and lo[1] > 1.1: b, m = 'rearGlass', 'rubber'
        elif far > .5 and lo[2] > .8 and hi[2] > 1.2: b = 'body' if z[1] > 1.2 or lo[1] > .85 else 'door' + s if hi[1] < .4 else 'rdoor' + s
        elif lo[1] > -.96 and hi[1] < -.78 and lo[2] > .86 and far < .7: b, m = 'body', 'black' # wipers
        elif far > .7 and .7 < c[2] < .9 and z[1] < .25: b = ('door' if c[1] < .25 else 'rdoor') + s if c[1] < 1.3 else 'body'; m = 'black'
        else: b = on(G(q))
        if k == 812: Q = G(q).reshape(-1, 3, 3); w = ~((Q[..., 2].min(1) > .60) & (Q[..., 1].min(1) > .70)); print('  old dash left out:', int((~w).sum()), 'triangles'); w = np.repeat(w, 3); q, d, t = q[w], d[w], t[w] # ours is in cab_delta.py
        car.put(G(q), GN(d), t, m, b); told.setdefault(b, []).append(f'{m}{k}')
for k in sorted(told): print('  ', k, len(told[k]), ' '.join(told[k][:12]))
# ---- wheels: white rally rims, our own tyres and brakes
for i, (sx, z) in enumerate(HUBS):
    for nm in ([['rim F_Rim_0', 'rim F_Black_0'], ['rim F.002_Rim_0', 'rim F.002_Black_0']][i] if i < 2 else ['rim F.001_Rim_0', 'rim F.001_Black_0']):
        o = bpy.data.objects[nm]; P, N, U, _ = arrays(o.data, np.array(o.matrix_world)); w = np.repeat(P.reshape(-1, 3, 3).mean(1)[:, 0] * sx > 0, 3); P, N, U = P[w], N[w], U[w]; yc = (P[:, 1].min() + P[:, 1].max()) / 2; zc = (P[:, 2].min() + P[:, 2].max()) / 2
        q = np.stack([P[:, 0] + sx * (TRACK - .705), P[:, 2] - zc + RW, -(P[:, 1] - yc) + z], -1); d = np.stack([N[:, 0], N[:, 2], -N[:, 1]], -1); car.put(q, d, U, 'white' if 'Rim' in nm else 'black', f'wheel{i}')
    tyre(car, i, (sx * TRACK, RW, z), [(.094, .205), (.101, .216), (.107, .248), (.106, .285), (.100, .312), (.090, .3265), (.05, .3312), (0, .3320)]); brake(car, i, (sx * (TRACK + .004), RW, z), .142 if i < 2 else .128, 'black')
links = struts(car, [dict(hub=(sx * TRACK, RW, z), inn=(sx * (.36 if i < 2 else .31), .20 if i < 2 else .215, z), ball=(sx * (.675 if i < 2 else .669), .185 if i < 2 else .19, z), top=(sx * (.55 if i < 2 else .56), .74 if i < 2 else .76, z)) for i, (sx, z) in enumerate(HUBS)])
roof = BVHTree.FromPolygons(skin.tolist(), np.arange(len(skin)).reshape(-1, 3).tolist())
def outer(x, z): h = [roof.ray_cast(V((x + a, 1.6, z + b)), V((0, -1, 0)), 1.3)[0] for a, b in ((0, 0), (.07, 0), (-.07, 0), (0, .07), (0, -.07))]; h = [q[1] for q in h if q]; return max(h) if h else .80
bay(car, outer); rim = np.concatenate(wheelpts); cen = G((rim.min(0) + rim.max(0)) / 2); _, ew = np.linalg.eigh(np.cov((G(rim) - cen).T)); ax = ew[:, 0] * np.sign(-ew[2, 0]); cab(car, cen, ax, G(rim))
if __name__ == '__main__': exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'delta_parts.py')).read())
