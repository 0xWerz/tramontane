"""Grows the conifers of the wind coast. First it lays hundreds of scanned twigs (Poly Haven, CC0) into whole branches and photographs them from above: colour, shape and surface. Then it hangs those branches on trunks it grows itself.
Writes art/source/pines/textures/*.png and art/pines.npz; tools/add-pines.mjs puts them into the game. usage: blender -b -P tools/blender/pines.py -- <root> [branches|trees]"""
import bpy, sys, math, json
import numpy as np
from mathutils import Matrix, Vector, Euler
ROOT, *REST = sys.argv[sys.argv.index("--") + 1:]; DO = REST[0] if REST else "both"; rng = np.random.default_rng(11); T = f"{ROOT}/art/source/pines/textures"; PX = 2048
# each twig on the scan: left, top, right, bottom, and the point it grows from (0..1, from the top left), and its real length in metres
FIR = [(.309, .400, .645, .778, .483, .774, .30), (.655, .040, .942, .370, .809, .368, .27), (.186, .044, .430, .312, .306, .310, .22), (.633, .450, .935, .772, .790, .772, .27), (.538, .096, .590, .228, .559, .226, .11)]
PINE = [(.036, .040, .218, .335, .138, .335, .17), (.036, .040, .218, .335, .138, .335, .15)]
def stage():
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = 20; S.cycles.use_denoising = False; S.cycles.transparent_max_bounces = 40; S.render.film_transparent = True; S.render.resolution_x = S.render.resolution_y = PX; S.view_settings.view_transform = "Standard"; S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGBA"; S.render.image_settings.color_depth = "8"
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); cam.data.type = "ORTHO"; cam.data.ortho_scale = 2; cam.location = (0, 0, 3); S.collection.objects.link(cam); S.camera = cam; return S
def mat(d, kind, wood=False):
    m = bpy.data.materials.new(f"{d}{kind}{wood}"); m.use_nodes = True; N = m.node_tree; N.nodes.clear(); out = N.nodes.new("ShaderNodeOutputMaterial"); em = N.nodes.new("ShaderNodeEmission"); L = N.links.new; img = lambda f, raw: (lambda t: (setattr(t, "image", bpy.data.images.load(f"{ROOT}/art/source/{d}/{f}", check_existing=True)), setattr(t.image.colorspace_settings, "name", "Non-Color" if raw else "sRGB"), t)[-1])(N.nodes.new("ShaderNodeTexImage"))
    if kind == "c":
        col = img("bark_diff.jpg" if wood else "twig_diff.jpg", False); ao = N.nodes.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = .10; ao.samples = 6; mul = N.nodes.new("ShaderNodeMixRGB"); mul.blend_type = "MULTIPLY"; mul.inputs[0].default_value = .62; L(col.outputs[0], mul.inputs[1]); L(ao.outputs["AO"], mul.inputs[2]); tint = N.nodes.new("ShaderNodeMixRGB"); tint.blend_type = "MULTIPLY"; tint.inputs[0].default_value = 1; tint.inputs[2].default_value = (.92, 1.38, 1.30, 1) if d.startswith("pine") and not wood else (1, 1, 1, 1); L(mul.outputs[0], tint.inputs[1]); L(tint.outputs[0], em.inputs[0])
    else:
        if wood: g = N.nodes.new("ShaderNodeNewGeometry").outputs["Normal"]
        else: nt = img("twig_nor_gl.jpg", True); nm = N.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 1.; L(nt.outputs[0], nm.inputs["Color"]); g = nm.outputs[0]
        a = N.nodes.new("ShaderNodeVectorMath"); a.operation = "MULTIPLY_ADD"; L(g, a.inputs[0]); a.inputs[1].default_value = (.5, .5, .5); a.inputs[2].default_value = (.5, .5, .5); L(a.outputs[0], em.inputs[0])
    if wood: L(em.outputs[0], out.inputs[0])
    else: al = img("twig_alpha.png", True); mx = N.nodes.new("ShaderNodeMixShader"); tp = N.nodes.new("ShaderNodeBsdfTransparent"); L(al.outputs[0], mx.inputs[0]); L(tp.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs[0])
    return m
