"""Turns multi-million-triangle plant scans into game versions. Leaves: keep a random share of real leaves and enlarge them to hold crown density.
Wood: simplified geometry. Writes public/assets/plants.bin and art/plants.json (which textures each layer needs)."""
import bpy, sys, os, math, json, glob
import numpy as np
ROOT = sys.argv[sys.argv.index("--") + 1]; rng = np.random.default_rng(5); LAYERS, OUT, SHOW, BIG = [], [], [], []
def grab(d):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glob.glob(f"{ROOT}/art/source/{d}/*.gltf")[0]); res = []
    for o in [o for o in bpy.data.objects if o.type == "MESH"]:
        me = o.data; me.calc_loop_triangles(); n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); nt = len(me.loop_triangles); tri = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get("vertices", tri); mi = np.empty(nt, np.int32); me.loop_triangles.foreach_get("material_index", mi)
        lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv); uvl = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uvl); uv = np.zeros((n, 2), np.float32); uv[lv] = uvl.reshape(-1, 2); nr = np.empty(n * 3, np.float32); me.vertices.foreach_get("normal", nr); lay = []
        for m in me.materials:
            im = {}; 
            for nd in m.node_tree.nodes:
                if nd.type == "TEX_IMAGE" and nd.image: f = os.path.basename(bpy.path.abspath(nd.image.filepath)); im["n" if "_nor" in f else "r" if ("_arm" in f or "_rough" in f) else "c"] = f"{d}/textures/{f}"
            key = (im.get("c"), im.get("n"), im.get("r"), any(l.to_socket.name == "Alpha" for l in m.node_tree.links)); LAYERS.append(key) if key not in LAYERS else None; lay.append((LAYERS.index(key), key[3] or "leaves" in m.name))
        res.append(dict(name=o.name, co=co.reshape(-1, 3), tri=tri.reshape(-1, 3), uv=uv, nr=nr.reshape(-1, 3), mi=mi, lay=lay))
    return res
def compact(co, tri, *at): u, inv = np.unique(tri, return_inverse=True); return (co[u], inv.reshape(-1, 3)) + tuple(a[u] for a in at)
def components(n, tri): # connected pieces, by pointer jumping
    lab = np.arange(n)
    for _ in range(60):
        m = lab[tri].min(1); new = lab.copy(); [np.minimum.at(new, tri[:, k], m) for k in range(3)]; new = new[new]
        if (new == lab).all(): break
        lab = new
    return lab
