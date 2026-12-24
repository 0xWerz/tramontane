"""Writes a seated person for the game. usage: blender -b <who>-seated.blend --python out.py -- <who>
Out come <who>.npz (points in the car's axes as they sit, with the bones that move them) and <who>-c.png / <who>-n.png: one picture of colours with what is see-through, one of relief and shine."""
import bpy, sys, os, math, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
R = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, R); from zbin import load
who = sys.argv[sys.argv.index('--') + 1]; SIZE = 2048; rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); dg = bpy.context.evaluated_depsgraph_get()
BONES = [b.name for b in rig.data.bones]; at = {b: rig.matrix_world @ rig.pose.bones[b].head for b in BONES}; PARENT = [BONES.index(b.parent.name) if b.parent else -1 for b in rig.data.bones]; G = lambda v: (v.x, v.z, -v.y)
KIND = lambda n: 0 if n == who else 1 if any(k in n for k in ('sweater', 'lusekofta')) else 2 if any(k in n for k in ('trouser', 'jeans')) else 3 if 'sneaker' in n else 4 if any(k in n for k in ('short0', 'ponytail')) else 5 if 'high-poly' in n else 6 if 'eyebrow' in n else 7 if 'eyelash' in n else 8 if 'teeth' in n else 9
SCALE = {0: 1., 1: .62, 2: .34, 3: .40, 4: .85, 5: 1.6, 6: 1.5, 7: 1.5, 8: .8}  # how finely each is painted: faces first
def shows(co, w):
    """is this bit of skin to be seen? head, neck and hands; the rest is under the clothes"""
    b = max(w, key=w.get) if w else ''; 
    if any(k in b for k in ('head', 'neck', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')): return True
    if 'lowerarm' in b: return (co - at['hand_' + b[-1]]).length < .10
    return (co - at['neck_01']).length < .17 or ('foot' in b or 'calf' in b) and (co - at['foot_' + b[-1]]).length < .12
parts = []
for o in [o for o in bpy.data.objects if o.type == 'MESH' and KIND(o.name) < 9]:
    ev = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg); me.transform(o.matrix_world); names = [g.name for g in o.vertex_groups]; k = KIND(o.name)
    ws = [{names[g.group]: g.weight for g in v.groups if names[g.group] in BONES and g.weight > .001} for v in me.vertices]
    n = bpy.data.objects.new(o.name + '.out', me); bpy.context.collection.objects.link(n)
    J4 = np.zeros((len(ws), 4), 'f4'); W4 = np.zeros((len(ws), 4), 'f4')
    for i, w in enumerate(ws):
        g = sorted(w.items(), key=lambda t: -t[1])[:4] or [('head' if k >= 4 else 'pelvis', 1.)]; s = sum(q for _, q in g)
        for c, (b, q) in enumerate(g): J4[i, c] = BONES.index(b); W4[i, c] = q / s
    for name, a4 in (('J4', J4), ('W4', W4)): me.attributes.new(name, 'FLOAT_COLOR', 'POINT').data.foreach_set('color', a4.ravel())
    if k == 0:
        import bmesh; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); ok = [shows(v.co, ws[v.index]) for v in bm.verts]; bmesh.ops.delete(bm, geom=[f for f in bm.faces if not any(ok[v.index] for v in f.verts)], context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.to_mesh(me); bm.free()
    while len(me.uv_layers) > 1: me.uv_layers.remove(me.uv_layers[-1])
    me.uv_layers[0].name = 'own'; new = me.uv_layers.new(name='all'); a = me.attributes.new('kind', 'INT', 'POINT'); a.data.foreach_set('value', [k] * len(me.vertices)); print('PART', o.name, k, len(me.vertices), len(me.polygons), [m.name for m in me.materials]); parts.append((n, k))
# every material: find its pictures
def pictures(mat):
    c = nrm = None
    for q in mat.node_tree.nodes if mat and mat.use_nodes else []:
        if q.type == 'TEX_IMAGE' and q.image: f = os.path.basename(q.image.filepath).lower(); print('  PIC', mat.name, f, q.image.size[:]); nrm, c = (q.image, c) if any(k in f for k in ('nrm', 'norm')) else (nrm, c or q.image)
    return c, nrm
# lay the pieces out on one sheet, each at its own scale
bpy.ops.object.select_all(action='DESELECT')
for n, k in parts:
    n.select_set(True); bpy.context.view_layer.objects.active = n
    for l in n.data.uv_layers['own'].data: pass
    src = np.empty(len(n.data.loops) * 2, 'f4'); n.data.uv_layers['own'].data.foreach_get('uv', src); n.data.uv_layers['all'].data.foreach_set('uv', src); n.data.uv_layers.active = n.data.uv_layers['all']
bpy.context.scene.tool_settings.use_uv_select_sync = True; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.object.mode_set(mode='OBJECT')
for n, k in parts:
    me = n.data; u = np.empty(len(me.loops) * 2, 'f4'); me.uv_layers['all'].data.foreach_get('uv', u); s = np.full(len(me.loops), SCALE[k], 'f4')
    if k == 0:
        co = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); vi = np.empty(len(me.loops), 'i4'); me.loops.foreach_get('vertex_index', vi)
    me.uv_layers['all'].data.foreach_set('uv', (u.reshape(-1, 2) * s[:, None]).ravel())
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.pack_islands(rotate=False, scale=True, margin_method='FRACTION', margin=.004, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
# paint the sheets
S = bpy.context.scene; S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = 1; S.render.threads_mode = 'FIXED'; S.render.threads = 6; S.render.bake.margin = 6; S.render.bake.use_clear = False; S.view_settings.view_transform = 'Standard'
def sheet(tag, size, data): im = bpy.data.images.new(who + tag, size, size, alpha=False, float_buffer=False, is_data=data); im.generated_color = (.5, .5, 1, 1) if data else (0, 0, 0, 1); return im
sheets = {'c': sheet('c', SIZE, False), 'a': sheet('a', SIZE, True), 'n': sheet('n', SIZE // 2, True)}; sheets['a'].generated_color = (0, 0, 0, 1)
looks = {}
for n, k in parts:
    m0 = n.data.materials[0] if n.data.materials else None; c, nrm = pictures(m0); c = bpy.data.images.load(R + '/packs/makehuman_system_assets_cc0/eyes/materials/bluegreen_eye.png') if k == 5 else c; looks[k] = (c, nrm)
for tag, im in sheets.items():
    for n, k in parts:
        c, nrm = looks[k]; mat = bpy.data.materials.new(f'{tag}{k}'); mat.use_nodes = True; T = mat.node_tree; T.nodes.clear(); out = T.nodes.new('ShaderNodeOutputMaterial'); em = T.nodes.new('ShaderNodeEmission'); T.links.new(em.outputs[0], out.inputs[0]); uv = T.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'own'; to = T.nodes.new('ShaderNodeTexImage'); to.image = im
        pic = nrm if tag == 'n' else c
        if pic:
            t = T.nodes.new('ShaderNodeTexImage'); t.image = pic; pic.colorspace_settings.name = 'Non-Color' if tag == 'n' else 'sRGB'; pic.alpha_mode = 'CHANNEL_PACKED'; T.links.new(uv.outputs[0], t.inputs[0]); T.links.new(t.outputs[1 if tag == 'a' else 0], em.inputs[0])
        else: em.inputs[0].default_value = (.5, .5, 1, 1) if tag == 'n' else (1, 1, 1, 1)
        T.nodes.active = to; n.data.materials.clear(); n.data.materials.append(mat); n.data.uv_layers.active = n.data.uv_layers['all']; n.data.uv_layers['all'].active_render = True
    bpy.ops.object.select_all(action='DESELECT'); [n.select_set(True) for n, _ in parts]; bpy.context.view_layer.objects.active = parts[0][0]; bpy.ops.object.bake(type='EMIT', margin=6, use_clear=False)
    im.filepath_raw = f'{R}/{who}-{tag}.png'; im.file_format = 'PNG'; im.save(); print('SHEET', tag)
# how much of the outside each point sees from inside the car
h, P, N, T, bone, mat = load('/Volumes/External/code/tmp/new-claude/tramontane/public/assets/cars/z.bin'); keep = np.arange(len(T)) * 3 < h['solid']; c = P[T].mean(1); keep &= np.abs(c[:, 2] + .1) < 1.5; own = []; base = 0; vs = [(p[0], -p[2], p[1]) for p in P.tolist()]; fs = T[keep].tolist(); tree = BVHTree.FromPolygons(vs, fs)
mine = [BVHTree.FromPolygons([v.co[:] for v in n.data.vertices], [list(f.vertices) for f in n.data.polygons]) for n, k in parts if k in (0, 1, 2, 4)]
rng = np.random.default_rng(3); dirs = rng.normal(size=(40, 3)); dirs /= np.linalg.norm(dirs, axis=1, keepdims=True); dirs = [V(d) for d in dirs]
out = {k: [] for k in ('p', 'n', 'uv', 'j', 'w', 'k', 'ao')}; tris = []; base = 0
for n, k in parts:
    me = n.data; me.calc_loop_triangles(); seen = {}; J4 = me.attributes['J4'].data; W4 = me.attributes['W4'].data; uvl = me.uv_layers['all'].data; cn = me.corner_normals
    vis = {}
    def ao(i):
        if i in vis: return vis[i]
        v = me.vertices[i]; hit = tot = 0.
        for d in dirs:
            q = v.normal.dot(d)
            if q <= .05: continue
            tot += q; o = v.co + v.normal * .004 + d * .004
            if tree.ray_cast(o, d, 3.)[0] is None and all(t.ray_cast(o, d, .8)[0] is None for t in mine): hit += q
        vis[i] = hit / max(tot, 1e-6); return vis[i]
    for t in me.loop_triangles:
        f = []
        for l in t.loops:
            vi = me.loops[l].vertex_index; u = uvl[l].uv; nn = cn[l].vector; key = (vi, round(u.x, 5), round(u.y, 5), round(nn.x, 2), round(nn.y, 2), round(nn.z, 2))
            if key not in seen:
                seen[key] = base; base += 1; v = me.vertices[vi]
                out['p'].append(G(v.co)); out['n'].append(G(nn)); out['uv'].append((u.x, 1 - u.y)); out['j'].append(list(J4[vi].color)); out['w'].append(list(W4[vi].color)); out['k'].append(k); out['ao'].append(ao(vi))
            f.append(seen[key])
        tris.append(f)
np.savez(f'{R}/{who}.npz', tris=np.array(tris, 'u4'), bones=np.array(BONES), parent=np.array(PARENT), joint=np.array([G(at[b]) for b in BONES], 'f4'), **{k: np.array(v, 'f4') for k, v in out.items()}); print('DONE', who, base, len(tris))
