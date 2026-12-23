# The game's own car, in the size the browser game wants. The full model is built by tools/car in ../tramontane-models (1.7 million triangles); mistral_split.py and tools/slim.ts take it down to about half a million, and this puts it together,
# bakes its light and writes the file. The body began as "Toyota AE86 Sprinter Trueno Zenki" by Martin Trafas (Sketchfab, CC BY 4.0), reshaped; the makers' names are gone; wheels, tyres, lamps, aero, engine and running gear are ours.
# usage: blender -b --factory-startup -P mistral_web.py -- <project> <folder with out.bin>
import bpy, sys, os, json, numpy as np
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kit; from kit import Car, FIXED; root, D = sys.argv[sys.argv.index('--') + 1:][:2]; bpy.ops.wm.read_factory_settings(use_empty=True); H = json.load(open(root + '/../tramontane-models/data/mistral.json')); J = json.load(open(D + '/out.json')); b = open(D + '/out.bin', 'rb').read(); car = Car('mistral')
RW, HALF, FREE, BEAD = .327, .101, .336, .230; NAME = dict(carbonfibre='weave', gold='gold'); hubs = {f'wheel{i}': np.array(H['pivots'][1 + i]) for i in range(4)}
# the places the moving parts had in the full model are kept, so its list of parts still fits
name = {p['bone']: p['name'] for p in H['parts']}; [name.setdefault(i, k) for i, k in enumerate(FIXED)]
for k in H['links']: [name.setdefault(n, f'{w}{k["bones"][0] // 3 - 13}') for n, w in zip(k['bones'], ('arm', 'strut', 'spring'))]
car.names = [name[i] for i in range(max(name) + 1)]
for q in J:
    v = np.frombuffer(b, '<f4', q['v'] * 8, q['at']).reshape(-1, 8); i = np.frombuffer(b, '<u4', q['i'], q['at'] + q['v'] * 32); p, n, u = v[i, :3].copy(), v[i, 3:6], v[i, 6:8]; m = NAME.get(q['m'], q['m'])
    if m in ('tread', 'side'): # a tyre with no car on it is a little bigger; the game presses it flat where it stands
        c = hubs[q['b']]; d = p - c; r = np.hypot(d[:, 1], d[:, 2]); s = (r + (FREE - RW) * np.clip((r - BEAD) / (RW - BEAD), 0, 1)) / np.maximum(r, 1e-6); p[:, 1] = c[1] + d[:, 1] * s; p[:, 2] = c[2] + d[:, 2] * s
    if m == 'plate': u = u * .5   # the picture of the plate fills a quarter of the sheet the instruments are painted on
    assert m in kit.ID, m; assert q['b'] in car.names, q['b']; car.put(p, n, u, m, q['b'])
for p in H['parts']: car.part(p['name'], p['mass'], [(h['p'], h['f']) for h in p['hold']], None if p['hinge'] is None else (p['hinge']['p'], p['hinge']['a'], p['hinge']['max']), on=car.names[p['on']], glass=p['glass'], soft=p['soft'])
links = [{**{k: v for k, v in q.items() if k != 'bones'}, 'bones': [car.names[n] for n in q['bones']]} for q in H['links']]
car.write(root, dict(pivots=H['pivots'], steerAxis=H['steerAxis'], wheelRadius=RW, tyre=[RW, HALF, 2], free=FREE, lined=0, box=dict(lo=[-.98, .05, -2.20], hi=[.98, 1.27, 2.19]), links=links, needles=[], pipes=H['pipes']), eyes=[(-.367, 1.015, -.28), (0, 1.12, .66)], workers=4)