def simplify(co, tri, uv, target, trim=False):
    if len(tri) <= target: return co, tri, uv, None
    _, first, inv = np.unique(np.round(co / 2e-4).astype(np.int64), axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); wt = inv[tri]; good = (wt[:, 0] != wt[:, 1]) & (wt[:, 1] != wt[:, 2]) & (wt[:, 0] != wt[:, 2]); wt, ot = wt[good], tri[good]; _, one = np.unique(np.sort(wt, 1), axis=0, return_index=True); wt, ot = wt[np.sort(one)], ot[np.sort(one)] # scans double every face; keep one side
    lab = components(len(first), wt); tl = lab[wt[:, 0]]; ids, pi, pc = np.unique(tl, return_inverse=True, return_counts=True); pi = pi.reshape(-1)
    if trim and len(ids) > 40:
        W = co[first]; lo = np.full((len(first), 3), 1e9); hi = -lo.copy(); [(np.minimum.at(lo[:, j], lab, W[:, j]), np.maximum.at(hi[:, j], lab, W[:, j])) for j in range(3)]; size = np.linalg.norm(hi[ids] - lo[ids], axis=1); order = np.argsort(-size); cost = np.cumsum(np.minimum(pc[order], np.maximum(8, pc[order] * target / len(wt) * 3))); keepn = max(1, int(np.searchsorted(cost, target * .8))); ok = np.zeros(len(ids), bool); ok[order[:keepn]] = True; wt, ot = wt[ok[pi]], ot[ok[pi]]; print(f"[plants]     wood: kept the {keepn} largest of {len(ids)} pieces, down to {size[order[keepn - 1]]:.2f} m")
        if len(wt) <= target: wt, ot = wt, ot
    me = bpy.data.meshes.new("w"); me.from_pydata(co[first].tolist(), [], wt.tolist()); u = me.uv_layers.new(name="uv"); u.data.foreach_set("uv", uv[ot].astype(np.float32).ravel()) if len(me.loops) == ot.size else None; ob = bpy.data.objects.new("w", me); bpy.context.scene.collection.objects.link(ob); md = ob.modifiers.new("d", "DECIMATE"); md.ratio = min(1., target / len(wt)); ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); ev.calc_loop_triangles()
    nv, nt, nl = len(ev.vertices), len(ev.loop_triangles), len(ev.loops); v = np.empty(nv * 3, np.float32); ev.vertices.foreach_get("co", v); v = v.reshape(-1, 3); lt = np.empty(nt * 3, np.int32); ev.loop_triangles.foreach_get("loops", lt); lv = np.empty(nl, np.int32); ev.loops.foreach_get("vertex_index", lv); lu = np.empty(nl * 2, np.float32); ev.uv_layers[0].data.foreach_get("uv", lu); lu = lu.reshape(-1, 2)
    key = np.concatenate([lv[:, None].astype(np.int64), np.round(lu * 4096).astype(np.int64)], 1); _, f2, i2 = np.unique(key, axis=0, return_index=True, return_inverse=True); i2 = i2.reshape(-1); bpy.data.objects.remove(ob); oc, ot2, ou = v[lv[f2]], i2[lt].reshape(-1, 3), lu[f2]; cell = np.ptp(oc, axis=0).max() / 900
    while len(ot2) > target * 1.25 and trim: # still too dense: snap vertices to a growing grid until it fits
        key = np.round(oc / cell).astype(np.int64); _, fi, iv = np.unique(key, axis=0, return_index=True, return_inverse=True); iv = iv.reshape(-1); t3 = iv[ot2]; g3 = (t3[:, 0] != t3[:, 1]) & (t3[:, 1] != t3[:, 2]) & (t3[:, 0] != t3[:, 2]); n3 = np.bincount(iv); avg = np.stack([np.bincount(iv, oc[:, j]) / n3 for j in range(3)], 1).astype(np.float32); t3, src = t3[g3], ot2[g3]; _, o1 = np.unique(np.sort(t3, 1), axis=0, return_index=True); t3, src = t3[o1], src[o1]
        if len(t3) <= target * 1.25 or cell > .4: return avg, t3, ou[fi], None
        cell *= 1.35
    return oc, ot2, ou, None
def normals(co, tri): f = np.cross(co[tri[:, 1]] - co[tri[:, 0]], co[tri[:, 2]] - co[tri[:, 0]]); n = np.zeros_like(co); [np.add.at(n, tri[:, k], f) for k in range(3)]; return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
def cards(co, tri, uv, nr, keep, grow):
    lab = components(len(co), tri); ids, inv, cnt = np.unique(lab, return_inverse=True, return_counts=True); inv = inv.reshape(-1); k = len(ids); S = lambda q: np.bincount(inv, q, k); cu, cv = S(uv[:, 0]) / cnt, S(uv[:, 1]) / cnt; du, dv = uv[:, 0] - cu[inv], uv[:, 1] - cv[inv]; c = np.stack([S(co[:, j]) / cnt for j in range(3)], 1); d = co - c[inv]
    uu, vv, uw = S(du * du), S(dv * dv), S(du * dv); det = uu * vv - uw ** 2; ok = (det > 1e-14) & (cnt >= 3); det = np.where(ok, det, 1); A = np.stack([(S(d[:, j] * du) * vv - S(d[:, j] * dv) * uw) / det for j in range(3)], 1); B = np.stack([(S(d[:, j] * dv) * uu - S(d[:, j] * du) * uw) / det for j in range(3)], 1); fit = np.sqrt(S(((d - A[inv] * du[:, None] - B[inv] * dv[:, None]) ** 2).sum(1)) / cnt) / np.maximum(np.sqrt(S((d ** 2).sum(1)) / cnt), 1e-9)
    lo = np.full((k, 2), 9.); hi = np.full((k, 2), -9.); [(np.minimum.at(lo[:, j], inv, uv[:, j]), np.maximum.at(hi[:, j], inv, uv[:, j])) for j in (0, 1)]; n = np.stack([S(nr[:, j]) for j in range(3)], 1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); pick = np.nonzero(ok & (rng.random(k) < keep / max(ok.sum(), 1)))[0]; fr = len(pick) / k; g = min(grow, fr ** -.5); P, U, N = [], [], []
    for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)): u = np.where(a, hi[pick, 0], lo[pick, 0]); v = np.where(b, hi[pick, 1], lo[pick, 1]); P.append(c[pick] + (A[pick] * (u - cu[pick])[:, None] + B[pick] * (v - cv[pick])[:, None]) * g); U.append(np.stack([u, v], 1)); N.append(n[pick])
    m = len(pick); i = np.arange(m); return np.concatenate(P).astype(np.float32), np.concatenate([np.stack([i, i + m, i + 2 * m], 1), np.stack([i, i + 2 * m, i + 3 * m], 1)]), np.concatenate(U).astype(np.float32), np.concatenate(N).astype(np.float32), k, cnt.mean(), fr, g, float(np.median(fit[ok]))
