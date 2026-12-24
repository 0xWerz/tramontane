"""Makes the two siblings, dressed and with bones, standing. usage: blender -b --python build.py -- <who>"""
import bpy, sys, os
from importlib import import_module
K = next(k for k in sys.modules if k.endswith('.mpfb')); sv = lambda m, n: getattr(import_module(K + '.services.' + m), n)
H, T = sv('humanservice', 'HumanService'), sv('targetservice', 'TargetService'); R = os.path.dirname(os.path.abspath(__file__)); PK = R + '/packs/'
WHO = {
    # the older one, who drives; and the younger one beside them
    'older': dict(macro=dict(gender=.86, age=.56, muscle=.56, weight=.46, proportions=.62, height=.56, cupsize=.5, firmness=.5, race=dict(asian=.0, caucasian=1., african=.0)),
        face={'head/head-oval': .3, 'nose/nose-scale-horiz-decr': .25, 'chin/chin-width-decr': .15}, skin='skins02_cc0/skins/toigo_light_skin_male_freckles', wear=['shirts02_ccby/clothes/mindfront_knitted_sweater_01', 'pants02_ccby/clothes/mindfront_male_trousers_2', 'shoes02_ccby/clothes/punkduck_comfortable_sneakers'], hair='makehuman_system_assets_cc0/hair/short04', brow='eyebrow001'),
    'younger': dict(macro=dict(gender=.10, age=.47, muscle=.45, weight=.44, proportions=.62, height=.46, cupsize=.42, firmness=.6, race=dict(asian=.0, caucasian=1., african=.0)),
        face={}, skin='skins01_cc0/skins/toigo_light_skin_female_freckles', wear=['shirts02_ccby/clothes/mindfront_lusekofta', 'pants02_ccby/clothes/elvs_jeans_straight_leg', 'shoes02_ccby/clothes/punkduck_comfortable_sneakers'], hair='makehuman_system_assets_cc0/hair/ponytail01', brow='eyebrow009'),
}
def one(d, ext): return next(os.path.join(d, f) for f in sorted(os.listdir(d)) if f.endswith(ext))
def make(who):
    w = WHO[who]; bpy.ops.wm.read_homefile(use_empty=True)
    body = H.create_human(macro_detail_dict=w['macro'], scale=.1); body.name = who
    for t, v in w['face'].items():
        try: T.load_target(body, T.target_full_path(t.split('/')[-1]), weight=v)
        except Exception as e: print('NO TARGET', t, e)
    rig = H.add_builtin_rig(body, 'game_engine'); out = {}
    for c in w['wear']: out[c] = H.add_mhclo_asset(one(PK + c, '.mhclo'), body, asset_type='Clothes', subdiv_levels=0)
    S = PK + 'makehuman_system_assets_cc0/'
    for kind, d in (('Hair', PK + w['hair']), ('Eyes', S + 'eyes/high-poly'), ('Eyebrows', S + 'eyebrows/' + w['brow']), ('Eyelashes', S + 'eyelashes/eyelashes02'), ('Teeth', S + 'teeth/teeth_base')): out[kind] = H.add_mhclo_asset(one(d, '.mhclo'), body, asset_type=kind, subdiv_levels=0)
    H.set_character_skin(one(PK + w['skin'], '.mhmat'), body, skin_type='GAMEENGINE')
    bpy.context.view_layer.update(); print('RIG', rig.name, [round(v, 3) for v in rig.dimensions])
    for o in bpy.data.objects: print('OBJ', o.name, o.type, len(o.data.vertices) if o.type == 'MESH' else '', [round(v, 3) for v in o.dimensions], [m.type + ':' + m.name for m in o.modifiers], [m.name for m in o.data.materials] if o.type == 'MESH' else '')
    print('BONES', [(b.name, [round(v, 3) for v in rig.matrix_world @ b.head_local]) for b in rig.data.bones])
    bpy.ops.wm.save_as_mainfile(filepath=f'{R}/{who}.blend')
for a in sys.argv[sys.argv.index('--') + 1:]: make(a)