class Lay:
    """Twigs and stems as one mesh."""
    def __init__(s): s.P, s.F, s.U, s.M = [], [], [], []
    def twig(s, q, at, turn, size=1., tilt=(0, 0), flip=False):
        l, t, r, b, gx, gy, real = q; k = real / (gy - t) * size; R = Euler((tilt[0], tilt[1], turn), "XYZ").to_matrix(); n = len(s.P); c = [(l, b), (r, b), (r, t), (l, t)]
        for u, v in c: s.P.append(tuple(Vector(at) + R @ Vector(((u - gx) * k * (-1 if flip else 1), (gy - v) * k, 0))))
        s.F.append((n, n + 1, n + 2, n + 3)); s.U += [(u, 1 - v) for u, v in c]; s.M.append(0)
    def stem(s, pts, r0, r1, sides=6):
        n0 = len(s.P); N = len(pts); d = 0.
        for i, p in enumerate(pts):
            f = Vector(pts[min(N - 1, i + 1)]) - Vector(pts[max(0, i - 1)]); f.normalize(); a = f.cross(Vector((0, 0, 1))); a = a.normalized() if a.length > 1e-4 else Vector((1, 0, 0)); b = f.cross(a); r = r0 + (r1 - r0) * i / (N - 1); d += 0 if not i else (Vector(p) - Vector(pts[i - 1])).length
            for k in range(sides): w = k / sides * math.tau; s.P.append(tuple(Vector(p) + (a * math.cos(w) + b * math.sin(w)) * r)); 
        for i in range(N - 1):
            for k in range(sides): a, b = n0 + i * sides + k, n0 + i * sides + (k + 1) % sides; s.F.append((a, b, b + sides, a + sides)); s.U += [(k / sides * .1, i * .03), ((k + 1) / sides * .1, i * .03), ((k + 1) / sides * .1, i * .03 + .03), (k / sides * .1, i * .03 + .03)]; s.M.append(1)
    def make(s, S): me = bpy.data.meshes.new("l"); me.from_pydata(s.P, [], s.F); u = me.uv_layers.new(name="uv"); u.data.foreach_set("uv", np.array(s.U, np.float32).ravel()); me.materials.append(None); me.materials.append(None); me.polygons.foreach_set("material_index", np.array(s.M, np.int32)); o = bpy.data.objects.new("l", me); S.collection.objects.link(o); return o
def spruce_branch(Y, x0, y0, L, W, bare):
    """A flat branch lying in the plane: a stem, shoots left and right, each shoot thick with twigs."""
    bend = rng.uniform(-.10, .10); mid = lambda t: (x0 + bend * math.sin(t * 2.6) * .5 * L * .3, y0 + L * t, -.05 * t * t); Y.stem([mid(t) for t in np.linspace(0, .97, 14)], .013, .003); n = int(L / .062)
    for i in range(n):
        t = .05 + .93 * (i + rng.uniform(-.3, .3)) / n; sg = 1 if i % 2 else -1; x, y, z = mid(t); far = max(.07, W * (1 - t) ** .72 * min(1, .35 + t * 3.4) * rng.uniform(.78, 1.12)); a = math.radians(rng.uniform(42, 58) * (1 - .35 * t)); dx, dy = sg * math.sin(a), math.cos(a); z += rng.uniform(-.03, .03); Y.stem([(x, y, z), (x + dx * far * .5, y + dy * far * .5, z - .008), (x + dx * far * .92, y + dy * far * .92, z - .03)], .0045, .0018, 4); m = max(1, int(far / .085))
        for j in range(m):
            s = (j + .35) / m if t < .85 or j else .3
            if rng.random() < bare * (1 - s): continue
            for g in (1, -1): q = FIR[int(rng.choice([0, 1, 2, 3], p=[.36, .22, .24, .18]))]; Y.twig(q, (x + dx * far * s, y + dy * far * s, z - .03 * s + rng.uniform(-.008, .022)), -sg * a + g * rng.uniform(.30, .75), rng.uniform(.62, .95) * (1. - .25 * s), (rng.uniform(-.35, .2), rng.uniform(-.3, .3)), rng.random() < .5)
        Y.twig(FIR[int(rng.integers(0, 4))], (x + dx * far * .80, y + dy * far * .80, z - .02), -sg * a + rng.uniform(-.15, .15), rng.uniform(.7, .95), (rng.uniform(-.2, .1), 0))
    x, y, z = mid(.93); [Y.twig(FIR[k], (x, y - .10 * k, z + .01), rng.uniform(-.2, .2), .9) for k in (0, 1)]