def emit(name, parts, kind, lod): # parts: (co, tri, uv, normal, layer, leaf)
    P = np.concatenate([p[0] for p in parts]); lo, hi = P.min(0), P.max(0); cc, H = (lo + hi) / 2, hi[2]; leafP = np.concatenate([p[0] for p in parts if p[5]] or [P]); ctr = leafP.mean(0); rad = np.percentile(np.linalg.norm((leafP - ctr) / np.maximum(leafP.std(0), 1e-3), axis=1), 96); V = []; T = []; o = 0
    for co, tri, uv, nr, lay, leaf in parts:
        q = (co - ctr) / np.maximum(leafP.std(0), 1e-3); r = np.linalg.norm(q, axis=1) / rad; n = nr
        if leaf and kind == "tree": out = (co - ctr) / np.maximum(np.linalg.norm(co - ctr, axis=1, keepdims=True), 1e-6); n = nr * np.where((nr * out).sum(1, keepdims=True) < 0, -1, 1) * .45 + out * .75; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9) # crowns shade as soft volumes
        ao = np.clip(.30 + .75 * r ** 1.6, 0, 1) if kind == "tree" else np.clip(.35 + .65 * (co[:, 2] / max(H, .01)) ** .7, 0, 1); hgt = np.clip(co[:, 2] / max(H, .01), 0, 1); sway = np.clip(hgt ** 1.5 * (1. if leaf else .6), 0, 1)
        v = np.zeros(len(co), np.dtype([("p", "<f4", 3), ("n", "i1", 4), ("uv", "<f2", 2), ("i", "u1", 4)])); v["p"] = np.stack([co[:, 0], co[:, 2], -co[:, 1]], 1); v["n"][:, :3] = np.round(np.stack([n[:, 0], n[:, 2], -n[:, 1]], 1) * 127); v["uv"] = np.stack([uv[:, 0], 1 - uv[:, 1]], 1); v["i"] = np.stack([np.full(len(co), lay), np.round(sway * 255), np.round(ao * 255), np.full(len(co), 1 if leaf else 0)], 1); V.append(v); T.append(tri + o); o += len(co)
    nt = sum(len(p[1]) for p in parts); lim = {("tree", 0): 85e3, ("tree", 1): 18e3, ("tree", 2): 3.5e3, ("hedge", 0): 6e3}.get((kind, lod), 4.5e3); BIG.append(f"{name} lod{lod} {nt / 1e3:.0f}k > {lim / 1e3:.0f}k") if nt > lim else None
    OUT.append((dict(name=name, kind=kind, lod=lod, height=float(H), radius=float(np.linalg.norm((hi - lo)[:2]) / 2)), np.concatenate(V), np.concatenate(T))); print(f"[plants] {name} lod{lod}: {sum(len(t) for t in T) / 1e3:.1f}k tris, {H:.1f} m tall")
