"""Sits a person down in the car and renders them there. usage: blender -b <who>.blend --python seat.py -- <who> <picture prefix>
The car's axes are x left, y up, z forwards; Blender's here are X = x, Y = -z, Z = y, so a person facing -Y looks out over the bonnet."""
import bpy, sys, os, math, numpy as np
from mathutils import Vector as V, Matrix as M, Quaternion as Q
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from zbin import load
who, pic = sys.argv[sys.argv.index('--') + 1:][:2]; G = lambda x, y, z: V((x, -z, y)); drives = who == 'older'; sx = -.419 if drives else .419
rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); body = bpy.data.objects[who]; pb = rig.pose.bones; up = bpy.context.view_layer.update
H = G(sx, .385 if drives else .37, -.395 if drives else -.41); rig.location = (0, 0, 0); up(); rig.location = H - rig.matrix_world @ pb['pelvis'].head; up()
at = lambda b: rig.matrix_world @ pb[b].head
def turn(b, q):
    """turns a bone about its own joint, by a rotation given in the world"""
    p = pb[b]; m = rig.matrix_world @ p.matrix; h = m.to_translation(); p.matrix = rig.matrix_world.inverted() @ (M.Translation(h) @ q.to_matrix().to_4x4() @ M.Translation(-h) @ m); up()
rx = lambda d: Q((1, 0, 0), math.radians(d)); ry = lambda d: Q((0, 1, 0), math.radians(d)); rz = lambda d: Q((0, 0, 1), math.radians(d))
def aim(b, tip, to):
    """points a bone at a spot: tip is the joint at its far end"""
    a = (at(tip) - at(b)).normalized(); c = (to - at(b)).normalized(); turn(b, a.rotation_difference(c))
def reach(a, b, c, to, pole):
    """two bones and a hinge between them, bent towards pole"""
    s = at(a); l1 = (at(b) - s).length; l2 = (at(c) - at(b)).length; d = to - s; L = min(d.length, (l1 + l2) * .995); n = d.normalized(); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = math.sqrt(max(l1 * l1 - x * x, 0)); w = (pole - s); w = (w - n * w.dot(n)).normalized(); k = s + n * x + w * h
    aim(a, b, k); aim(b, c, s + n * L)
# leaning back: the pelvis rolls under, the back follows the seat, and the neck brings the head upright again
lean = -17 if drives else -21
turn('pelvis', rx(lean - 6)); turn('spine_01', rx(3)); turn('spine_02', rx(2)); turn('spine_03', rx(4)); turn('neck_01', rx(9)); turn('head', rx(-lean - 13))
for s, k in (('l', 1), ('r', -1)):
    if drives: foot = G(sx + k * .125 + (.03 if k < 0 else .0), .275, .335 if k > 0 else .355); knee = G(sx + k * .30, 1.1, .0)
    else: foot = G(sx + k * .10, .265, .31 if k > 0 else .25); knee = G(sx + k * .22, 1.1, .0)
    reach('thigh_' + s, 'calf_' + s, 'foot_' + s, foot, knee); d = at('ball_' + s) - at('foot_' + s); aim('foot_' + s, 'ball_' + s, at('foot_' + s) + G(k * .025, -.062 if not drives else -.035, .12))
WC = G(-.4193, .7147, -.0079); WA = G(0, .4304, -.9026).normalized(); side = V((1, 0, 0)); high = side.cross(WA); high = high if high.z > 0 else -high; RIM = .176
CURL = {'index': (38, 48, 30), 'middle': (44, 50, 32), 'ring': (48, 52, 34), 'pinky': (50, 54, 34)}
def hand(s, k, grip, fingers, palm, curl, thumb):
    """puts a hand so that the middle of its palm is at grip, the fingers pointing along `fingers` and the palm facing `palm`; then closes it"""
    h = 'hand_' + s; f = (at('middle_01_' + s) - at(h)).normalized(); a = (at('index_01_' + s) - at('pinky_01_' + s)); n = f.cross(a).normalized() * k; F = fingers.normalized(); N = (palm - F * palm.dot(F)).normalized()
    A = M((f, n, f.cross(n))).transposed(); B = M((F, N, F.cross(N))).transposed(); turn(h, (B @ A.inverted()).to_quaternion())
    ax = F.cross(N).normalized()
    for name, c in CURL.items():
        for i, d in enumerate(c): turn(f'{name}_0{i + 1}_{s}', Q(ax, math.radians(d * curl)))
    for i, d in enumerate(thumb): turn(f'thumb_0{i + 1}_{s}', Q((F * .8 + N * .2).normalized(), math.radians(d * k)))
