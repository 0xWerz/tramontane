"""What every car in the game is put together with: collects shapes, sorts them into the real parts of a car, folds the edges of cut panels, bakes how much sky each point sees, and writes the file the game loads.
Game axes: x to the car's left, y up from the road, z forwards from the middle of the wheelbase, in metres."""
import bpy, os, math, json, time, mmap, gc
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
MATS = 'paint glass black trim tyre spoke lip disc caliper chrome head lamp signal dial leather belt seat metal mat under console radio plate needle tick pipe soot cage bulb cast alloy zinc rubber hose block brass clear bottle red yellow mesh spring iron tan amber gold blue cloth wood white galv olive carbon lower gloss lens smoke cover led ledred redlens rim rimdark lipmetal nut cap2 tread side interior plastic plastic2 helm trimtex webbing satin well grid2 bowl dash weave paintw accent flock cagep anod alloyb redcover screen label decal burnt mirrorg seatc harness banner ledgreen tread_plate label2 shift block2 groove drycarb vinyl hide basket quilt pile roofcloth timber print scale satinp crackle moulded enamel padded thread lace linen trimpad rubbermat rubberp paper amberlens lampwhite strap spacer stitch sealer alu suede plaid'.split(); ID = {k: i for i, k in enumerate(MATS)}; ROOM = 'vinyl hide basket quilt pile roofcloth timber print scale satinp crackle moulded enamel padded thread lace linen trimpad rubbermat rubberp paper amberlens lampwhite chrome dial strap gloss mirrorg spacer stitch sealer alu suede galv seatc harness weave flock cagep plaid interior plastic plastic2 trimtex webbing'.split(); SHEER = ('lens', 'glass', 'cover', 'smoke', 'redcover') # seen through, and laid over the rest in this order
# Places 0 to 13 are the same in every car: body, wheels, steering wheel, calipers, the body without its sway, two needles, and the engine, which rocks on its mounts. The parts that can come off follow.
FIXED = ['body', 'wheel0', 'wheel1', 'wheel2', 'wheel3', 'steer', 'caliper0', 'caliper1', 'caliper2', 'caliper3', 'frame', 'needle0', 'needle1', 'engine']; MOST = 64
class Car:
    def __init__(s, id): s.id, s.t0, s.P, s.N, s.U, s.M, s.B, s.names, s.parts, s.pieces = id, time.time(), [], [], [], [], [], list(FIXED), [], 0
    def bone(s, name):
        if name not in s.names: s.names.append(name)
        assert len(s.names) <= MOST, 'too many parts'; return s.names.index(name)
    def put(s, p, n, u, m, bone='body'):
        """Triangles, three corners each: places, directions, picture coordinates."""
        p = np.asarray(p, np.float32).reshape(-1, 3); 
        if not len(p): return
        assert len(p) % 3 == 0; u = np.zeros((len(p), 2), np.float32) if u is None else np.asarray(u, np.float32); s.P.append(p); s.N.append(np.asarray(n, np.float32).reshape(-1, 3)); s.U.append(u); s.M.append(np.full(len(p), ID[m], np.uint8)); s.B.append(np.full(len(p), s.bone(bone) if isinstance(bone, str) else bone, np.uint8)); s.pieces += 1
    def part(s, name, mass, hold, hinge=None, on='body', glass=False, soft=0.):
        """A part that can come off. mass in kg; hold: list of (place, newtons it takes to tear out); hinge: (place, axis, furthest angle), about which it swings when everything but the hinge has let go; soft: how easily it is bent, 0 to 1."""
        s.parts.append(dict(name=name, mass=mass, hold=[dict(p=[round(float(x), 3) for x in p], f=f) for p, f in hold], hinge=None if hinge is None else dict(p=[round(float(x), 3) for x in hinge[0]], a=[round(float(x), 4) for x in hinge[1]], max=round(hinge[2], 3)), on=on, glass=glass, soft=soft))
    def obj(s, o, m=None, bone='body', scale=1.):
        """A Blender object, in game axes already, with its modifiers applied."""
        d = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = d.to_mesh(); W = np.array(o.matrix_world); p, n, u, k = arrays(me, W); 
        for i in np.unique(k): c = np.repeat(k == i, 3); s.put(p[c] * scale, n[c], u[c], m or o.data.materials[i].name.split('.')[0], bone)
        d.to_mesh_clear()
    def write(s, root, head, eyes=(), RAY=48, workers=4, room=None):
        """eyes: where cameras sit inside the car. room: (lowest corner, highest corner) of a cabin seen from close by, which gets three times the rays and is then smoothed, because in the dark every step of light shows."""
        P, N, U, M, B = map(np.concatenate, (s.P, s.N, s.U, s.M, s.B)); s.P, s.N, s.U, s.M, s.B = [], [], [], [], []; bpy.ops.wm.read_factory_settings(use_empty=True); print(f'{s.id}: {s.pieces} pieces, {len(P) // 3} triangles, {len(s.names)} bones, size {P.min(0).round(2)} to {P.max(0).round(2)}', flush=True); n = len(P) // 3
        key = np.concatenate([np.round(P * 5000), np.round(N * 80), np.round(U * 2048), M[:, None], B[:, None]], 1).astype(np.int32); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); del key; dots = P[first].tolist(); web = inv.reshape(-1, 3); tree = lambda ids: BVHTree.FromPolygons(dots, web[ids].tolist()); tm_ = M.reshape(-1, 3)[:, 0]; solid = ~np.isin(tm_, [ID[k] for k in SHEER]); lay = np.zeros(len(tm_), np.uint8)
        for j, k in enumerate(SHEER): lay[tm_ == ID[k]] = j
        tb = B.reshape(-1, 3)[:, 0]
        ids = np.where(solid)[0]; whole = tree(ids); parted = np.zeros(MOST, bool); parted[[s.names.index(p['name']) for p in s.parts if p['name'] in s.names]] = True; owner = tb[ids]; g = (1 + 5 ** .5) / 2
        own = {b: tree(np.where(solid & (tb == b))[0]) for b in np.unique(tb) if b in (1, 2, 3, 4) or parted[b]}; fan = lambda RAY: [(math.sqrt(1 - (z := math.sqrt((i + .5) / RAY)) ** 2) * math.cos(2 * math.pi * i / g), math.sqrt(1 - z * z) * math.sin(2 * math.pi * i / g), z) for i in range(RAY)]; H = fan(RAY); H3 = fan(RAY * 3); Pf = P[first]; close = np.zeros(len(first), bool) if room is None else ((Pf > room[0]) & (Pf < room[1])).all(1) & np.isin(M[first], [ID[k] for k in ROOM])
        u = len(first); shut = np.frombuffer(mmap.mmap(-1, u * 4), np.float32); free = np.frombuffer(mmap.mmap(-1, u * 4), np.float32); lid = np.frombuffer(mmap.mmap(-1, u), np.uint8); seen = np.frombuffer(mmap.mmap(-1, n), np.uint8); lit = np.frombuffer(mmap.mmap(-1, u), np.uint8); corner = inv.reshape(-1, 3); near = lambda d: 1. if d > 6 else min(.22, d * .16) if d > .015 else 0.
        def bake(todo):
            for k in todo:
                i = int(first[k]); b = int(B[i]); spin = 1 <= b <= 4; n_ = V(N[i].tolist()); t = V((0, 1, 0) if abs(n_.y) < .9 else (1, 0, 0)).cross(n_).normalized(); f = n_.cross(t); o = V(P[i].tolist()) + n_ * .002; c = 0.; more = {}; alone = 0.; rays = H3 if close[k] else H; many = len(rays)
                for hx, hy, hz in rays:
                    d = t * hx + f * hy + n_ * hz
                    if spin: r = own[b].ray_cast(o, d, 6.); c += 1. if r[0] is None else near(r[3]); continue # a wheel turns, so it may only be shaded by itself, or its shadows would turn with it
                    r = whole.ray_cast(o, d, 6.)
                    if r[0] is None: c += 1.; alone += 1.; continue
                    c += near(r[3]); w = int(owner[r[2]])
                    if parted[b]: q = own[b].ray_cast(o, d, 6.); alone += 1. if q[0] is None else near(q[3])
                    elif parted[w]: # what this point would see with the panel in front of it gone
                        at, left, step = r[0], 6. - r[3], 0
                        while step < 6:
                            q = whole.ray_cast(at + d * .0015, d, left); step += 1
                            if q[0] is None: more[w] = more.get(w, 0) + 1. - near(r[3]); break
                            if int(owner[q[2]]) != w: more[w] = more.get(w, 0) + max(0., near((q[0] - o).length) - near(r[3])); break
                            at, left = q[0], left - q[3]
                lit[k] = c >= 1.; shut[k] = c / many * (.72 if spin else 1.)
                if parted[b]: free[k] = max(alone / many, shut[k]); lid[k] = b
                elif more: w = max(more, key=more.get); free[k] = min(1., (c + more[w]) / many); lid[k] = w
                else: free[k] = shut[k]; lid[k] = 0
        def share(job, count):
            kids = []
            for w in range(workers):
                pid = os.fork()
                if pid == 0:
                    try: job(range(w, count, workers))
                    except BaseException as e: print('bake failed', repr(e), flush=True); os._exit(1)
                    os._exit(0)
                kids.append(pid)
            assert all(os.waitpid(p, 0)[1] == 0 for p in kids), 'the light could not be baked'
        old = dict(np.load(os.environ['KEEP'])) if os.path.exists(os.environ.get('KEEP', '')) else None; label = (np.concatenate([np.round(P[first] * 2000), np.round(N[first] * 40), M[first][:, None], B[first][:, None]], 1).astype(np.int64).astype(np.uint64) * np.random.default_rng(5).integers(1, 2 ** 63, 8, dtype=np.uint64)).sum(1, dtype=np.uint64); todo_ = np.arange(u)
        if old: # KEEP=<file of an earlier bake>
            o = np.argsort(old['label']); at = np.searchsorted(old['label'], label, sorter=o); at = o[np.minimum(at, len(o) - 1)]; same = (old['label'][at] == label) & ~close; shut[same], free[same], lid[same], lit[same] = old['shut'][at[same]], old['free'][at[same]], old['lid'][at[same]], old['lit'][at[same]]; todo_ = np.where(~same)[0]; print(f'{same.sum()} of {u} points keep their light', flush=True)
        share(lambda r: bake(todo_[r.start::r.step]), len(todo_))
        
        if close.any(): # even out what is left of the grain: every point takes on some of its neighbours' light, as long as they face much the same way
            tri_ = inv.reshape(-1, 3); e = np.concatenate([tri_[:, [0, 1]], tri_[:, [1, 2]], tri_[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); e = e[close[e[:, 0]] & close[e[:, 1]]]; Nf = N[first]; e = e[(np.einsum('ij,ij->i', Nf[e[:, 0]], Nf[e[:, 1]]) > .75) & (B[first][e[:, 0]] == B[first][e[:, 1]])]
            for a in (shut, free):
                for _ in range(3): total = np.bincount(e[:, 0], a[e[:, 1]], u); count = np.bincount(e[:, 0], minlength=u); w = close & (count > 0); a[w] = .4 * a[w] + .6 * total[w] / count[w]
        # Which triangles can be seen at all while nothing is broken? The rest are left out of the picture until something opens, so a full engine bay costs nothing on a whole car. Whatever moves blocks no view, glass blocks none, and a way out that passes under the car only counts from under the car (the game draws everything then).
        moves = np.array([any(k.startswith(q) for q in ('wheel', 'caliper', 'steer', 'needle', 'engine', 'arm', 'strut', 'spring', 'axle', 'shaft')) for k in s.names] + [False] * MOST)[:MOST]; still = np.where(solid & ~moves[tb])[0]; wall = tree(still); del dots; gc.collect(); gc.freeze(); Q = 110; ball = [(math.sqrt(max(0, 1 - y * y)) * math.cos(2 * math.pi * i / g), y, math.sqrt(max(0, 1 - y * y)) * math.sin(2 * math.pi * i / g)) for i in range(Q) for y in (1 - 2 * (i + .5) / Q,)]; look = [V((e[0] + a, e[1] + b, e[2] + c)) for e in eyes for a, b, c in ((0, 0, 0), (.06, .02, 0), (-.06, .02, 0), (0, .05, .05), (0, -.05, .05), (0, 0, -.06))]; ex, ez = 1.0, float(np.abs(P[:, 2]).max()) + .02
        def view(todo):
            for k in todo:
                if not solid[k] or moves[tb[k]] and names_out[tb[k]] or lit[corner[k]].any() and not low[k]: seen[k] = 1; continue
                a, b, c = (V(P[k * 3 + j].tolist()) for j in range(3)); nn = (b - a).cross(c - a)
                if nn.length < 1e-12: continue
                nn.normalize(); r = (k * .618034) % 1; mid = (a + b + c) / 3; spots = (mid, mid.lerp((a, b, c)[k % 3], .5 + .4 * r))
                for sp in spots:
                    for e in look:
                        d = e - sp; l = d.length; d /= l; h = wall.ray_cast(sp + nn * (.0008 if d.dot(nn) > 0 else -.0008), d, l)
                        if h[0] is None: seen[k] = 1; break
                    if seen[k]: break
                    for x, y, z in ball:
                        d = V((x, y, z)); o = sp + nn * (.0008 if d.dot(nn) > 0 else -.0008)
                        if y < 0: # how high is it when it leaves the car?
                            t = min((math.copysign(ex, x) - o.x) / x if abs(x) > 1e-6 else 9, (math.copysign(ez, z) - o.z) / z if abs(z) > 1e-6 else 9)
                            if o.y + y * t < .12: continue
                        if wall.ray_cast(o, d, 6.)[0] is None: seen[k] = 1; break
                    if seen[k]: break
        names_out = np.array([k.startswith(('wheel', 'caliper', 'steer', 'needle')) for k in s.names] + [False] * MOST)[:MOST]; low = P.reshape(-1, 3, 3)[:, :, 1].min(1) < .75; seal = label[web[:, 0]] + label[web[:, 1]] * np.uint64(3) + label[web[:, 2]] * np.uint64(7); left = np.arange(n)
        if old: o = np.argsort(old['seal']); q = old['seal'][o]; at = o[np.minimum(np.searchsorted(q, seal), len(o) - 1)]; same = (old['seal'][at] == seal) & ~close[web].any(1); seen[same] = old['seen'][at[same]]; left = np.where(~same)[0]
        share(lambda r: view(left[r.start::r.step]), len(left))
        if os.environ.get('SAVE'): np.savez(os.environ['SAVE'], label=label, shut=shut, free=free, lid=lid, lit=lit, seal=seal, seen=seen)
        _, spot = np.unique(np.round(P * 1000).astype(np.int32), axis=0, return_inverse=True); spot = spot.reshape(-1, 3); hot = np.zeros(spot.max() + 1, bool); hot[spot[(seen > 0) & solid]] = True; show = solid & ((seen > 0) | hot[spot].any(1)) # and everything that touches one of them, to be safe
        gw, gh, gx, gz = 48, 96, 1.6, 3.2; under = np.zeros((gh, gw), np.uint8)
        for j in range(gh):
            for i in range(gw): o = V(((i + .5) / gw * 2 * gx - gx, .004, (j + .5) / gh * 2 * gz - gz)); under[j, i] = int(sum(1 for hx, hy, hz in H if whole.ray_cast(o, V((hx, hz, hy)), 8.)[0] is None) / RAY * 255)
        v = np.zeros(u, np.dtype([('p', '<f4', 3), ('n', '<i2', 4), ('i', 'u1', 4), ('u', '<f2', 2)])); v['p'] = P[first]; v['n'][:, :3] = np.round(N[first] * 32767); v['n'][:, 3] = np.round(shut * 32767); v['i'][:, 0] = B[first]; v['i'][:, 1] = M[first]; v['i'][:, 2] = np.round(free * 255); v['i'][:, 3] = lid; v['u'] = U[first]
        tri = inv.reshape(-1, 3); good = (tri[:, 0] != tri[:, 1]) & (tri[:, 1] != tri[:, 2]) & (tri[:, 0] != tri[:, 2]); t = np.concatenate([tri[good & show], tri[good & solid & ~show], *(tri[good & ~solid & (lay == j)] for j in range(len(SHEER)))]).astype('<u4')
        for q in s.parts: # where each part's middle is, and the box it fills, from what was actually put in it
            k = B == s.bone(q['name']); assert k.any(), 'nothing in ' + q['name']; lo, hi = P[k].min(0), P[k].max(0); q.update(bone=s.names.index(q['name']), lo=lo.round(3).tolist(), hi=hi.round(3).tolist(), at=((lo + hi) / 2).round(3).tolist()); q['on'] = s.names.index(q['on'])
        for q in head.get('links', []): q['bones'] = [s.names.index(k) for k in q['bones']]
        hd = json.dumps(dict(id=s.id, vertices=u, indices=int(t.size), seen=int((good & show).sum() * 3), solid=int((good & solid).sum() * 3), stride=28, bones=len(s.names), parts=s.parts, **head, under=dict(w=gw, h=gh, x=gx, z=gz)), separators=(',', ':')).encode(); hd += b' ' * (-len(hd) % 4); os.makedirs(root + '/art/source/models/cars', exist_ok=True); out = f'{root}/art/source/models/cars/{s.id}.bin' # thin.mjs makes the game's copy from this
        with open(out, 'wb') as f: f.write(np.uint32(len(hd)).tobytes() + hd + v.tobytes() + t.tobytes() + under.tobytes())
        print(f'{s.id}: {u} points, {t.size // 3} triangles, {int((good & show).sum())} of them in sight while it is whole, {len(s.parts)} parts that come off, {os.path.getsize(out) / 1e6:.1f} MB, {time.time() - s.t0:.0f} s', flush=True)
def arrays(me, W):
    """Corners of a mesh's triangles: places, directions, picture coordinates, and each triangle's material number."""
    me.calc_loop_triangles(); n = len(me.loop_triangles); li = np.zeros(n * 3, np.int32); me.loop_triangles.foreach_get('loops', li); vi = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); cn = np.zeros(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3); mi = np.zeros(n, np.int32); me.loop_triangles.foreach_get('material_index', mi); uv = np.zeros((len(me.loops), 2), np.float32)
    if me.uv_layers: f = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', f); uv = f.reshape(-1, 2); uv[:, 1] = 1 - uv[:, 1]
    co = co @ W[:3, :3].T + W[:3, 3]; cn = cn @ np.linalg.inv(W[:3, :3]); cn /= np.maximum(np.linalg.norm(cn, axis=1, keepdims=True), 1e-9); q = co[vi[li]]; m = cn[li]
    if np.linalg.det(W[:3, :3]) < 0: k = np.arange(n * 3).reshape(-1, 3)[:, ::-1].reshape(-1); q, m, uv2 = q[k], m[k], uv[li][k]; return q, m, uv2, mi
    return q, m, uv[li], mi
def loose(p):
    """Which connected piece each triangle belongs to."""
    _, inv = np.unique(np.round(p * 20000).astype(np.int64), axis=0, return_inverse=True); t = inv.reshape(-1, 3); lab = np.arange(t.max() + 1)
    while True:
        m = lab[t].min(1); new = lab.copy(); [np.minimum.at(new, t[:, k], m) for k in range(3)]; new = new[new]
        if (new == lab).all(): return lab[t[:, 0]]
        lab = new
def edges(p, n, depth, turn=.35):
    """The folded edge of a panel that was cut out: a strip that runs inward from every open edge, the way sheet metal is turned over. Returns places and directions."""
    q, inv = np.unique(np.round(p * 20000).astype(np.int64), axis=0, return_inverse=True); inv = inv.reshape(-1); t = inv.reshape(-1, 3); E = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); lo, hi = E.min(1), E.max(1); k = lo.astype(np.int64) * (len(q) + 1) + hi; _, i, c = np.unique(k, return_index=True, return_counts=True); E = E[i[c == 1]]; E = E[E[:, 0] != E[:, 1]]
    vn = np.zeros((len(q), 3)); np.add.at(vn, inv, n); vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9); at = np.zeros((len(q), 3)); at[inv] = p; a, b = E.T; along = at[b] - at[a]; side = np.cross(along, vn[a] + vn[b]); side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-12); sv = np.zeros((len(q), 3)); np.add.at(sv, a, side); np.add.at(sv, b, side); sv /= np.maximum(np.linalg.norm(sv, axis=1, keepdims=True), 1e-9)
    r = depth * turn; ring = [at, at - vn * r * .3 + 0 * sv, at - vn * depth, at - vn * depth - sv * depth * .6]; nn = [vn * .6 + sv, sv, sv - vn * .5, -vn]; out, dirs = [], []
    for j in range(3):
        A, C, na, nc = ring[j], ring[j + 1], nn[j], nn[j + 1]
        for x in ((A[a], na[a]), (A[b], na[b]), (C[b], nc[b]), (A[a], na[a]), (C[b], nc[b]), (C[a], nc[a])): out.append(x[0]); dirs.append(x[1])
    P = np.stack([np.stack(out[j * 6:j * 6 + 6], 1).reshape(-1, 3) for j in range(3)]).reshape(-1, 3); D = np.stack([np.stack(dirs[j * 6:j * 6 + 6], 1).reshape(-1, 3) for j in range(3)]).reshape(-1, 3); return P, D / np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-9)
