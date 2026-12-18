import bpy, sys, glob, os
ROOT = sys.argv[sys.argv.index("--") + 1]
for d in ("island_tree_01", "tree_small_02", "jacaranda_tree", "shrub_01", "shrub_03", "shrub_04", "nettle_plant", "fern_02", "dandelion_01", "celandine_01", "periwinkle_plant", "shrub_sorrel_01", "weed_plant_02", "grass_medium_01", "grass_medium_02", "grass_bermuda_01", "namaqualand_boulder_02"):
    bpy.ops.wm.read_factory_settings(use_empty=True); f = glob.glob(f"{ROOT}/art/source/{d}/*.gltf")
    if not f: print("[plant] missing", d); continue
    bpy.ops.import_scene.gltf(filepath=f[0]); ms = [o for o in bpy.data.objects if o.type == "MESH"]; print(f"[plant] {d}: {len(ms)} meshes")
    for o in ms[:9]:
        info = []
        for m in o.data.materials:
            im = [n.image.name for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image] if m and m.node_tree else []; al = any(l.to_socket.name == "Alpha" for l in m.node_tree.links) if m and m.node_tree else False; info.append(f"{m.name}{'(alpha)' if al else ''}:{len(im)}")
        n = len(o.data.polygons); print(f"[plant]    {o.name} {n / 1e3:.1f}k tris, {o.dimensions.x:.2f}x{o.dimensions.y:.2f}x{o.dimensions.z:.2f} m at {tuple(round(c, 2) for c in o.location)} | {' '.join(info)}")