for d, budgets in (("jacaranda_tree", ((30e3, 14e3, 2.4), (7e3, 2.5e3, 4.2), (1300, 350, 9.))), ("island_tree_01", ((26e3, 14e3, 2.), (6e3, 2.5e3, 3.6), (1100, 300, 8.))), ("tree_small_02", ((24e3, 9e3, 2.), (6e3, 2e3, 3.2), (1000, 300, 7.)))):
    g = grab(d)[0]; leafm = [i for i, l in enumerate(g["lay"]) if l[1]]
    for lod, (lt, wt, grow) in enumerate(budgets):
        parts = []; wood = [i for i in range(len(g["lay"])) if i not in leafm]; tot = sum((g["mi"] == i).sum() for i in wood)
        for i in range(len(g["lay"])):
            t = g["tri"][g["mi"] == i]
            if not len(t): continue
            co, tr, uv, nr = compact(g["co"], t, g["uv"], g["nr"])
            if i in leafm: co, tr, uv, nr, k, mean, fr, s, fe = cards(co, tr, uv, nr, lt, grow); print(f"[plants]   {d}: {k} leaves, keeping {fr * 100:.0f}% enlarged x{s:.2f}, flattening error {fe * 100:.0f}% of leaf size")
            else: co, tr, uv, _ = simplify(co, tr, uv, int(wt * len(t) / tot), True); nr = normals(co, tr)
            parts.append((co, tr, uv, nr, g["lay"][i][0], i in leafm))
        emit(d, parts, "tree", lod)
# hedgerow sections: real leaves from the field tree, packed into a trimmed-but-shaggy hedge
g = grab("island_tree_01")[0]; li = [i for i, l in enumerate(g["lay"]) if l[1]][0]; co, tr, uv, nr = compact(g["co"], g["tri"][g["mi"] == li], g["uv"], g["nr"]); q0, _, u0, n0, *_ = cards(co, tr, uv, nr, 9000, 1.); m0 = len(q0) // 4; Q, U4 = q0.reshape(4, m0, 3), u0.reshape(4, m0, 2); qc = Q.mean(0)
for v in range(2):
    for lod, (cnt, sc) in enumerate(((2600, 1.9), (800, 3.3), (200, 6.2))):
        pk = rng.integers(0, m0, cnt); L, Wd, Ht = 3.1, .62, 1.55; x = rng.uniform(-L / 2, L / 2, cnt); a = rng.uniform(-.12, math.pi + .12, cnt); rr = rng.uniform(.72, 1.06, cnt) ** .5 * (1 + .10 * np.sin(x * 4.1 + v * 2) + .08 * np.sin(x * 9.7 + a * 3 + v)); c, s_ = np.cos(a), np.sin(a); y = np.sign(c) * np.abs(c) ** .6 * Wd * rr; z = np.maximum(.05, np.abs(s_) ** .55 * Ht * rr * np.sign(np.maximum(s_, .02))); low = rng.random(cnt) < .34; z = np.where(low, rng.uniform(.04, 1.1, cnt), z); y = np.where(low, np.sign(c) * Wd * rng.uniform(.8, 1.05, cnt), y); P = np.stack([x, y, z], 1); ang = rng.uniform(0, math.tau, cnt); ca, sa = np.cos(ang)[None, :], np.sin(ang)[None, :]; d4 = (Q[:, pk] - qc[pk][None]) * sc; R4 = np.stack([d4[..., 0] * ca - d4[..., 1] * sa, d4[..., 0] * sa + d4[..., 1] * ca, d4[..., 2]], -1); co4 = (P[None] + R4).reshape(-1, 3).astype(np.float32); co4[:, 2] = np.maximum(co4[:, 2], 0); out = np.stack([x * 0, y / Wd, np.maximum(z - .55, 0) / Ht * 1.3], 1) + rng.normal(0, .28, (cnt, 3)); out /= np.linalg.norm(out, axis=1, keepdims=True); i = np.arange(cnt); t4 = np.concatenate([np.stack([i, i + cnt, i + 2 * cnt], 1), np.stack([i, i + 2 * cnt, i + 3 * cnt], 1)]); emit(f"hedge_{v}", [(co4, t4, U4[:, pk].reshape(-1, 2).astype(np.float32), np.tile(out, (4, 1)).astype(np.float32), g["lay"][li][0], True)], "hedge", lod)