def pine_pad(Y, x0, y0, R, side):
    """The end of a pine branch: a few forks, each ending in upright brushes of long needles."""
    tips = []; Y.stem([(x0, y0, 0), (x0 + rng.uniform(-.03, .03), y0 + R * .55, .01), (x0 + rng.uniform(-.05, .05), y0 + R * 1.15, 0)], .013, .006); n = 13
    for i in range(n):
        t = .22 + .78 * i / n; sg = 1 if i % 2 else -1; a = math.radians(rng.uniform(28, 62)) * sg; l = R * rng.uniform(.50, .82) * (1.12 - .45 * abs(t - .45)); x, y = x0, y0 + R * 1.1 * t; e = (x + math.sin(a) * l, y + math.cos(a) * l * (.55 if side else .8), rng.uniform(-.05, .06)); Y.stem([(x, y, 0), ((x + e[0]) / 2, (y + e[1]) / 2, .01), e], .006, .003, 5)
        for s in np.linspace(.35, 1, 5): tips.append((x + (e[0] - x) * s, y + (e[1] - y) * s, e[2] * s, a))
    tips += [(x0, y0 + R * u, .02, 0) for u in (.7, .9, 1.05, 1.18)]
    for x, y, z, a in tips:
        for k in range(4): q = PINE[int(rng.integers(0, 2))]; Y.twig(q, (x, y, z + rng.uniform(-.02, .04)), -a * (.25 if side else .8) + rng.normal(0, .62 if side else .8), rng.uniform(.72, 1.05), (rng.uniform(-.5, .3), rng.uniform(-.5, .5)), rng.random() < .5)
def shoot(name, d, fill):
    S = stage(); Y = Lay(); fill(Y); o = Y.make(S)
    for kind in "cn": o.data.materials[0] = mat(d, kind); o.data.materials[1] = mat(d, kind, True); S.view_settings.view_transform = "Standard" if kind == "c" else "Raw"; S.render.filepath = f"{T}/{name}_{'diff' if kind == 'c' else 'nor'}.png"; bpy.ops.render.render(write_still=True)
    print(f"[pines] {name}: {len(Y.F)} pieces laid")
if DO != "trees":
    shoot("spruce", "fir_tree_01", lambda Y: (spruce_branch(Y, -.5, -.985, 1.83, .56, .10), spruce_branch(Y, .5, -.985, 1.83, .52, .30)))
    shoot("pine", "pine_tree_01", lambda Y: [pine_pad(Y, x, y, .56, k % 2) for k, (x, y) in enumerate([(-.5, -.93), (.5, -.93), (-.5, .07), (.5, .07)])])

# ---- trees
class Tree:
    def __init__(s): s.parts = []
    def add(s, co, tri, uv, nr, lay, leaf, sway, ao): s.parts.append((np.asarray(co, np.float32), np.asarray(tri, np.int32), np.asarray(uv, np.float32), np.asarray(nr, np.float32), lay, leaf, np.asarray(sway, np.float32), np.asarray(ao, np.float32)))
def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def tube(tr, pts, rad, sides, lay, sway, ao, wrap=2., flare=0.):
    """A round trunk or branch along pts. Bark runs up it, `wrap` metres of bark to one repeat."""
    pts = np.asarray(pts, float); rad = np.asarray(rad, float); n = len(pts); f = unit(np.gradient(pts, axis=0)); a = unit(np.cross(f, [0.13, 1, 0.07])); b = np.cross(f, a); w = np.linspace(0, math.tau, sides + 1); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]); reps = max(1, round(rad[0] * math.tau / wrap * 1.0)); ring = a[:, None] * np.cos(w)[None, :, None] + b[:, None] * np.sin(w)[None, :, None]; lump = 1 + .05 * np.sin(w * 3 + 1.3)[None, :] + flare * np.exp(-d / .45)[:, None] * (.55 + .45 * np.cos(w * 5 + .6)[None, :]); P = pts[:, None] + ring * (rad[:, None] * lump)[..., None]; U = np.stack([np.broadcast_to(w / math.tau * reps, (n, sides + 1)), np.broadcast_to(d[:, None] / wrap, (n, sides + 1))], -1); i, k = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing="ij"); v = (i * (sides + 1) + k).ravel(); T1 = np.concatenate([np.stack([v, v + 1, v + sides + 2], 1), np.stack([v, v + sides + 2, v + sides + 1], 1)]); m = n * (sides + 1); tr.add(P.reshape(-1, 3), T1, U.reshape(-1, 2), ring.reshape(-1, 3), lay, False, np.repeat(np.broadcast_to(sway, n), sides + 1), np.repeat(np.broadcast_to(ao, n), sides + 1)); assert len(P.reshape(-1, 3)) == m