def carve(p, n, u, inside, fine=.05):
    """Cuts triangles along the outline of a region: inside(point) says which side a point is on. Returns the triangles (place, direction, picture) in it and those outside. The cut runs exactly along the outline, not along the triangles."""
    out = ([], []); todo = [(np.asarray(p[i:i + 3], float), np.asarray(n[i:i + 3], float), np.asarray(u[i:i + 3], float)) for i in range(0, len(p), 3)]; add = lambda side, vs: out[0 if side else 1].append(tuple(np.stack([v[k] for v in vs]) for k in range(3)))
    while todo:
        q = todo.pop(); a = q[0]; k = [inside(x) for x in a]; e = [float(np.linalg.norm(a[i] - a[(i + 1) % 3])) for i in range(3)]; j = int(np.argmax(e))
        if e[j] > fine:
            if all(x == k[0] for x in k) and all(inside(x) == k[0] for x in [a.mean(0)] + [a[i] * (1 - t) + a[(i + 1) % 3] * t for i in range(3) for t in (.25, .5, .75)]): out[0 if k[0] else 1].append(q); continue
            i, l, o = j, (j + 1) % 3, (j + 2) % 3
            for x, y in ((i, None), (None, l)): todo.append(tuple(np.stack([(w[i] + w[l]) / 2 if t is None else w[t] for t in (x, y, o)]) for w in q))
            continue
        if all(x == k[0] for x in k): out[0 if k[0] else 1].append(q); continue
        o = [i for i in range(3) if k.count(k[i]) == 1][0]; V3 = lambda i: tuple(w[i] for w in q); mix = lambda A, B, t: tuple(x * (1 - t) + y * t for x, y in zip(A, B)); cut = [] # one corner lies on the other side: find where the outline crosses its two edges
        for r in ((o + 1) % 3, (o + 2) % 3):
            lo, hi = 0., 1.
            for _ in range(9): m = (lo + hi) / 2; lo, hi = (m, hi) if inside(a[o] * (1 - m) + a[r] * m) == k[o] else (lo, m)
            cut.append(mix(V3(o), V3(r), (lo + hi) / 2))
        add(k[o], [V3(o), cut[0], cut[1]]); add(not k[o], [cut[0], V3((o + 1) % 3), V3((o + 2) % 3)]); add(not k[o], [cut[0], V3((o + 2) % 3), cut[1]])
    return [tuple(np.concatenate([q[k] for q in w]) if w else np.zeros((0, 2 if k == 2 else 3)) for k in range(3)) for w in out]