if drives:
    for s, k in (('l', 1), ('r', -1)):
        turn('clavicle_' + s, rz(-6 * k)); an = math.radians(8); rim = WC + side * k * RIM * math.cos(an) + high * RIM * math.sin(an); out = side * k; tang = high
        # the back of the hand faces outwards and a little to the driver, the fingers wrap over the far side of the rim
        wrist = rim + WA * .062 + out * .030 - tang * .028; reach('upperarm_' + s, 'lowerarm_' + s, 'hand_' + s, wrist, G(sx + k * .55, .30, -.35)); hand(s, k, rim, -WA * .85 + tang * .42 - out * .10, -out, 1.12, (-14, 10, 16))
else:
    for s, k in (('l', 1), ('r', -1)):
        turn('clavicle_' + s, rz(-3 * k)); lap = G(sx + k * .095, .560, -.115 if k > 0 else -.15); reach('upperarm_' + s, 'lowerarm_' + s, 'hand_' + s, lap, G(sx + k * .60, .25, -.55)); hand(s, k, lap, G(-k * .42, -.16, .8), G(0, -1, .1), .42, (0, 6, 8))
    turn('head', rz(9)); turn('head', rx(5))
print('JOINTS', {b: [round(v, 3) for v in (at(b).x, at(b).z, -at(b).y)] for b in ('pelvis', 'head', 'hand_l', 'hand_r', 'calf_l', 'foot_l', 'upperarm_l')})
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), who + '-seated.blend'))
if pic != '-':
    h, P, N, T, bone, mat = load('/Volumes/External/code/tmp/new-claude/tramontane/public/assets/cars/z.bin'); c = P[T].mean(1); keep = np.ones(len(T), bool); keep[h['solid'] // 3:] = False; m = mat[T[:, 0]]; keep &= (np.abs(c[:, 2] + .1) < 1.1) & (c[:, 0] > (-9 if drives else -.1)) & ~((bone[T[:, 0]] == (9 if drives else 2)) & (c[:, 1] > .25)) & (np.abs(c[:, 0]) < .74)
    if not drives: keep &= ~(bone[T[:, 0]] == 2)
    me = bpy.data.meshes.new('car'); T2 = T[keep]; used, inv = np.unique(T2, return_inverse=True); me.from_pydata([(p[0], -p[2], p[1]) for p in P[used].tolist()], [], inv.reshape(-1, 3).tolist()); ob = bpy.data.objects.new('car', me); bpy.context.collection.objects.link(ob); gm = bpy.data.materials.new('car'); gm.diffuse_color = (.25, .27, .3, 1); me.materials.append(gm)
    S = bpy.context.scene; S.render.engine = 'BLENDER_WORKBENCH'; S.display.shading.light = 'STUDIO'; S.display.shading.color_type = 'TEXTURE'; S.display.shading.show_cavity = True; S.display.shading.show_shadows = True; S.render.resolution_x, S.render.resolution_y = 1000, 760; S.render.image_settings.file_format = 'JPEG'
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); S.collection.objects.link(cam); S.camera = cam; cam.data.clip_start = .02; k = 1 if drives else -1
    for i, (e, a, f) in enumerate(((G(sx + k * -1.7, .95, .5), G(sx, .62, -.15), 34), (G(sx + .02, 1.03, -.36), G(sx, .72, .06), 20), (G(sx + k * .55, .95, .55), G(sx, .85, -.45), 40), (G(sx - .62, .90, .12) if drives else G(sx + .05, .95, -.30), G(sx - .16, .74, -.02) if drives else G(sx, .56, -.05), 45 if drives else 34), (G(sx - .30, .84, -.34), G(sx - .19, .74, -.03), 50))):
        cam.location = e; cam.rotation_euler = (a - e).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = f; S.render.filepath = f'{pic}{i}.jpg'; bpy.ops.render.render(write_still=True)