def frond(tr, base, yaw, pitch, L, W, droop, cell, segs, lay, crown, roll=0., lift=0., two=True, sway=1.):
    """One photographed branch as a bent leaf: it arches along its length and its sides hang."""
    u0, u1, v0, v1 = cell; t = np.linspace(0, 1, segs + 1); ang = pitch - droop * t + lift * t ** 3; dx = np.concatenate([[0], np.cumsum(np.cos((ang[1:] + ang[:-1]) / 2))]) * L / segs; dz = np.concatenate([[0], np.cumsum(np.sin((ang[1:] + ang[:-1]) / 2))]) * L / segs; f = np.array([math.cos(yaw), math.sin(yaw), 0]); s_ = np.array([-math.sin(yaw), math.cos(yaw), 0]); mid = np.asarray(base)[None] + f[None] * dx[:, None] + np.array([0, 0, 1])[None] * dz[:, None]; up = np.stack([-np.sin(ang), np.cos(ang)], 1); N = f[None] * up[:, :1] + np.array([0, 0, 1])[None] * up[:, 1:]; across = np.array([-1, 0, 1] if two else [-1, 1]); hang = .30 * W; c, sn = math.cos(roll), math.sin(roll); P, U, Q = [], [], []
    for a in across: side = s_[None] * c + N * sn; P.append(mid + side * a * W / 2 - N * abs(a) * hang * .5); U.append(np.stack([np.full(segs + 1, u0 + (u1 - u0) * (a + 1) / 2), v0 + (v1 - v0) * t], 1)); Q.append(unit(N + side * a * .45))
    P, U, Q = np.stack(P, 1), np.stack(U, 1), np.stack(Q, 1); k = len(across); i, j = np.meshgrid(np.arange(segs), np.arange(k - 1), indexing="ij"); v = (i * k + j).ravel(); T1 = np.concatenate([np.stack([v, v + 1, v + k + 1], 1), np.stack([v, v + k + 1, v + k], 1)]); P = P.reshape(-1, 3); H, R0 = crown; rel = np.hypot(P[:, 0], P[:, 1]) / np.maximum(R0(P[:, 2]), .25); ao = np.clip(.20 + .72 * rel ** 1.15 + .12 * (P[:, 2] / H), .12, 1); out = unit(np.stack([P[:, 0], P[:, 1], np.full(len(P), .75)], 1)); tr.add(P, T1, U.reshape(-1, 2), unit(Q.reshape(-1, 3) * .55 + out * .65), lay, True, np.clip(.25 * (P[:, 2] / H) ** 1.5 + .55 * np.repeat(t, k) * sway, 0, 1), ao)