def rim(p, n, way, depth, keep=None):
    """A wall that runs from every open edge of a sheet in one direction: the side of a door, or the jamb it closes against."""
    q, inv = np.unique(np.round(p * 20000).astype(np.int64), axis=0, return_inverse=True); inv = inv.reshape(-1); t = inv.reshape(-1, 3); E = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); key = E.min(1).astype(np.int64) * (len(q) + 1) + E.max(1); _, i, c = np.unique(key, return_index=True, return_counts=True); E = E[i[c == 1]]; E = E[E[:, 0] != E[:, 1]]; at = np.zeros((len(q), 3)); at[inv] = p; vn = np.zeros((len(q), 3)); np.add.at(vn, inv, n)
    if keep is not None: E = E[np.array([keep(x) for x in (at[E[:, 0]] + at[E[:, 1]]) / 2], bool)] if len(E) else E
    if not len(E): return np.zeros((0, 3)), np.zeros((0, 3))
    a, b = E.T; way = np.asarray(way, float); side = np.cross(at[b] - at[a], way); side *= np.sign(np.sum(side * np.cross(at[b] - at[a], vn[a] + vn[b]), 1, keepdims=True)); side /= np.maximum(np.linalg.norm(side, axis=1, keepdims=True), 1e-12); sv = np.zeros((len(q), 3)); np.add.at(sv, a, side); np.add.at(sv, b, side); sv /= np.maximum(np.linalg.norm(sv, axis=1, keepdims=True), 1e-9); d = way * depth
    P = np.stack([at[a], at[b], at[b] + d, at[a], at[b] + d, at[a] + d], 1).reshape(-1, 3); N = np.stack([sv[a], sv[b], sv[b], sv[a], sv[b], sv[a]], 1).reshape(-1, 3); return P, N
