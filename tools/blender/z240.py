# Builds the game's 240Z out of its real parts, from "Nissan Fairlady Z S30" by Lexyc16 (Sketchfab, CC BY 4.0). Maker's badges and brand names are removed; panels are cut apart along their gaps (seams.py, cut.py); tyres, plates, live dials and baked light are added.
# usage: blender -b --factory-startup -P z240.py -- <project>
import bpy, sys, os, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import Car, BVHTree, V, arrays, loose, edges, carve, rim, tyre; from bay_z import bay; root = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=root + '/art/source/zcar/zcar.glb'); car = Car('z')
S, XC, YC, GROUND, MID = 1.53, 1.481, -.733, .505, .04; WR = .2005 * S; HUBS = [(1, -1.522), (-1, -1.522), (1, .056), (-1, .056)]; SIDE = lambda x: 'L' if x > XC else 'R'
MAT = {'Material': 'glass', 'Material.001': 'paint', 'Material.002': 'signal', 'Material.003': 'black', 'Material.005': 'spoke', 'Material.006': 'lamp', 'Material.007': 'metal', 'Material.009': 'head', 'Material.011': 'tyre', 'Material.012': 'soot', 'Material.013': 'belt', 'Material.016': 'leather', 'Material.017': 'console', 'Material.018': 'lip', 'Material.019': 'radio', 'Material.021': 'spoke', 'Material.023': 'lip', 'Material.025': 'trim', 'Material.028': 'caliper', 'Material.030': 'under', 'Material.034': 'mat', 'Material.035': 'chrome', 'Material.037': 'bulb', 'Material.042': 'caliper', 'Material.043': 'disc', 'Material.044': 'trim', 'Material.046': 'needle', 'Material.048': 'tick', 'plate_d-dds': 'plate'}
DROP = {'Material.024', 'Material.026', 'Material.029', 'Material.039', 'Material.011'}; SPIN = {'spoke', 'lip', 'disc'}; STAY = {'Material.042', 'Material.044'}; RIM_K, BRAKE_K = .806, .88
G = lambda p: np.stack([(p[..., 0] - XC) * S, (p[..., 2] - GROUND) * S, -(p[..., 1] - YC) * S + MID], -1); GN = lambda n: np.stack([n[..., 0], n[..., 2], -n[..., 1]], -1); g = lambda x, y, z: G(np.array([x, y, z], float))
# ---- the body, cut into panels
cut = np.load(root + '/art/source/zcar/panels.npz'); names = [str(k) for k in cut['names']]; lab = cut['lab']; HOME = dict(shell='body', cowl='body', flap='body', lidL='wingL', lidR='wingR'); from mathutils.kdtree import KDTree
tree = KDTree(len(cut['C'])); [tree.insert(c, i) for i, c in enumerate(cut['C'])]; tree.balance(); skin, tags = [], []
for o in bpy.data.objects:
    if o.type != 'MESH' or o.data.materials[0].name != 'Material.001': continue
    p, n, u, _ = arrays(o.data, np.array(o.matrix_world)); c = p.reshape(-1, 3, 3).mean(1)
    if len(c) < 1000: car.put(G(p), GN(n), u, 'paint', 'dam'); continue
    home = np.array([HOME.get(k, k) for k in names])[lab[[tree.find(q)[1] for q in c]]]; skin.append(G(p)); tags.append(home); gc, gn = G(c), GN(n).reshape(-1, 3, 3).mean(1); slats = (gc[:, 2] > 1.93) & (gc[:, 2] < 2.07) & (abs(gc[:, 0]) < .525) & (gc[:, 1] > .40) & (gc[:, 1] < .578) & (gn[:, 1] < .55) # satin black round the grille
    for k in np.unique(home): # every panel gets its own turned-over edge; the opening it leaves gets a deeper one
        w = np.repeat((home == k) & ~slats, 3); car.put(G(p[w]), GN(n[w]), u[w], 'paint', str(k)); f = np.repeat((home == k) & slats, 3); car.put(G(p[f]), GN(n[f]), u[f], 'black', str(k)); w = np.repeat(home == k, 3); e, d = edges(G(p[w]), GN(n[w]), .034 if k == 'body' else .016)
        if k == 'body': # the doorways have deep jambs
            way = lambda x: (lambda q: abs(q[0]) > .58 and -.64 < q[2] < .70 and q[1] < .80)(x); c3 = e.reshape(-1, 3, 3).mean(1); f = np.repeat(~np.array([way(x) for x in c3]), 3); e, d = e[f], d[f]
            for sx in (1, -1): j, i = rim(G(p[w]), GN(n[w]), (-sx, 0, 0), .10, lambda x: way(x) and x[0] * sx > 0); car.put(j, i, None, 'paint', 'body')
        car.put(e, d, None, 'paint', str(k))