SPRUCE = [(0.0, .5, .0, .94), (.5, 1., .0, .94)]; PADS = [(0, .5, .02, .5), (.5, 1, .02, .5), (0, .5, .52, 1.), (.5, 1, .52, 1.)]
def spruce(seed, H, clear, R, lod):
    """clear: how high the first living branch stands. In a forest the lower ones died in the shade; their dry stubs are still there."""
    g = np.random.default_rng(seed); tr = Tree(); lean = g.normal(0, .012, 2) * H; tw = g.uniform(0, 6); axis = lambda z: np.array([lean[0] * (z / H) ** 2 + .05 * math.sin(z * .5 + tw), lean[1] * (z / H) ** 2 + .05 * math.cos(z * .43 + tw), z]); r0 = .0105 * H + .02; rad = lambda z: r0 * max(0, 1 - z / H) ** .82 + .012; zs = np.concatenate([[-.6, 0, .12, .3, .6, 1.1], np.linspace(1.8, H, 16)]) if lod == 0 else np.linspace(-.6, H, 8 if lod == 1 else 4); tube(tr, [axis(max(z, 0)) + np.array([0, 0, min(z, 0)]) for z in zs], [rad(max(z, 0)) for z in zs], 14 if lod == 0 else 7 if lod == 1 else 4, 2, [.15 * (max(z, 0) / H) ** 2 for z in zs], [.95 if z < clear else .55 for z in zs], 1.6, .55 if lod == 0 else .3)
    env = lambda z: R * np.maximum(0, (1 - (np.asarray(z) - clear * .4) / (H - clear * .4))) ** .80 * np.clip((np.asarray(z) - clear * .55) / (clear * .7 + .8), .25, 1); z = clear; k = 0; every = (1, 1.6, 2.6)[lod]
    while z < H - .35:
        hr = (z - clear) / (H - clear); n = int(g.integers(5, 7)); a0 = g.uniform(0, math.tau)
        for q in range(n):
            a = a0 + q / n * math.tau + g.normal(0, .16); y = z + g.uniform(-.16, .16) * every; L = float(env(y)) * g.uniform(.78, 1.16) + .22; base = axis(y); pitch = math.radians(-12 + 52 * hr ** 1.4 + g.normal(0, 5)); droop = math.radians((36 - 30 * hr) * g.uniform(.7, 1.2)); lift = math.radians(30 * (1 - hr) * g.uniform(.5, 1.2)); c = SPRUCE[int(g.random() < .30)]; at = base + np.array([math.cos(a), math.sin(a), 0]) * rad(y) * .5
            if lod == 0:
                if L > 1.7: tube(tr, [at + np.array([math.cos(a), math.sin(a), 0]) * L * u * .8 + np.array([0, 0, math.sin(pitch - droop * u * .5) * L * u * .8]) for u in (0, .35, .7)], [.012 + L * .008, .008 + L * .004, .006], 4, 2, [.1, .2, .35], [.4, .5, .6], 1.6)
                M = min(L, 2.5); back = L - M; d0 = np.array([math.cos(a), math.sin(a), 0]) * math.cos(pitch) + np.array([0, 0, math.sin(pitch)]); frond(tr, at + d0 * back * .92, a, pitch - droop * back / L, M * 1.05, M * .60, droop * M / L, c, 4, 0, (H, env), g.normal(0, .18), lift)
                for sg in (-1, 1):
                    for u in np.arange(.22 if L > 1.6 else .5, .80, max(.17, .42 / L)):
                        l2 = L * (.50 - .30 * u) * g.uniform(.8, 1.25); frond(tr, at + d0 * L * u, a + sg * math.radians(g.uniform(34, 62)), pitch - droop * u - g.uniform(.05, .35), max(.45, l2), max(.45, l2) * .62, droop * .8 + .2, SPRUCE[int(g.random() < .4)], 2, 0, (H, env), g.normal(0, .3) - sg * (.15 if g.random() < .5 else 1.05), lift * .5)
            elif lod == 1:
                frond(tr, at, a, pitch, L * 1.08, L * .78, droop, c, 3, 0, (H, env), g.normal(0, .2), lift)
                if L > 1.1: [frond(tr, at + np.array([math.cos(a), math.sin(a), 0]) * L * .28, a + sg * .72, pitch - .3, L * .66, L * .50, droop + .1, c, 1, 0, (H, env), -sg * .85, lift * .5) for sg in (-1, 1)]
            else: frond(tr, at, a, pitch, L * 1.12, L * 1.25, droop, c, 1, 0, (H, env), .55 if q % 2 else -.55, 0, False)
        z += (.30 + .28 * (1 - hr)) * g.uniform(.8, 1.2) * every; k += 1
    top = axis(H - .75); [frond(tr, top, g.uniform(0, 6) + i * 2.1, 1.35, 1.0, .42, .05, SPRUCE[0], 2 if lod < 2 else 1, 0, (H, env), 0, 0, lod < 2) for i in range(3 if lod < 2 else 2)]
    if lod < 2:
        for y in np.arange(1.7, clear * 1.12, .19 if lod == 0 else .6):
            a = g.uniform(0, math.tau); l = g.uniform(.35, 1.5) * (.6 + .4 * y / clear); b = axis(y); d = np.array([math.cos(a), math.sin(a), 0]); p = [b + d * rad(y) * .7, b + d * l * .5 + np.array([0, 0, -.05 * l]), b + d * l + np.array([0, 0, -.22 * l * g.uniform(.2, 1.4)])]; tube(tr, p, [.016 + .006 * l, .010, .004], 4 if lod == 0 else 3, 2, [.05, .1, .2], [.8, .85, .9], 1.6)
            if lod == 0 and l > .7 and g.random() < .8: e = p[1] + (p[2] - p[1]) * .2; a2 = a + g.choice([-1, 1]) * g.uniform(.5, .9); d2 = np.array([math.cos(a2), math.sin(a2), -.25]); tube(tr, [e, e + d2 * l * .22, e + d2 * l * .42], [.008, .005, .003], 3, 2, [.1, .15, .2], [.85, .9, .9], 1.6)
    return tr