def spline(pts, n):
    pts = np.array(pts, float); out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for t in np.arange(n) / n: out.append(.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1]); return np.array(out)
def grid(car, place, dirs, uv, m, bone):
    """A sheet given as rows and columns of points."""
    a, b = place.shape[0] - 1, place.shape[1] - 1; i, j = np.meshgrid(np.arange(a), np.arange(b), indexing='ij'); k = np.stack([(i, j), (i + 1, j), (i + 1, j + 1), (i, j), (i + 1, j + 1), (i, j + 1)], 0).reshape(6, 2, -1).transpose(2, 0, 1).reshape(-1, 2); car.put(place[k[:, 0], k[:, 1]], dirs[k[:, 0], k[:, 1]], uv[k[:, 0], k[:, 1]] if uv is not None else None, m, bone)
def tyre(car, w, centre, half, SEG=100):
    """A tyre turned on a lathe. half: from the bead behind the rim's flange to the middle of the tread, as (out along the axle, radius)."""
    half = spline(half, 6); prof = np.concatenate([half, half[-2::-1] * [-1, 1]]); arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]); pv = arc / arc[-1]; tg = np.gradient(prof, axis=0); pn = np.stack([tg[:, 1], -tg[:, 0]], 1); pn /= np.linalg.norm(pn, axis=1, keepdims=True); mid = half[len(half) // 3, 1]; pn *= np.sign(np.sum(pn * (prof - [0, mid]), axis=1, keepdims=True))
    c, out = np.array(centre), 1. if centre[0] > 0 else -1.; ang = np.arange(SEG + 1) / SEG * 2 * math.pi; ca, sa = np.cos(ang), np.sin(ang); one = np.ones(SEG + 1)
    grid(car, np.stack([c[0] + out * np.outer(one, prof[:, 0]), c[1] + np.outer(ca, prof[:, 1]), c[2] + np.outer(sa, prof[:, 1])], -1), np.stack([out * np.outer(one, pn[:, 0]), np.outer(ca, pn[:, 1]), np.outer(sa, pn[:, 1])], -1), np.stack([np.outer(np.arange(SEG + 1) / SEG, np.ones(len(prof))), np.outer(one, pv)], -1), 'tyre', f'wheel{w}'); return prof, pv
