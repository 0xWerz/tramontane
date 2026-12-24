# Builds the game's 240Z out of its real parts, from "Nissan Fairlady Z S30" by Lexyc16 (Sketchfab, CC BY 4.0). Maker's badges and brand names are removed; panels are cut apart along their gaps (seams.py, cut.py); tyres, plates, live dials and baked light are added.
# usage: blender -b --factory-startup -P z240.py -- <project>
import bpy, sys, os, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import Car, BVHTree, V, arrays, loose, edges, carve, rim, tyre; from bay_z import bay; import z_cab; root = sys.argv[sys.argv.index('--') + 1]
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
def line(p, n, u, bone): # the shell behind our cabin: pale cloth above the windows' lower edge, carpet on the floor, vinyl between
    x, y, z = p.reshape(-1, 3, 3).mean(1).T; wing = (np.abs(x) > .722) & (y > .835) & (z > .03) & (n.reshape(-1, 3, 3)[:, :, 0].mean(1) * np.sign(x) < -.3) # through the door's window you see the back end of the wing: that is bodywork, not lining
    for lo, hi, m in ((-9, .235, 'pile'), (.235, .85, 'vinyl'), (.85, 9, 'trimpad'), (0, 0, 'paint')): k = np.repeat(wing if m == 'paint' else (y >= lo) & (y < hi) & ~wing, 3); car.put(p[k], n[k], u[k], m, bone)
told, gone = {}, []; OLD = {'Material.003', 'Material.007', 'Material.013', 'Material.016', 'Material.017', 'Material.019', 'Material.024', 'Material.025', 'Material.026', 'Material.028', 'Material.034', 'Material.035', 'Material.046', 'Material.048'} # the cabin that came with it makes way for our own (z_cab.py); only the lining behind stays
for o in bpy.data.objects:
    if o.type != 'MESH': continue
    name = o.data.materials[0].name
    if name in DROP or name == 'Material.001': continue
    P, N, U, _ = arrays(o.data, np.array(o.matrix_world)); comp = loose(P)
    for c in np.unique(comp):
        w = np.repeat(comp == c, 3); p, q, t = P[w], N[w], U[w]; lo, hi = p.min(0), p.max(0); mid = (lo + hi) / 2; wide = hi - lo; k = len(p) // 3; m = MAT[name]; a, b = np.sort(G(np.stack([lo, hi])), 0)
        if name in OLD and k < 1700 and a[0] > -.765 and b[0] < .765 and a[1] > .16 and b[1] < 1.17 and a[2] > -1.13 and b[2] < .66 and not (name == 'Material.035' and (k > 100 or a[1] > .81 and b[2] > .3)) and not (name == 'Material.016' and b[0] - a[0] > 1.4 and k < 100): gone.append(f'{name[9:]}:{k}'); continue
        side = SIDE(mid[0]); bone = 'body'; wheel = [i for i, (wx, wy) in enumerate(HUBS) if (mid[0] - XC) * wx > .3 and math.hypot(mid[1] - wy, mid[2] - .7055) < .16]; cabin = m in ('leather', 'belt', 'console', 'radio', 'mat', 'needle', 'tick', 'under', 'soot', 'caliper') or lo[1] > -1.0 and hi[1] < .3 and hi[0] < 1.93 and lo[0] > 1.03 and hi[2] < 1.1
        if m in SPIN and name != 'Material.018' or name in STAY:
            if not wheel: raise SystemExit(f'{name} piece is not on a wheel: {mid}')
            bone = f'caliper{wheel[0]}' if name in STAY else f'wheel{wheel[0]}'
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
        if wheel and (m in ('spoke', 'lip', 'disc', 'caliper') or name in STAY) and not bone.startswith('flare'):  # 19 inch rims come down to 16, and the brakes shrink to sit inside them, so the tyre can have a real sidewall
            kk = RIM_K if m in ('spoke', 'lip') else BRAKE_K; wy = HUBS[wheel[0]][1]; p = p.copy(); p[:, 1] = wy + (p[:, 1] - wy) * kk; p[:, 2] = .7055 + (p[:, 2] - .7055) * kk
        if m == 'under': f = np.repeat(G(p.reshape(-1, 3, 3).mean(1))[:, 2] < .66, 3); f &= ~np.repeat(np.abs(G(p.reshape(-1, 3, 3).mean(1))[:, 2] + 1.167) < .0, 3); p, q, t = p[f], q[f], t[f] # the engine bay's floor and arches are ours
        if m == 'leather' and bone == 'body' and wide[0] > .7: # the doors' inner trim is one piece with the lining of the cabin: cut it out along each door's own outline, and close the gap between trim and skin
            P3, N3, c3 = G(p), GN(q), G(p).reshape(-1, 3, 3).mean(1); r3 = P3.reshape(-1, 3, 3); f = (abs(r3[:, :, 0]).max(1) > .5) & (r3[:, :, 2].max(1) > -.62) & (r3[:, :, 2].min(1) < .70) & (r3[:, :, 1].min(1) < .84) & (r3[:, :, 1].max(1) > .2)
            nm = N3.reshape(-1, 3, 3).mean(1); face = lambda sx: ((abs(nm[:, 0]) > .55) | (c3[:, 1] > .74)) & (c3[:, 0] * sx > .52)
            for sx, dk in ((1, 'doorL'), (-1, 'doorR')):
                k3 = np.repeat(f & (c3[:, 0] * sx > .3) & face(sx), 3); hits = lambda x: any((lambda h: h[0] is not None and str(tags[h[2]]) == dk)(near.ray_cast(V((float(x[0]) - sx * .03, float(x[1]) - low, float(x[2]))), V((sx, 0, 0)), .27)) for low in ((0,) if x[1] < .74 else (0, .03, .06))); inn, rest = carve(P3[k3], N3[k3], t[k3], hits); line(*inn, dk); line(*rest, 'body'); e, d = rim(inn[0], inn[1], (sx, 0, 0), .05); car.put(e, d, None, 'trim', dk); told.setdefault(dk, []).append(f'trim{len(inn[0]) // 3}')
            k3 = np.repeat(~(f & (face(1) | face(-1))), 3); p, q, t = p[k3], q[k3], t[k3]
        line(G(p), GN(q), t, bone) if m == 'leather' else car.put(G(p), GN(q), t, m, bone); told.setdefault(bone, []).append(f'{m}{k}')