skin, tags = np.concatenate(skin), np.concatenate(tags); near = BVHTree.FromPolygons(skin.tolist(), (np.arange(len(tags))[:, None] * 3 + np.arange(3)).tolist())
def on(p): # the panel a piece of trim sits on: whichever is nearest to most of it
    q = G(p[:: max(1, len(p) // 60)]); k = [tags[near.find_nearest(V(x.tolist()))[2]] for x in q]; a, c = np.unique(k, return_counts=True); return str(a[c.argmax()])
# ---- everything else, piece by piece
wheelpts, dials, hubs, marks, told = [], [], {}, ([], []), {}
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    name = o.data.materials[0].name
    if name in DROP or name == 'Material.001': continue
    P, N, U, _ = arrays(o.data, np.array(o.matrix_world)); comp = loose(P)
    for c in np.unique(comp):
        w = np.repeat(comp == c, 3); p, q, t = P[w], N[w], U[w]; lo, hi = p.min(0), p.max(0); mid = (lo + hi) / 2; wide = hi - lo; k = len(p) // 3; m = MAT[name]; side = SIDE(mid[0]); bone = 'body'; wheel = [i for i, (wx, wy) in enumerate(HUBS) if (mid[0] - XC) * wx > .3 and math.hypot(mid[1] - wy, mid[2] - .7055) < .16]; cabin = m in ('leather', 'belt', 'console', 'radio', 'mat', 'needle', 'tick', 'under', 'soot', 'caliper') or lo[1] > -1.0 and hi[1] < .3 and hi[0] < 1.93 and lo[0] > 1.03 and hi[2] < 1.1
        if m in SPIN and name != 'Material.018' or name in STAY:
            if not wheel: raise SystemExit(f'{name} piece is not on a wheel: {mid}')
            bone = f'caliper{wheel[0]}' if name in STAY else f'wheel{wheel[0]}'
        elif lo[0] > 1.07 and hi[0] < 1.34 and lo[1] > -.765 and hi[1] < -.63 and lo[2] > .85 and hi[2] < 1.09 and m in ('metal', 'leather'):
            bone = 'steer'; wheelpts.append(p) if m == 'leather' and k > 300 else None
            if m == 'leather' and k < 300: m = 'trim'
        elif m == 'needle' and hi[2] < .995: # pivot on the middle of the blunt end
            bone = 'needle0' if mid[0] > 1.2 else 'needle1'; tip = p[np.argmax(p[:, 0] - p[:, 2])]; far = np.linalg.norm((p - tip)[:, [0, 2]], axis=1); e = p[far > far.max() - .0065]; hubs[bone] = (e.min(0) + e.max(0)) / 2
        elif m == 'glass':
            if wide[0] < .12 and lo[2] < 1.04 and hi[1] < -.8: continue  # flat covers over the gauges only add haze
            bone = 'windscreen' if hi[1] < -.5 and wide[0] > .5 else 'rearGlass' if wide[0] > .5 else ('doorGlass' if mid[1] < -.19 else 'sideGlass') + side
        elif m == 'plate': f = 1 if mid[1] > 0 else -1; t = np.stack([.5 - f * (p[:, 0] - mid[0]) / wide[0], .5 - (p[:, 2] - mid[2]) / wide[2]], 1) * [.5, .5]; bone = 'plateF' if mid[1] < 0 else 'plateR'
        elif m == 'chrome' and wide[0] > .9 and wide[2] < .06 and mid[2] < .8: bone = 'bumperF' if mid[1] < 0 else 'bumperR'
        elif m in ('black', 'chrome') and .72 < mid[2] < .78 and mid[1] < -1.78 and hi[1] < -1.77 and not (wide[0] > .6): bone = 'bumperF'
        elif m in ('black', 'chrome') and .74 < mid[2] < .78 and mid[1] > .33 and wide[2] < .03: bone = 'bumperR'
        elif m == 'black' and wide[0] > .6 and hi[1] < -1.95 or m == 'soot' and mid[1] < -1.8: bone = 'grille'
        elif name == 'Material.025': bone = 'body' # pedals
        elif (wheel == [] or k > 1000) and name in ('Material.003', 'Material.035') and mid[2] < .95 and (near_arch := [i for i, (wx, wy) in enumerate(HUBS) if (mid[0] - XC) * wx > .45 and math.hypot(mid[1] - wy, mid[2] - .7055) < .29 and (k > 1000 or max(wide) < .02 and k < 40)]): bone = f'flare{near_arch[0]}'
        elif name == 'Material.018': bone = f'wheel{wheel[0]}'
        elif mid[1] < -1.5 and lo[2] > .95 and abs(mid[0] - XC) > .45: bone = 'mirror' + side
        elif m == 'black' and lo[1] > .54 and lo[2] > .96: bone = 'spoiler'
        elif m in ('lamp', 'chrome', 'black', 'bulb', 'signal') and lo[1] > .58 and mid[2] < .98 and abs(mid[0] - XC) > .2 and wide[0] < .4 and mid[2] > .8: bone = 'tail' + side
        elif m == 'head' or m in ('chrome', 'bulb') and mid[1] < -1.79 and mid[2] > .8 and abs(mid[0] - XC) > .3: bone = 'bucket' + side
        elif m == 'metal' and lo[1] > .28 and hi[2] < .72 and wide[0] < .06: m, bone = 'pipe', 'exhaust'
        elif m == 'chrome' and wide[1] > .8 and wide[0] < .13: # one strip runs round the door's window and the small one behind it: the front half belongs to the door
            f = np.repeat(p.reshape(-1, 3, 3).mean(1)[:, 1] < -.19, 3); car.put(G(p[f]), GN(q[f]), t[f], m, 'door' + side); p, q, t = p[~f], q[~f], t[~f]
        elif m == 'chrome' and wide[0] > .6 and mid[2] > 1.05: bone = 'hatch' if mid[1] > -.1 else 'body'
        elif m == 'leather' and abs(mid[0] - XC) > .42 and wide[0] < .16 and hi[2] < 1.08 and -1.0 < mid[1] < -.15: bone = 'door' + side
        elif not cabin: bone = on(p)
        if m == 'tick' and lo[1] > -.85: marks[0 if mid[0] > 1.2 else 1].append(mid)
        if name == 'Material.003' and wide[0] < .09 and lo[2] > .94 and hi[2] < 1.03 and hi[1] < -.83: dials.append(p); bone = 'body'
        if m == 'leather' and lo[1] > -.60 and hi[2] < 1.16 and wide[2] > .12 and abs(mid[0] - XC) > .09 and bone == 'body': m = 'seat'
        if m == 'black' and lo[1] > -.62 and hi[1] < .25 and hi[2] < 1.16 and .07 < abs(mid[0] - XC) < .40 and wide[2] > .15 and wide[0] < .45: m, bone = 'seat', 'body'
        if wheel and (m in ('spoke', 'lip', 'disc', 'caliper') or name in STAY) and not bone.startswith('flare'):  # 19 inch rims come down to 16, and the brakes shrink to sit inside them, so the tyre can have a real sidewall
            kk = RIM_K if m in ('spoke', 'lip') else BRAKE_K; wy = HUBS[wheel[0]][1]; p = p.copy(); p[:, 1] = wy + (p[:, 1] - wy) * kk; p[:, 2] = .7055 + (p[:, 2] - .7055) * kk
        if m == 'under': f = np.repeat(G(p.reshape(-1, 3, 3).mean(1))[:, 2] < .66, 3); f &= ~np.repeat(np.abs(G(p.reshape(-1, 3, 3).mean(1))[:, 2] + 1.167) < .0, 3); p, q, t = p[f], q[f], t[f] # the engine bay's floor and arches are ours
        if m == 'leather' and bone == 'body' and wide[0] > .7: # the doors' inner trim is one piece with the lining of the cabin: cut it out along each door's own outline, and close the gap between trim and skin
            P3, N3, c3 = G(p), GN(q), G(p).reshape(-1, 3, 3).mean(1); r3 = P3.reshape(-1, 3, 3); f = (abs(r3[:, :, 0]).max(1) > .5) & (r3[:, :, 2].max(1) > -.62) & (r3[:, :, 2].min(1) < .70) & (r3[:, :, 1].min(1) < .84) & (r3[:, :, 1].max(1) > .2)
            nm = N3.reshape(-1, 3, 3).mean(1); face = lambda sx: ((abs(nm[:, 0]) > .55) | (c3[:, 1] > .74)) & (c3[:, 0] * sx > .52)
            for sx, dk in ((1, 'doorL'), (-1, 'doorR')):
                k3 = np.repeat(f & (c3[:, 0] * sx > .3) & face(sx), 3); hits = lambda x: any((lambda h: h[0] is not None and str(tags[h[2]]) == dk)(near.ray_cast(V((float(x[0]) - sx * .03, float(x[1]) - low, float(x[2]))), V((sx, 0, 0)), .27)) for low in ((0,) if x[1] < .74 else (0, .03, .06))); inn, rest = carve(P3[k3], N3[k3], t[k3], hits); car.put(*inn, m, dk); car.put(*rest, m, 'body'); e, d = rim(inn[0], inn[1], (sx, 0, 0), .05); car.put(e, d, None, 'trim', dk); told.setdefault(dk, []).append(f'trim{len(inn[0]) // 3}')
            k3 = np.repeat(~(f & (face(1) | face(-1))), 3); p, q, t = p[k3], q[k3], t[k3]
        car.put(G(p), GN(q), t, m, bone); told.setdefault(bone, []).append(f'{m}{k}')
for k in sorted(told): print('  ', k, len(told[k]), ' '.join(told[k][:14]))
HALF = [(.113, .199), (.1215, .212), (.1285, .245), (.1265, .275), (.117, .300), (.104, .3135), (.06, .3178), (0, .3188)]  # 245/45 R16 off the car; the game flattens it where it stands
for w, (sx, wy) in enumerate(HUBS): tyre(car, w, g(1.981 if sx > 0 else .981, wy, .7055), HALF)
rim = np.concatenate(wheelpts); cen = (rim.min(0) + rim.max(0)) / 2; ev, ew = np.linalg.eigh(np.cov((rim - cen).T)); ax = GN(ew[:, 0]); ax = ax * np.sign(-ax[2]); needles = []
for p in sorted(dials, key=lambda p: -p[:, 0].mean()): # rev counter on the left, speed on the right, numbers printed on the face
    if np.ptp(p[:, 0]) < .07: continue
    c = (p.min(0) + p.max(0)) / 2; e, w = np.linalg.eigh(np.cov((p - c).T)); n = w[:, 0] * np.sign(w[1, 0]); r = .0405; i = len(needles); tk = np.array(marks[i]); R = np.ptp(tk[:, 0]) / 2; mid = np.array([(tk[:, 0].max() + tk[:, 0].min()) / 2, c[1], tk[:, 2].max() - R]); mid[1] = c[1] - (n[0] * (mid[0] - c[0]) + n[2] * (mid[2] - c[2])) / n[1]; c = mid; r0 = np.array([-1., 0, 0]); up = np.cross(n, r0); up *= np.sign(up[2]); tp, tu = [], []; o = c + n * .0012
    for k in range(40):
        a, b = k / 40 * 2 * math.pi, (k + 1) / 40 * 2 * math.pi
        for x, y in ((0, 0), (math.cos(a), math.sin(a)), (math.cos(b), math.sin(b))): tp.append(o + (r0 * x + up * y) * r); tu.append([.625 + i * .25 + x * .125, .25 - y * .25])
    car.put(G(np.array(tp)), np.tile(GN(n), (len(tp), 1)), tu, 'dial'); needles.append({'p': G(hubs[f'needle{i}']).round(4).tolist(), 'a': GN(n).round(4).tolist()})
for x, z in ((1.8595, .6225), (1.8595, .6755)): # dark throats inside the tailpipes
    tp = []; [tp.extend([[x, .52, z], [x + .0235 * math.cos(a), .52, z + .0235 * math.sin(a)], [x + .0235 * math.cos(b), .52, z + .0235 * math.sin(b)]]) for a, b in ((k / 24 * 2 * math.pi, (k + 1) / 24 * 2 * math.pi) for k in range(24))]; car.put(G(np.array(tp)), np.tile([0, 0, -1], (len(tp), 1)), None, 'soot', 'exhaust')
links = bay(car, lambda x, z: (lambda h: 9. if h[0] is None else h[0].y)(near.ray_cast(V((x, 2.5, z)), V((0, -1, 0)))))
# ---- what holds each part on. Newtons it takes to tear a mount out: an M8 bolt pulls through sheet steel at 6 to 8 kN, door hinges and latches are built for 11 kN, plastic clips let go at a few hundred
kN = 1000; both = lambda f: [f(1, 'L'), f(-1, 'R')]
car.part('bonnet', 14, [(g(1.25, -1.17, 1.02), 5 * kN), (g(1.71, -1.17, 1.02), 5 * kN), (g(1.2, -2.0, .88), 7 * kN), (g(1.76, -2.0, .88), 7 * kN)], (g(1.481, -2.02, .86), (1, 0, 0), 1.1), soft=.8) # hinged at the front, latched by the windscreen
car.part('hatch', 13, [(g(1.2, -.08, 1.26), 8 * kN), (g(1.76, -.08, 1.26), 8 * kN), (g(1.481, .6, 1.0), 6 * kN)], (g(1.481, -.09, 1.265), (1, 0, 0), 1.2), soft=.6)
for s, k in ((1, 'L'), (-1, 'R')):
    x = lambda d: 1.481 + s * d
    car.part('door' + k, 24, [(g(x(.53), -1.0, .95), 11 * kN), (g(x(.53), -1.0, .70), 11 * kN), (g(x(.53), -.2, .90), 11 * kN)], (g(x(.545), -1.0, .82), (0, -s, 0), 1.15), soft=.5)
    car.part('wing' + k, 7, [(g(x(.42), -1.75, .93), 5.2 * kN), (g(x(.44), -1.35, 1.0), 5.2 * kN), (g(x(.53), -1.02, .95), 5.2 * kN), (g(x(.53), -1.02, .62), 5.2 * kN)], soft=.8)
    car.part('bucket' + k, 2.6, [(g(x(.36), -1.86, .9), .9 * kN), (g(x(.53), -1.84, .84), .9 * kN), (g(x(.45), -1.86, .72), .9 * kN)], soft=.3)
    car.part('mirror' + k, .7, [(g(x(.5), -1.61, .97), .55 * kN)]); car.part('tail' + k, 1.4, [(g(x(.25), .62, .9), .6 * kN), (g(x(.45), .62, .9), .6 * kN)])
    car.part('doorGlass' + k, 3.6, [(g(x(.45), -.5, 1.07), 3 * kN)], on='door' + k, glass=True); car.part('sideGlass' + k, 1.8, [(g(x(.44), -.06, 1.15), 2 * kN)], glass=True)
for i, (sx, wy) in enumerate(HUBS): car.part(f'flare{i}', .9, [(g(1.481 + sx * .55, wy - .25, .8), .7 * kN), (g(1.481 + sx * .56, wy, .94), .7 * kN), (g(1.481 + sx * .55, wy + .25, .8), .7 * kN)], on=('wingL' if sx > 0 else 'wingR') if i < 2 else 'body', soft=.4)
car.part('bumperF', 6.5, [(g(1.1, -2.06, .76), 6 * kN), (g(1.86, -2.06, .76), 6 * kN)], soft=.9); car.part('bumperR', 6.5, [(g(1.1, .6, .76), 6 * kN), (g(1.86, .6, .76), 6 * kN)], soft=.9)
car.part('dam', 3.2, [(g(1.05, -1.9, .68), .9 * kN), (g(1.481, -2.02, .68), .9 * kN), (g(1.91, -1.9, .68), .9 * kN)], soft=.3); car.part('grille', 1.8, [(g(1.15, -2.0, .8), .8 * kN), (g(1.81, -2.0, .8), .8 * kN)], soft=.6)
car.part('spoiler', 2.6, [(g(1.2, .6, 1.0), .9 * kN), (g(1.76, .6, 1.0), .9 * kN)], on='hatch', soft=.2); car.part('exhaust', 9, [(g(1.86, .35, .66), 7 * kN), (g(1.86, .55, .66), 7 * kN)], soft=.5)
car.part('windscreen', 11, [(g(1.481, -.98, 1.07), 6 * kN), (g(1.481, -.65, 1.25), 6 * kN)], glass=True); car.part('rearGlass', 6, [(g(1.481, .2, 1.16), 5 * kN)], on='hatch', glass=True)
car.part('plateF', .25, [(g(1.72, -2.1, .72), .4 * kN)], on='bumperF'); car.part('plateR', .25, [(g(1.481, .62, .87), .4 * kN)])
for i, (sx, wy) in enumerate(HUBS): h = g(1.481 + sx * .5, wy, .7055); car.part(f'wheel{i}', 24, [(h + (-sx * .12, -.11, 0), 30 * kN), (h + (-sx * .13, .14, 0), 26 * kN)]) # held by the ball joint and the strut
wheel = lambda x, y: g(x, y, .7055).round(4).tolist()
car.write(root, dict(pivots=[[0, .28, 0], wheel(1.981, -1.522), wheel(.981, -1.522), wheel(1.981, .056), wheel(.981, .056), G(cen).round(4).tolist()], steerAxis=ax.round(4).tolist(), wheelRadius=round(WR, 4), tyre=[.3068, .1285, 0], free=.3188, lined=1, box=dict(lo=[-.98, .05, -2.25], hi=[.98, 1.27, 2.35]), links=links, needles=needles, pipes=[g(1.8595, .615, z).round(3).tolist() for z in (.6225, .6755)]), eyes=[(G(cen)[0], 1.035, -.475), (0, 1.16, .62)])
