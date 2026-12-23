# First half of cutting a one-piece body into real panels: writes down which faces touch, how long each shared edge is and how sharply the surface folds there. cut.py does the cutting.
# usage: blender -b -P seams.py -- model.glb object out.npz
import bpy, bmesh, sys, math, numpy as np
f, name, out = sys.argv[-3:]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f)
o = bpy.data.objects[name]; bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bm.normal_update(); bm.faces.ensure_lookup_table()
E, L, A = [], [], []
for e in bm.edges:
    k = e.link_faces
    for i in range(len(k) - 1): E.append((k[i].index, k[i + 1].index)); L.append(e.calc_length()); A.append(math.degrees(e.calc_face_angle_signed(0)) if len(k) == 2 else 0)
np.savez(out, E=np.array(E), L=np.array(L), A=np.array(A), C=np.array([a.calc_center_median() for a in bm.faces]), N=np.array([a.normal for a in bm.faces]), S=np.array([a.calc_area() for a in bm.faces]), T=np.array([[v.co for v in a.verts] for a in bm.faces]))