def pine(seed, H, lod):
    """A pine of the cliffs: bare red trunk, few heavy limbs all pushed one way by the wind, needles in flat clouds at their ends."""
    g = np.random.default_rng(seed); tr = Tree(); wind = g.uniform(1.4, 2.4); axis = lambda z: np.array([wind * (max(z, 0) / H) ** 1.7 + .16 * math.sin(z * .62 + 1), .22 * math.sin(z * .47), z]); r0 = .021 * H + .03; rad = lambda z: r0 * max(0, 1 - z / H * .86) ** 1.05 + .01; zs = np.concatenate([[-.6, 0, .15, .4, .8], np.linspace(1.4, H * .94, 14)]) if lod == 0 else np.linspace(-.6, H * .94, 8 if lod == 1 else 4); tube(tr, [axis(z) for z in zs], [rad(max(z, 0)) for z in zs], 14 if lod == 0 else 8 if lod == 1 else 4, 3, [.12 * (max(z, 0) / H) ** 2 for z in zs], [.95 if z < H * .5 else .7 for z in zs], 1.8, .5 if lod == 0 else .3)
    env = lambda z: np.full(np.shape(z), H * .30); n = 17
    for i in range(n):
        u = i / (n - 1); y = H * (.40 + .52 * u) + g.uniform(-.2, .2); a = i * 2.4 + g.normal(0, .35); a = math.atan2(math.sin(a), math.cos(a) + .55); L = H * (.36 - .22 * u) * g.uniform(.7, 1.2); d = np.array([math.cos(a), math.sin(a), 0]); b = axis(y); rise = g.uniform(.05, .42); P = [b + d * L * t + np.array([0, 0, L * (rise * t + .16 * math.sin(t * 5 + i) * t)]) + np.array([-d[1], d[0], 0]) * .10 * L * math.sin(t * 4 + i * 2) for t in np.linspace(0, 1, 6 if lod == 0 else 3)]; tube(tr, P, np.linspace(.03 + L * .018, .014, len(P)), 7 if lod == 0 else 4 if lod == 1 else 3, 3, np.linspace(.08, .4, len(P)), np.linspace(.6, .75, len(P)), 1.8); m = (30, 13, 6)[lod]
        for j in range(m):
            t = .42 + .62 * (j + g.random()) / m; f = t * (len(P) - 1); q = min(len(P) - 2, int(f)); c0 = P[q] + (P[q + 1] - P[q]) * min(f - q, 1.25); ang = a + g.normal(0, 1.1); sz = g.uniform(.9, 1.45) * (1, 1.45, 2.1)[lod] * (.65 + .035 * H); c = PADS[int(g.integers(0, 4))]; s0 = c0 - np.array([math.cos(ang), math.sin(ang), 0]) * sz * .35 + np.array([0, 0, g.uniform(-.10, .22)]); frond(tr, s0, ang, g.uniform(.1, .75), sz, sz * 1.02, g.uniform(.1, .5), c, (2, 1, 1)[lod], 1, (H, env), g.normal(0, .35), 0, lod == 0, .8)
    return tr
def pack(name, lod, tr):
    V, TT, o = [], [], 0
    for co, tri, uv, nr, lay, leaf, sway, ao in tr.parts:
        v = np.zeros(len(co), np.dtype([("p", "<f4", 3), ("n", "i1", 4), ("uv", "<f2", 2), ("i", "u1", 4)])); v["p"] = np.stack([co[:, 0], co[:, 2], -co[:, 1]], 1); v["n"][:, :3] = np.round(np.stack([nr[:, 0], nr[:, 2], -nr[:, 1]], 1) * 127); v["uv"] = np.stack([uv[:, 0], 1 - uv[:, 1]], 1); v["i"] = np.stack([np.full(len(co), lay), np.round(sway * 255), np.round(ao * 255), np.full(len(co), 1 if leaf else 0)], 1); V.append(v); TT.append(tri + o); o += len(co)
    V, TT = np.concatenate(V), np.concatenate(TT); P = V["p"]; print(f"[pines] {name} lod{lod}: {len(TT) / 1e3:.1f}k triangles, {P[:, 1].max():.1f} m tall, {V.nbytes / 1e6 + TT.nbytes / 1e6:.2f} MB"); return dict(name=name, kind="tree", lod=lod, height=float(P[:, 1].max()), radius=float(np.linalg.norm(np.ptp(P[:, [0, 2]], axis=0)) / 2)), V, TT