print('  gone:', ' '.join(gone))
for k in sorted(told): print('  ', k, len(told[k]), ' '.join(told[k][:14]))
HALF = [(.113, .199), (.1215, .212), (.1285, .245), (.1265, .275), (.117, .300), (.104, .3135), (.06, .3178), (0, .3188)]  # 245/45 R16 off the car; the game flattens it where it stands
for w, (sx, wy) in enumerate(HUBS): tyre(car, w, g(1.981 if sx > 0 else .981, wy, .7055), HALF)
room = z_cab.cabin(car)
for x, z in ((1.8595, .6225), (1.8595, .6755)): # dark throats inside the tailpipes
    tp = []; [tp.extend([[x, .52, z], [x + .0235 * math.cos(a), .52, z + .0235 * math.sin(a)], [x + .0235 * math.cos(b), .52, z + .0235 * math.sin(b)]]) for a, b in ((k / 24 * 2 * math.pi, (k + 1) / 24 * 2 * math.pi) for k in range(24))]; car.put(G(np.array(tp)), np.tile([0, 0, -1], (len(tp), 1)), None, 'soot', 'exhaust')
links = bay(car, lambda x, z: (lambda h: 9. if h[0] is None else h[0].y)(near.ray_cast(V((x, 2.5, z)), V((0, -1, 0)))))
z_cab.mirror(car) # last, so that every other part keeps its number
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
car.write(root, dict(pivots=[[0, .28, 0], wheel(1.981, -1.522), wheel(.981, -1.522), wheel(1.981, .056), wheel(.981, .056), room['pivot']], steerAxis=room['axis'], wheelRadius=round(WR, 4), tyre=[.3068, .1285, 0], free=.3188, lined=1, box=dict(lo=[-.98, .05, -2.25], hi=[.98, 1.27, 2.35]), links=links, needles=room['needles'], mirror=car.bone('mirrorIn'), pipes=[g(1.8595, .615, z).round(3).tolist() for z in (.6225, .6755)]), eyes=[(-.42, 1.035, -.475), (.42, 1.035, -.475), (0, 1.0, .10), (0, 1.16, .62)], room=((-.78, .15, -1.8), (.78, 1.22, .62)))