for d, cap, most in (("shrub_04", 2500, 4), ("shrub_01", 2500, 5), ("shrub_03", 1200, 3), ("nettle_plant", 1800, 4), ("fern_02", 1600, 4), ("dandelion_01", 1600, 4), ("celandine_01", 1400, 4), ("periwinkle_plant", 2200, 3), ("weed_plant_02", 1500, 3), ("grass_medium_01", 420, 17), ("grass_medium_02", 420, 5)):
    n = 0
    for g in grab(d):
        if n >= most: break
        co, tr, uv, nr = compact(g["co"], g["tri"], g["uv"], g["nr"])
        if d in ("shrub_04", "shrub_01"): # several sprigs in one mesh: split them apart along x
            lab = components(len(co), tr); xs = np.array([co[lab == l][:, 0].mean() for l in np.unique(lab)]); pieces = []; order = np.argsort(co[:, 0]); gaps = np.nonzero(np.diff(co[order, 0]) > .012)[0]; edges = [-1e9] + [float((co[order[q], 0] + co[order[q + 1], 0]) / 2) for q in gaps] + [1e9]; cx = co[tr].mean(1)[:, 0]; pieces = [tr[(cx > a) & (cx <= b)] for a, b in zip(edges[:-1], edges[1:])]; pieces = [p for p in pieces if len(p) > 200][:most]
        else: pieces = [tr]
        for p in pieces:
            c2, t2, u2, n2 = compact(co, p, uv, nr); c2 = c2 - np.array([(c2[:, 0].min() + c2[:, 0].max()) / 2, (c2[:, 1].min() + c2[:, 1].max()) / 2, min(0, c2[:, 2].min())], np.float32)
            if len(t2) > cap: c2, t2, u2, _ = simplify(c2, t2, u2, cap); n2 = normals(c2, t2)
            emit(f"{d}_{n}", [(c2, t2, u2, n2, g["lay"][0][0], True)], "plant", 0); n += 1