if DO != "branches":
    kinds = [("spruce_0", lambda l: spruce(3, 24., 2.6, 4.7, l)), ("spruce_1", lambda l: spruce(8, 27., 9., 3.9, l)), ("pine_0", lambda l: pine(5, 11., l))]; OUT = [pack(n, l, f(l)) for n, f in kinds for l in range(3)]; hd, blobs, off = [], [], 0
    for m, v, t in OUT: b1, b2 = v.tobytes(), t.astype("<u4").tobytes(); hd.append(m | dict(v=off, vc=len(v), i=off + len(b1), ic=int(t.size))); blobs += [b1, b2]; off += len(b1) + len(b2)
    open(f"{ROOT}/art/pines.bin", "wb").write(b"".join(blobs)); json.dump({"meshes": hd, "layers": [["pines/textures/spruce_diff.png", "pines/textures/spruce_nor.png", None, True, "pines/textures/spruce_diff.png"], ["pines/textures/pine_diff.png", "pines/textures/pine_nor.png", None, True, "pines/textures/pine_diff.png"], ["fir_tree_01/bark_diff.jpg", "fir_tree_01/bark_nor_gl.jpg", None, False, None], ["pine_tree_01/bark_diff.jpg", "pine_tree_01/bark_nor_gl.jpg", None, False, None]]}, open(f"{ROOT}/art/pines.json", "w"), indent=1)
    # ---- look check
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; mats = []
    for f, al in ((f"{T}/spruce_diff.png", 1), (f"{T}/pine_diff.png", 1), (f"{ROOT}/art/source/fir_tree_01/bark_diff.jpg", 0), (f"{ROOT}/art/source/pine_tree_01/bark_diff.jpg", 0)):
        mt = bpy.data.materials.new("m"); mt.use_nodes = True; N = mt.node_tree; p = N.nodes["Principled BSDF"]; tx = N.nodes.new("ShaderNodeTexImage"); tx.image = bpy.data.images.load(f); N.links.new(tx.outputs[0], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = .7
        if al: N.links.new(tx.outputs[1], p.inputs["Alpha"])
        mats.append(mt)
    x = 0
    for m, v, t in OUT:
        me = bpy.data.meshes.new(m["name"]); me.from_pydata(np.stack([v["p"][:, 0], -v["p"][:, 2], v["p"][:, 1]], 1).tolist(), [], t.tolist()); u = me.uv_layers.new(name="uv"); li = np.array([l.vertex_index for l in me.loops]); u.data.foreach_set("uv", np.stack([v["uv"][li, 0], 1 - v["uv"][li, 1]], 1).astype(np.float32).ravel()); [me.materials.append(k) for k in mats]; me.polygons.foreach_set("material_index", v["i"][t[:, 0], 0].astype(np.int32)); me.update(); o = bpy.data.objects.new(m["name"], me); S.collection.objects.link(o); x += 5.2; o.location = (x, 0, 0); x += 4.2
    bpy.ops.mesh.primitive_plane_add(size=900); gm = bpy.data.materials.new("g"); gm.use_nodes = True; gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.08, .09, .04, 1); bpy.context.object.data.materials.append(gm); sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); sun.data.energy = 4; sun.data.angle = .02; sun.rotation_euler = (.9, .2, .7); S.collection.objects.link(sun); W = bpy.data.worlds.new("w"); S.world = W; W.use_nodes = True; W.node_tree.nodes["Background"].inputs[0].default_value = (.55, .68, .85, 1); W.node_tree.nodes["Background"].inputs[1].default_value = .8; S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = 16; S.cycles.use_denoising = True; S.cycles.transparent_max_bounces = 48; S.view_settings.view_transform = "AgX"; S.render.resolution_x, S.render.resolution_y = 1900, 760; cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera = cam; cam.data.lens = 50; cam.location = (x / 2 + 2, -x * 1.42, 3); cam.rotation_euler = (Vector((x / 2 + 2, 0, 12)) - cam.location).to_track_quat("-Z", "Y").to_euler(); S.render.filepath = f"{ROOT}/art/shots/pines.png"; bpy.ops.render.render(write_still=True)