hd, blobs, off = [], [], 0
for m, v, t in OUT: b1, b2 = v.tobytes(), t.astype("<u4").tobytes(); hd.append(m | dict(v=off, vc=len(v), i=off + len(b1), ic=int(t.size))); blobs += [b1, b2]; off += len(b1) + len(b2)
h = json.dumps({"stride": 24, "layers": len(LAYERS), "meshes": hd}).encode(); h += b" " * (-len(h) % 4); open(f"{ROOT}/public/assets/plants.bin", "wb").write(np.uint32(len(h)).tobytes() + h + b"".join(blobs)); json.dump(LAYERS, open(f"{ROOT}/art/plants.json", "w"), indent=1); MASK = [next(iter(sorted(q for q in glob.glob(f"{ROOT}/art/source/{c.split('/')[0]}/textures/*") if any(k in q.lower() for k in ('alpha', 'opacity', 'mask')) and (not 'leaves' in c or 'lea' in os.path.basename(q) or True))), None) if al else None for c, n, r_, al in LAYERS]; json.dump([list(l) + [os.path.relpath(m, f"{ROOT}/art/source") if m else None] for l, m in zip(LAYERS, MASK)], open(f"{ROOT}/art/plants.json", "w"), indent=1); print("[plants] layers without a leaf mask:", [c for (c, n, r_, al), m in zip(LAYERS, MASK) if al and not m] or "none"); print(f"[plants] {len(OUT)} meshes, {len(LAYERS)} texture layers, {off / 1e6:.1f} MB")
# ---- look check: near and far versions side by side, real materials, real sky
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; mats = []
for (c, n, r, al), mk in zip(LAYERS, MASK):
    mt = bpy.data.materials.new("l"); mt.use_nodes = True; N = mt.node_tree; p = N.nodes["Principled BSDF"]; tx = N.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(f"{ROOT}/art/source/{c}"); N.links.new(tx.outputs[0], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = .6
    if mk: ta = N.nodes.new("ShaderNodeTexImage"); ta.image = bpy.data.images.load(mk); ta.image.colorspace_settings.name = "Non-Color"; tr_ = N.nodes.new("ShaderNodeBsdfTranslucent"); N.links.new(tx.outputs[0], tr_.inputs[0]); mx = N.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = .45; cut = N.nodes.new("ShaderNodeMixShader"); tp = N.nodes.new("ShaderNodeBsdfTransparent"); out = N.nodes["Material Output"]; N.links.new(p.outputs[0], mx.inputs[1]); N.links.new(tr_.outputs[0], mx.inputs[2]); N.links.new(ta.outputs[0], cut.inputs[0]); N.links.new(tp.outputs[0], cut.inputs[1]); N.links.new(mx.outputs[0], cut.inputs[2]); N.links.new(cut.outputs[0], out.inputs[0])
    mats.append(mt)
x = 0
for m, v, t in [o for o in OUT if o[0]["kind"] == "tree"] + [o for o in OUT if o[0]["kind"] == "plant"][::9] + [o for o in OUT if o[0]["kind"] == "hedge"][:3]:
    me = bpy.data.meshes.new(m["name"]); pos = np.stack([v["p"][:, 0], -v["p"][:, 2], v["p"][:, 1]], 1); me.from_pydata(pos.tolist(), [], t.tolist()); u = me.uv_layers.new(name="uv"); li = np.array([l.vertex_index for l in me.loops]); u.data.foreach_set("uv", np.stack([v["uv"][li, 0], 1 - v["uv"][li, 1]], 1).astype(np.float32).ravel()); [me.materials.append(k) for k in mats]; me.polygons.foreach_set("material_index", v["i"][t[:, 0], 0].astype(np.int32)); me.update(); ob = bpy.data.objects.new(m["name"], me); S.collection.objects.link(ob)
    k = 9 / m["height"] if m["kind"] == "tree" else (1. if m["kind"] == "hedge" else 1.1 / max(m["height"], .05)); ob.scale = (k, k, k)
    if m["kind"] == "tree": w = m["radius"] * k; x += w * .8; ob.location = (x, 0, 0); x += w * .8
    else: SHOW.append(ob)
[setattr(o, "location", (x * (i + .5) / len(SHOW), -9, 0)) for i, o in enumerate(SHOW)]; bpy.ops.mesh.primitive_plane_add(size=600); g = bpy.context.object; gm = bpy.data.materials.new("g"); gm.use_nodes = True; gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.09, .12, .04, 1); g.data.materials.append(gm)
W = bpy.data.worlds.new("w"); S.world = W; W.use_nodes = True; e = W.node_tree.nodes.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(glob.glob(f"{ROOT}/art/source/spaichingen_hill/*.hdr")[0]); mp = W.node_tree.nodes.new('ShaderNodeMapping'); tc = W.node_tree.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value[2] = 2.9; W.node_tree.links.new(tc.outputs['Generated'], mp.inputs[0]); W.node_tree.links.new(mp.outputs[0], e.inputs[0]); W.node_tree.links.new(e.outputs[0], W.node_tree.nodes["Background"].inputs[0]); S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = 24; S.cycles.use_denoising = True; S.view_settings.view_transform = "AgX"; S.render.resolution_x, S.render.resolution_y = 1900, 760; from mathutils import Vector
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; cam.data.lens = 50; cam.location = (x / 2, -x * 1.30, 2.2); cam.rotation_euler = (Vector((x / 2, 0, 4.3)) - cam.location).to_track_quat("-Z", "Y").to_euler(); S.render.filepath = f"{ROOT}/art/shots/plants.png"; bpy.ops.render.render(write_still=True); print("[plants] over budget:", BIG or "none"); sys.exit(1 if BIG else 0)
