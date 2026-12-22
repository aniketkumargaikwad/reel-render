"""Build every set for 'Why plane bathrooms need ashtrays' and save sets.blend.
    blender -b --factory-startup -P build_sets.py
Sets sit far apart in one scene: LAV at the origin, CABIN at x=60, MEETING at x=120, SKY at x=1000."""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import (HERE, M, R, area_light, box, camera, coll, cyl, emit_mat, hexc, image_mat, plane,  # noqa: E402
                 point_light, room, sphere, text, volume_mat)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
PI = math.pi

# ---------------------------------------------------------------- render settings
r = scene.render
r.engine = 'BLENDER_EEVEE'
r.resolution_x, r.resolution_y, r.resolution_percentage = 1080, 1920, 100
r.fps = 30
r.use_motion_blur = True
r.motion_blur_shutter = 0.45
e = scene.eevee
e.taa_render_samples = 48
e.use_raytracing = True
e.ray_tracing_method = 'SCREEN'
e.use_shadows = True
e.shadow_ray_count = 2
e.shadow_step_count = 8
e.shadow_pool_size = '1024'
e.use_fast_gi = True
e.volumetric_tile_size = '4'
e.volumetric_samples = 64
e.volumetric_end = 700
e.use_volumetric_shadows = True
try:
    e.ray_tracing_options.resolution_scale = '2'
except Exception:
    pass
vs = scene.view_settings
vs.view_transform = 'AgX'
vs.exposure = 0.25
for look in ('AgX - Punchy', 'Punchy', 'AgX - Medium High Contrast', 'Medium High Contrast'):
    try:
        vs.look = look
        break
    except Exception:
        pass

# ---------------------------------------------------------------- world: physical sky
w = bpy.data.worlds.new('World')
scene.world = w
w.use_nodes = True
WN = w.node_tree.nodes
sky = WN.new('ShaderNodeTexSky')
sky.sky_type = 'MULTIPLE_SCATTERING'
sky.sun_elevation = math.radians(22)
sky.sun_rotation = math.radians(140)
try:
    sky.altitude = 9000
except Exception:
    pass
bg = WN['Background']
bg.inputs['Strength'].default_value = 1.0
w.node_tree.links.new(sky.outputs['Color'], bg.inputs['Color'])
lp = WN.new('ShaderNodeLightPath')
bg_dim = WN.new('ShaderNodeBackground'); bg_dim.inputs['Strength'].default_value = 0.06
w.node_tree.links.new(sky.outputs['Color'], bg_dim.inputs['Color'])
mixs = WN.new('ShaderNodeMixShader')
w.node_tree.links.new(lp.outputs['Is Camera Ray'], mixs.inputs['Fac'])
w.node_tree.links.new(bg_dim.outputs[0], mixs.inputs[1]); w.node_tree.links.new(bg.outputs[0], mixs.inputs[2])
w.node_tree.links.new(mixs.outputs[0], WN['World Output'].inputs['Surface'])
sunl = bpy.data.lights.new('Sun', 'SUN'); sunl.energy = 3.2; sunl.angle = math.radians(1.2); sunl.color = hexc('#fff3e2')[:3]
sun = bpy.data.objects.new('Sun', sunl); sun.rotation_euler = (math.radians(68), 0, math.radians(140)); scene.collection.objects.link(sun)

# ---------------------------------------------------------------- shared materials
steel = M('steel', '#c9ccd0', rough=0.22, metal=1.0, bump=0.04, bscale=400)
steel_dark = M('steel_dark', '#7d8187', rough=0.3, metal=1.0)
mirror = M('mirror', '#dfe3e6', rough=0.11, metal=1.0)
plastic_w = M('plastic_white', '#e9e1d4', rough=0.4, var=0.05, panels=(0.6, 0.52, '#857e72'), cull=True)
plastic_w2 = M('plastic_white2', '#f2f0ea', rough=0.4, var=0.03)
plastic_grey = M('plastic_grey', '#3b3f46', rough=0.5)
rubber = M('floor_rubber', '#2c2f35', rough=0.7, var=0.15, vscale=60, bump=0.3, bscale=180)
counter_m = M('counter', '#1d5866', rough=0.22, var=0.08, vscale=20, coat=0.5)
black_gloss = M('black_gloss', '#121316', rough=0.15)
paper = M('paper', '#f7f6f2', rough=0.9, var=0.05, bump=0.6, bscale=90)
red_emit = emit_mat('sign_red', '#ff2a1f', 9)
white_emit = emit_mat('sign_white', '#ffffff', 6)
amber_emit = emit_mat('amber', '#ffb020', 8)
led_red = emit_mat('led_red', '#ff1a10', 25)
ceiling_light = emit_mat('ceiling_light', '#fff4e6', 9)

# ================================================================ LAV (origin)
LAV = coll('LAV')
X0, Y0, Y1 = -0.5, -0.55, 0.55
room('lav_room', -0.5, 0.5, -0.55, 0.55, 0.0, 2.1, {'wall': plastic_w, 'floor': rubber, 'ceil': plastic_w}, LAV)
# vanity: cabinet + counter + trash flap
laminate = M('wood_laminate', '#8a5a36', rough=0.35, var=0.22, vscale=2.5, coat=0.3)
cab_body = box('cabinet_body', (1.0, 0.43, 0.8), (0, 0.335, 0.40), laminate, LAV, bevel=0.01)
cab_front = box('cabinet_front', (0.98, 0.02, 0.78), (0, 0.112, 0.41), laminate, LAV, bevel=0.006)
box('counter', (1.0, 0.46, 0.05), (0, 0.32, 0.825), counter_m, LAV, bevel=0.008)
box('flap', (0.26, 0.008, 0.14), (0.2, 0.099, 0.66), steel, LAV, bevel=0.004)
text('flap_push', 'PUSH', 0.035, (0.2, 0.094, 0.66), (PI / 2, 0, 0), black_gloss, LAV)
# sink and faucet
cyl('sink_rim', 0.17, 0.17, 0.012, (-0.2, 0.33, 0.853), steel, LAV, seg=64)
cyl('sink_bowl', 0.15, 0.15, 0.004, (-0.2, 0.33, 0.861), steel_dark, LAV, seg=64)
cyl('drain', 0.022, 0.022, 0.003, (-0.2, 0.33, 0.865), black_gloss, LAV)
cyl('faucet_post', 0.016, 0.016, 0.16, (-0.2, 0.5, 0.93), steel, LAV)
cyl('faucet_spout', 0.013, 0.011, 0.13, (-0.2, 0.44, 1.005), steel, LAV, rot=(PI / 2, 0, 0))
# mirror + frame
plane('mirror', 0.9, 0.62, (0, 0.547, 1.3), (PI / 2, 0, 0), mirror, LAV)
for i, (sz, loc) in enumerate([((0.94, 0.02, 0.025), (0, 0.54, 1.62)), ((0.94, 0.02, 0.025), (0, 0.54, 0.98)),
                               ((0.025, 0.02, 0.66), (-0.465, 0.54, 1.3)), ((0.025, 0.02, 0.66), (0.465, 0.54, 1.3))]):
    box(f'mirror_frame{i}', sz, loc, steel, LAV, bevel=0.004)
# NO SMOKING sign above the mirror (backlit)
sign = coll('LAV_sign', LAV)
box('nosmoke_back', (0.30, 0.014, 0.17), (0, 0.542, 1.80), black_gloss, sign, bevel=0.01)
cyl('nosmoke_ring', 0.052, 0.052, 0.004, (0, 0.533, 1.83), red_emit, sign, rot=(PI / 2, 0, 0), seg=64)
cyl('nosmoke_ring_in', 0.043, 0.043, 0.004, (0, 0.531, 1.83), black_gloss, sign, rot=(PI / 2, 0, 0), seg=64)
box('nosmoke_cig', (0.06, 0.003, 0.012), (-0.004, 0.528, 1.83), white_emit, sign, bevel=0)
box('nosmoke_tip', (0.012, 0.003, 0.012), (0.03, 0.528, 1.83), amber_emit, sign, bevel=0)
box('nosmoke_slash', (0.098, 0.003, 0.009), (0, 0.526, 1.83), red_emit, sign, bevel=0, rot=(0, PI / 4, 0))
text('nosmoke_text', 'NO SMOKING', 0.024, (0, 0.533, 1.745), (PI / 2, 0, 0), white_emit, sign)
# ceiling light + smoke detector + its placard
plane('lav_ceiling_light', 0.5, 0.3, (0, 0.05, 2.097), (PI, 0, 0), ceiling_light, LAV)
area_light('lav_key', (0, 0.05, 2.05), (0, 0, 0), 0.5, 48, '#ffe6c4', LAV, size_y=0.3)
box('mirror_lightbar', (0.86, 0.03, 0.03), (0, 0.53, 1.655), emit_mat('warm_bar', '#ffdcae', 12), LAV, bevel=0.01)
box('mood_strip', (0.96, 0.02, 0.012), (0, 0.105, 0.79), emit_mat('mood_blue', '#4aa8ff', 14), LAV, bevel=0)
area_light('mood_light', (0, 0.0, 0.76), (math.radians(180), 0, 0), 0.9, 9, '#4aa8ff', LAV, size_y=0.05, shadow=False)
box('grab_bar', (0.03, 0.42, 0.03), (-0.47, -0.05, 1.05), steel, LAV, bevel=0.012)
for gy in (-0.25, 0.15):
    box(f'grab_mount{gy}', (0.05, 0.03, 0.03), (-0.485, gy, 1.05), steel, LAV, bevel=0.008)
box('rts_sign', (0.008, 0.2, 0.07), (-0.494, 0.2, 1.88), black_gloss, LAV, bevel=0.004)
text('rts_text', 'RETURN TO SEAT', 0.016, (-0.489, 0.2, 1.88), (PI / 2, 0, PI / 2), amber_emit, LAV)
area_light('lav_mirror_bounce', (0, 0.45, 1.75), (math.radians(-70), 0, 0), 0.7, 14, '#fff4e8', LAV, size_y=0.1, shadow=False)
det = coll('LAV_detector', LAV)
cyl('smoke_detector', 0.06, 0.055, 0.03, (0.25, -0.2, 2.085), plastic_w2, det, seg=48)
sphere('smoke_led', 0.004, (0.29, -0.2, 2.069), led_red, det)
plac = coll('LAV_placard', LAV)
box('placard', (0.008, 0.24, 0.11), (-0.494, -0.25, 1.72), plastic_w2, plac, bevel=0.003)
text('placard_text', 'FEDERAL LAW PROVIDES FOR\nA PENALTY OF UP TO $2,000\nFOR TAMPERING WITH THE\nSMOKE DETECTOR',
     0.0135, (-0.489, -0.25, 1.72), (PI / 2, 0, PI / 2), black_gloss, plac)
# toilet (right wall)
cyl('toilet_bowl', 0.2, 0.16, 0.42, (0.27, -0.22, 0.21), steel, LAV, seg=48)
cyl('toilet_seat', 0.215, 0.215, 0.035, (0.27, -0.22, 0.44), plastic_w2, LAV, seg=48, bevel=0.01)
cyl('toilet_lid', 0.21, 0.21, 0.03, (0.27, -0.22, 0.475), plastic_w2, LAV, seg=48, bevel=0.01)
box('toilet_shroud', (0.12, 0.44, 0.5), (0.44, -0.22, 0.25), plastic_w2, LAV, bevel=0.02)
# paper towel dispenser (left wall)
box('towel_disp', (0.07, 0.28, 0.32), (-0.465, 0.27, 1.18), steel, LAV, bevel=0.008)
box('towel_tab', (0.004, 0.12, 0.06), (-0.43, 0.27, 1.005), paper, LAV, bevel=0)
# door (front wall) with the hero ashtray, lock and handle
door = box('lav_door', (0.64, 0.03, 1.92), (0, -0.535, 0.98), M('door_plastic', '#e6e2da', rough=0.45, var=0.04), LAV, bevel=0.01)
box('door_lock', (0.06, 0.02, 0.03), (0.24, -0.517, 1.02), steel, LAV, bevel=0.004)
box('door_handle', (0.16, 0.03, 0.025), (0.2, -0.512, 0.95), steel, LAV, bevel=0.008)
ash = coll('LAV_ashtray', LAV)
box('ashtray_housing', (0.15, 0.035, 0.105), (-0.12, -0.5, 1.12), steel, ash, bevel=0.006)
box('ashtray_inner', (0.125, 0.006, 0.06), (-0.12, -0.4815, 1.11), steel_dark, ash, bevel=0.002)
lid_bm = bmesh.new(); bmesh.ops.create_cube(lid_bm, size=1.0)
bmesh.ops.scale(lid_bm, vec=Vector((0.135, 0.007, 0.06)), verts=lid_bm.verts)
bmesh.ops.translate(lid_bm, vec=Vector((0, 0, -0.03)), verts=lid_bm.verts)  # hinge on the top edge
me = bpy.data.meshes.new('ashtray_lid'); lid_bm.to_mesh(me); lid_bm.free()
lid = bpy.data.objects.new('ashtray_lid', me); me.materials.append(steel); lid.location = (-0.12, -0.479, 1.143); ash.objects.link(lid)
md = lid.modifiers.new('bevel', 'BEVEL'); md.width = 0.002; md.segments = 2
# trash bin behind the cabinet front, full of paper towels
bin_bm = bmesh.new(); bmesh.ops.create_cube(bin_bm, size=1.0)
bmesh.ops.scale(bin_bm, vec=Vector((0.32, 0.3, 0.42)), verts=bin_bm.verts)
bmesh.ops.delete(bin_bm, geom=[f for f in bin_bm.faces if f.normal.z > 0.5], context='FACES')
bin_ob = bpy.data.objects.new('trash_bin', bpy.data.meshes.new('trash_bin')); bin_bm.to_mesh(bin_ob.data); bin_bm.free()
bin_ob.data.materials.append(steel_dark); bin_ob.location = (0.2, 0.33, 0.22); LAV.objects.link(bin_ob)
paper_tex = bpy.data.textures.new('crumple', 'CLOUDS'); paper_tex.noise_scale = 0.03
for k in range(26):
    p = sphere(f'towel{k:02d}', 0.05 + R.random() * 0.025, (0.2 + (R.random() - 0.5) * 0.24, 0.33 + (R.random() - 0.5) * 0.22,
                                                           0.28 + R.random() * 0.24), paper, LAV, seg=12,
               scale=(1, 0.8 + R.random() * 0.4, 0.7 + R.random() * 0.3))
    d = p.modifiers.new('crumple', 'DISPLACE'); d.texture = paper_tex; d.strength = 0.03; d.texture_coords = 'GLOBAL'
# fire, smoke, extinguisher spray: hidden until their shots
fx = coll('LAV_fx', LAV)
fire = box('fire_vol', (0.34, 0.32, 0.55), (0.2, 0.33, 0.6), volume_mat('flames', '#ff8a2a', 6.0, 9.0, '#ff7a1a', 14.0, 0.45), fx, bevel=0)
smoke = box('smoke_vol', (1.0, 1.1, 1.2), (0, 0, 1.45), volume_mat('smoke', '#3d3a37', 2.2, 4.0, contrast=0.4), fx, bevel=0)
spray = box('spray_vol', (0.9, 0.9, 1.4), (0.1, 0.05, 0.9), volume_mat('spray', '#ffffff', 16.0, 6.0, contrast=0.3), fx, bevel=0)
fl = point_light('fire_light', (0.2, 0.3, 0.75), 0.0, '#ff7a2a', 0.1, fx)
for o in (fire, smoke, spray):
    o.hide_render = True

# ================================================================ CABIN (x=60)
CAB = coll('CABIN')
CX = 60.0
cabin_wall = M('cabin_wall', '#efe9df', rough=0.45, var=0.03, panels=(1.62, 0.9, '#a9a296'), cull=True)
carpet = M('carpet', '#34466b', rough=0.95, var=0.25, vscale=25, bump=0.5, bscale=300)
fabric = M('seat_fabric', '#243e78', rough=0.9, var=0.1, vscale=30, bump=0.35, bscale=220)
headrest = M('headrest', '#f1f1ec', rough=0.8, bump=0.2, bscale=150)
seat_shell = M('seat_shell', '#4b5059', rough=0.45)
bin_m = M('bin', '#f1f0ea', rough=0.38, var=0.02, panels=(1.62, 2.0, '#bdb9b0'))
win_m = emit_mat('window_sky', '#cfe9ff', 4.5)
strip_m = emit_mat('cove_light', '#fff1dc', 7)
# fuselage shell, inward facing
sh = bmesh.new()
bmesh.ops.create_cone(sh, cap_ends=False, segments=72, radius1=1.95, radius2=1.95, depth=17)
bmesh.ops.rotate(sh, verts=sh.verts, cent=(0, 0, 0), matrix=__import__('mathutils').Matrix.Rotation(PI / 2, 3, 'X'))
bmesh.ops.translate(sh, vec=Vector((CX, 0, 1.05)), verts=sh.verts)
bmesh.ops.reverse_faces(sh, faces=sh.faces)
shell = bpy.data.objects.new('fuselage_in', bpy.data.meshes.new('fuselage_in')); sh.to_mesh(shell.data); sh.free()
shell.data.materials.append(cabin_wall); CAB.objects.link(shell)
for p in shell.data.polygons:
    p.use_smooth = True
box('cabin_floor', (3.6, 17, 0.1), (CX, 0, -0.05), carpet, CAB, bevel=0)
box('aisle_strip_l', (0.02, 17, 0.004), (CX - 0.26, 0, 0.002), M('aisle_led', '#8a8f99', rough=0.4), CAB, bevel=0)
# one seat-row mesh (3 seats) built once, linked many times
def seat_row(name):
    bm = bmesh.new()
    parts = []  # (size, loc, mat index)
    for s in range(3):
        x = s * 0.465
        parts += [((0.44, 0.46, 0.11), (x, 0.0, 0.44), 0), ((0.44, 0.09, 0.66), (x, -0.25, 0.8), 0),
                  ((0.38, 0.095, 0.17), (x, -0.25, 1.03), 1), ((0.40, 0.04, 0.5), (x, -0.30, 0.75), 2),
                  ((0.05, 0.05, 0.4), (x, 0.12, 0.2), 2)]
    for s in range(4):
        parts.append(((0.045, 0.42, 0.04), (s * 0.465 - 0.2325, 0.0, 0.62), 2))
    for size, loc, mi in parts:
        t = bmesh.new(); bmesh.ops.create_cube(t, size=1.0)
        bmesh.ops.scale(t, vec=Vector(size), verts=t.verts); bmesh.ops.translate(t, vec=Vector(loc), verts=t.verts)
        for f in t.faces:
            f.material_index = mi
        tm = bpy.data.meshes.new('_t'); t.to_mesh(tm); t.free(); bm.from_mesh(tm); bpy.data.meshes.remove(tm)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for mm in (fabric, headrest, seat_shell):
        me.materials.append(mm)
    return me
row_mesh = seat_row('seat_row')
ROW_PITCH = 0.82
ROWS = list(range(17, 31))   # row 23 sits at y = 0
def row_y(n):
    return (23 - n) * ROW_PITCH
for n in ROWS:
    y = row_y(n)
    for side in (-1, 1):
        ob = bpy.data.objects.new(f'row{n}_{"L" if side < 0 else "R"}', row_mesh)
        ob.location = (CX + side * 0.5 + (0 if side > 0 else -0.93), y, 0.0)
        md = ob.modifiers.new('bevel', 'BEVEL'); md.width = 0.025; md.segments = 3; md.limit_method = 'ANGLE'; md.harden_normals = True
        CAB.objects.link(ob)
    for side in (-1, 1):
        box(f'window{n}_{side}', (0.03, 0.27, 0.37), (CX + side * 1.84, y - 0.1, 1.08), win_m, CAB, bevel=0.1, seg=6,
            rot=(0, side * math.radians(-12), 0))
        box(f'bezel{n}_{side}', (0.02, 0.36, 0.46), (CX + side * 1.83, y - 0.1, 1.08), M('bezel', '#dad8d1', rough=0.4), CAB,
            bevel=0.12, seg=6, rot=(0, side * math.radians(-12), 0))
for side in (-1, 1):
    box(f'bins_{side}', (0.78, 17, 0.44), (CX + side * 1.33, 0, 1.93), bin_m, CAB, bevel=0.06, seg=4,
        rot=(0, side * math.radians(8), 0))
    box(f'cove_{side}', (0.03, 17, 0.02), (CX + side * 0.95, 0, 1.69), strip_m, CAB, bevel=0)
    box(f'uplight_{side}', (0.03, 17, 0.02), (CX + side * 0.98, 0, 2.17), emit_mat('uplight', '#ffc896', 14), CAB, bevel=0)
    for k in range(-3, 4):
        area_light(f'uplight_l{side}{k}', (CX + side * 0.9, k * 2.4, 2.2), (0, side * math.radians(-35), 0), 0.15, 25, '#ffc28a', CAB, size_y=2.4, shadow=False)
    box(f'psu_{side}', (0.32, 17, 0.03), (CX + side * 1.1, 0, 1.70), M('psu', '#e4e2dc', rough=0.45), CAB, bevel=0.005)
for k in range(-3, 4):
    area_light(f'cabin_down{k}', (CX, k * 2.4, 2.25), (0, 0, 0), 0.9, 55, '#ffe9cf', CAB, size_y=1.6)
for side in (-1, 1):
    for k in range(-3, 4):
        area_light(f'cabin_win{side}{k}', (CX + side * 1.55, k * 2.4, 1.1), (0, side * PI / 2, 0), 0.6, 14, '#e6f2ff', CAB, shadow=False)
for k in range(-3, 4):
    area_light(f'sunbeam{k}', (CX + 1.7, k * 2.4 - 0.3, 1.25), (0, math.radians(-62), 0), 0.25, 140, '#ffe2b0', CAB, size_y=0.32, spread=20)
# row number and the seatbelt sign above row 23
text('row23', '23', 0.07, (CX - 0.97, row_y(23) + 0.05, 1.79), (PI / 2, 0, PI / 2), M('row_num', '#2c3036', rough=0.5), CAB)
text('row23b', '23', 0.07, (CX + 0.97, row_y(23) + 0.05, 1.79), (PI / 2, 0, -PI / 2), M('row_num', '#2c3036'), CAB)
psu = coll('CABIN_psu', CAB)
box('psu_panel', (0.14, 0.22, 0.012), (CX - 1.0, row_y(23) - 0.2, 1.683), black_gloss, psu, bevel=0.004)
belt_on = emit_mat('belt_icon', '#ffc24a', 10)
belt_m, belt_tex = image_mat('belt_icon', os.path.join(HERE, 'tex', 'glyph_belt.png'), emission=6.0, alpha=False)
belt_m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0, 0, 0, 1)
icon = plane('seatbelt_icon', 0.055, 0.055, (CX - 1.0, row_y(23) - 0.25, 1.676), (PI, 0, PI / 2), belt_m, psu)
ns_m, _ = image_mat('nosmoke_glyph', os.path.join(HERE, 'tex', 'glyph_nosmoke.png'), emission=5.0, alpha=False)
plane('nosmoke_icon', 0.055, 0.055, (CX - 1.0, row_y(23) - 0.15, 1.676), (PI, 0, PI / 2), ns_m, psu)
# front partition with the lavatory door (outside view)
FRONT = -(31 - 23) * ROW_PITCH + 6.4  # placeholder, recomputed below
FY = row_y(16) + 1.1
box('partition', (3.9, 0.06, 2.4), (CX, FY, 1.2), M('partition', '#cfc4b2', rough=0.42, var=0.05), CAB, bevel=0.01)
for i, (sz, lc) in enumerate([((0.05, 0.03, 1.96), (CX + 0.2, FY - 0.045, 0.98)), ((0.05, 0.03, 1.96), (CX + 0.9, FY - 0.045, 0.98)),
                              ((0.75, 0.03, 0.05), (CX + 0.55, FY - 0.045, 1.96))]):
    box(f'door_trim{i}', sz, lc, M('steel', '#c9ccd0'), CAB, bevel=0.008)
box('cab_lav_door', (0.66, 0.035, 1.9), (CX + 0.55, FY - 0.04, 0.96), M('door_plastic', '#e6e2da'), CAB, bevel=0.012)
box('lav_sign_plate', (0.42, 0.012, 0.09), (CX + 0.55, FY - 0.06, 2.08), black_gloss, CAB, bevel=0.006)
text('lav_sign', 'LAVATORY', 0.05, (CX + 0.55, FY - 0.068, 2.08), (PI / 2, 0, 0), white_emit, CAB)
occ = coll('CABIN_occupied', CAB)
box('occ_plate', (0.22, 0.01, 0.07), (CX + 0.8, FY - 0.062, 1.05), black_gloss, occ, bevel=0.004)
text('occ_vacant', 'VACANT', 0.03, (CX + 0.8, FY - 0.069, 1.05), (PI / 2, 0, 0), emit_mat('green', '#33e06a', 6), occ)
t_occ = text('occ_occupied', 'OCCUPIED', 0.028, (CX + 0.8, FY - 0.069, 1.05), (PI / 2, 0, 0), emit_mat('occ_red', '#ff3a2a', 7), occ)
t_occ.hide_render = True
ash2 = coll('CABIN_ashtray', CAB)
box('out_ashtray', (0.17, 0.035, 0.12), (CX + 0.0, FY - 0.048, 1.12), steel, ash2, bevel=0.007)
box('out_ashtray_lid', (0.15, 0.008, 0.06), (CX + 0.0, FY - 0.068, 1.135), steel_dark, ash2, bevel=0.002)

# ================================================================ MEETING ROOM (x=120)
MEET = coll('MEETING')
MX = 120.0
room('meet_room', MX - 3.5, MX + 3.5, -3.0, 3.0, 0, 3.0,
     {'wall': M('meet_wall', '#dfe4ea', rough=0.6, var=0.03, cull=True, panels=(1.2, 3.0, '#c7ccd3')),
      'floor': M('meet_floor', '#8a6748', rough=0.62, var=0.12, vscale=4, bump=0.15, bscale=80), 'ceil': M('meet_ceil', '#f3f3f1', rough=0.8, cull=True)},
     MEET)
sk_path = os.path.join(HERE, 'tex', 'skyline.png')
skm = image_mat('skyline', sk_path, emission=0.85, alpha=False)[0] if os.path.exists(sk_path) else emit_mat('meet_sky', '#d7ecff', 3.5)
plane('meet_window', 4.2, 1.9, (MX, 2.99, 1.65), (PI / 2, 0, 0), skm, MEET)
for i in range(5):
    box(f'mullion{i}', (0.05, 0.05, 1.95), (MX - 2.1 + i * 1.05, 2.96, 1.65), M('mullion', '#2b2f36', rough=0.4), MEET, bevel=0.005)
walnut = M('walnut', '#5a3a22', rough=0.3, var=0.25, vscale=3, coat=0.4)
box('table', (3.2, 1.25, 0.06), (MX, 0.4, 0.76), walnut, MEET, bevel=0.012)
for lx in (-1.4, 1.4):
    box(f'table_leg{lx}', (0.08, 1.0, 0.72), (MX + lx, 0.4, 0.37), M('steel_black', '#222428', rough=0.35, metal=0.8), MEET, bevel=0.01)
bp_path = os.path.join(HERE, 'tex', 'blueprint.png')
if os.path.exists(bp_path):
    bpm, _ = image_mat('blueprint', bp_path, emission=0.15, alpha=False, rough=0.8)
else:
    bpm = M('blueprint_plain', '#2f6fb5', rough=0.8)
plane('blueprint_sheet', 0.84, 0.6, (MX - 0.2, 0.35, 0.792), (0, 0, math.radians(-6)), bpm, MEET)
mini = coll('MEET_ashtray', MEET)
box('mini_ashtray', (0.07, 0.05, 0.03), (MX - 0.05, 0.3, 0.81), steel, mini, bevel=0.004)
box('whiteboard', (2.4, 0.03, 1.2), (MX - 3.47, 0.0, 1.5), M('whiteboard', '#fbfbf9', rough=0.15), MEET, bevel=0.01, rot=(0, 0, PI / 2))
chair_m = M('chair', '#30343b', rough=0.6); chair_leg = M('steel_black', '#222428', rough=0.35, metal=0.8)
for i, (cx, cy, back) in enumerate([(-1.1, -0.5, -1), (0.0, -0.5, -1), (1.1, -0.5, -1), (-1.1, 1.3, 1), (1.1, 1.3, 1)]):
    box(f'chair{i}', (0.5, 0.5, 0.08), (MX + cx, cy, 0.48), chair_m, MEET, bevel=0.02)
    box(f'chair_back{i}', (0.5, 0.06, 0.55), (MX + cx, cy + back * 0.24, 0.8), chair_m, MEET, bevel=0.025)
    cyl(f'chair_post{i}', 0.025, 0.025, 0.42, (MX + cx, cy, 0.22), chair_leg, MEET)
    cyl(f'chair_base{i}', 0.26, 0.26, 0.03, (MX + cx, cy, 0.02), chair_leg, MEET, bevel=0.01)
cyl('plant_pot', 0.22, 0.17, 0.45, (MX + 3.0, 2.5, 0.225), M('pot', '#d8cfc3', rough=0.6), MEET, bevel=0.01)
sphere('plant', 0.45, (MX + 3.0, 2.5, 0.85), M('leaves', '#4f8f46', rough=0.7, var=0.3, vscale=12, bump=0.6, bscale=30), MEET, scale=(1, 1, 1.2))
for k in (-1, 1):
    area_light(f'meet_light{k}', (MX + k * 1.0, 0.4, 2.9), (0, 0, 0), 1.2, 180, '#fff4e6', MEET, size_y=0.35)
area_light('meet_window_light', (MX, 2.7, 1.7), (math.radians(90), 0, 0), 4.0, 260, '#dceeff', MEET, size_y=1.8, shadow=False)

# ================================================================ SKY: the airliner above the clouds (x=1000)
SKY = coll('SKY')
SX = 1000.0
livery = bpy.data.materials.new('livery'); livery.use_nodes = True
LN, LL = livery.node_tree.nodes, livery.node_tree.links
lb = LN['Principled BSDF']; lb.inputs['Roughness'].default_value = 0.28; lb.inputs['Coat Weight'].default_value = 0.6
ltc = LN.new('ShaderNodeNewGeometry'); lsep = LN.new('ShaderNodeSeparateXYZ'); lmr = LN.new('ShaderNodeMapRange')
lmr.inputs['From Min'].default_value = -1.95; lmr.inputs['From Max'].default_value = 1.95
lramp = LN.new('ShaderNodeValToRGB'); lramp.color_ramp.interpolation = 'CONSTANT'
lramp.color_ramp.elements[0].color = hexc('#1c3a70'); lramp.color_ramp.elements[1].position = 0.34
lramp.color_ramp.elements[1].color = hexc('#f6f7f8')
el = lramp.color_ramp.elements.new(0.30); el.color = hexc('#ff8a2a')
LL.new(ltc.outputs['Position'], lsep.inputs[0]); LL.new(lsep.outputs['Z'], lmr.inputs['Value'])
LL.new(lmr.outputs['Result'], lramp.inputs['Fac']); LL.new(lramp.outputs['Color'], lb.inputs['Base Color'])
wing_m = M('wing', '#c8ccd2', rough=0.32, metal=0.35)
fin_m = M('fin', '#1c3a70', rough=0.3, coat=0.5)
cyl('fuselage', 1.95, 1.95, 30, (SX, 0, 0), livery, SKY, seg=64, rot=(PI / 2, 0, 0))
sphere('nose', 1.95, (SX, 15, 0), livery, SKY, scale=(1, 2.1, 1), seg=48)
cone = cyl('tailcone', 1.95, 0.45, 8, (SX, -19, 0.55), livery, SKY, seg=48, rot=(PI / 2 + math.radians(-8), 0, 0))
def slab(name, pts, thick, mat, z_tip=0.0):
    """Wing-like slab from a 2D outline in the XY plane [(x,y)...], thinner toward the tip."""
    bm = bmesh.new()
    top = [bm.verts.new((x, y, z_tip * abs(x - pts[0][0]) / max(1, abs(pts[1][0] - pts[0][0])) + thick / 2)) for x, y in pts]
    bot = [bm.verts.new((x, y, z_tip * abs(x - pts[0][0]) / max(1, abs(pts[1][0] - pts[0][0])) - thick / 2)) for x, y in pts]
    bm.faces.new(top); bm.faces.new(list(reversed(bot)))
    n = len(pts)
    for i in range(n):
        bm.faces.new([top[i], top[(i + 1) % n], bot[(i + 1) % n], bot[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); me.materials.append(mat); SKY.objects.link(ob)
    md = ob.modifiers.new('bevel', 'BEVEL'); md.width = 0.08; md.segments = 3
    return ob
for s in (-1, 1):
    slab(f'wing{s}', [(SX + s * 1.6, 3.5), (SX + s * 17.5, -5.2), (SX + s * 17.5, -6.8), (SX + s * 1.6, -3.4)], 0.42, wing_m, z_tip=1.3)
    slab(f'hstab{s}', [(SX + s * 0.8, -16.5), (SX + s * 6.5, -19.8), (SX + s * 6.5, -20.8), (SX + s * 0.8, -19.6)], 0.22, wing_m)
    cyl(f'engine{s}', 1.0, 0.85, 3.6, (SX + s * 5.8, 3.8, -1.25), M('nacelle', '#e9ebee', rough=0.3, metal=0.2, coat=0.5), SKY, seg=48, rot=(PI / 2, 0, 0))
    cyl(f'intake{s}', 0.82, 0.82, 0.05, (SX + s * 5.8, 5.62, -1.25), M('intake', '#1a1b1f', rough=0.5, metal=0.6), SKY, seg=48, rot=(PI / 2, 0, 0))
    box(f'pylon{s}', (0.25, 2.6, 0.9), (SX + s * 5.8, 3.2, -0.55), wing_m, SKY, bevel=0.06)
fbm = bmesh.new()   # vertical fin, outline in the YZ plane, thickness along X
fo = [(-13.5, 1.2), (-19.2, 7.9), (-21.2, 7.9), (-21.8, 1.2)]
ft = [fbm.verts.new((SX + 0.17, y, z)) for y, z in fo]
fb = [fbm.verts.new((SX - 0.17, y, z)) for y, z in fo]
fbm.faces.new(ft); fbm.faces.new(list(reversed(fb)))
for i in range(4):
    fbm.faces.new([ft[i], ft[(i + 1) % 4], fb[(i + 1) % 4], fb[i]])
bmesh.ops.recalc_face_normals(fbm, faces=fbm.faces)
fin = bpy.data.objects.new('fin', bpy.data.meshes.new('fin')); fbm.to_mesh(fin.data); fbm.free()
fin.data.materials.append(fin_m); SKY.objects.link(fin)
fmd = fin.modifiers.new('bevel', 'BEVEL'); fmd.width = 0.08; fmd.segments = 3
win_dark = M('win_dark', '#14181f', rough=0.1, metal=0.2)
for s in (-1, 1):
    for k in range(40):
        box(f'pwin{s}_{k}', (0.06, 0.24, 0.32), (SX + s * 1.92, 11.5 - k * 0.6, 0.55), win_dark, SKY, bevel=0.1, seg=3)
box('cockpit', (2.2, 0.9, 0.45), (SX, 16.2, 0.8), win_dark, SKY, bevel=0.15)
# clouds: a sea of cloud volume below + a few puffs
cloud = volume_mat('clouds', '#ffffff', 0.10, 0.018, contrast=0.5, falloff=False)
box('cloud_sea', (900, 900, 70), (SX, 0, -95), cloud, SKY, bevel=0)
puff = volume_mat('puffs', '#ffffff', 0.35, 0.05, contrast=0.45, falloff=False)
for k in range(6):
    box(f'puff{k}', (40, 40, 22), (SX - 120 + k * 50 + R.random() * 20, -60 - R.random() * 80, -45 + R.random() * 20), puff, SKY, bevel=0)

# ================================================================ light probes
def sphere_probe(name, loc, radius, c):
    pd = bpy.data.lightprobes.new(name, 'SPHERE')
    pd.influence_distance = radius
    try:
        pd.clip_start = 0.05
    except Exception:
        pass
    ob = bpy.data.objects.new(name, pd); ob.location = loc; c.objects.link(ob)
    return ob
sphere_probe('probe_lav', (0, 0.05, 1.3), 1.4, LAV)
for k in (-4, 0, 4):
    sphere_probe(f'probe_cabin{k}', (CX, k * 1.6, 1.3), 3.0, CAB)
sphere_probe('probe_meet', (MX, 0.4, 1.5), 4.5, MEET)
def volume_probe(name, loc, half, res, c):
    pd = bpy.data.lightprobes.new(name, 'VOLUME')
    try:
        pd.resolution_x, pd.resolution_y, pd.resolution_z = res
    except Exception:
        pass
    ob = bpy.data.objects.new(name, pd); ob.location = loc; ob.scale = half; c.objects.link(ob)
    return ob
volume_probe('gi_lav', (0, 0, 1.05), (0.52, 0.57, 1.07), (6, 6, 10), LAV)
volume_probe('gi_cabin', (CX, 0, 1.15), (1.95, 8.4, 1.15), (8, 24, 6), CAB)
volume_probe('gi_meet', (MX, 0, 1.5), (3.5, 3.0, 1.5), (10, 8, 5), MEET)

# ================================================================ test cameras (one per set)
TEST = coll('TEST_CAMS')
camera('TEST_lav', (0.0, -0.42, 1.6), (0.05, 0.55, 1.35), lens=16, fstop=4, c=TEST)
camera('TEST_lav_door', (0.1, 0.25, 1.35), (-0.12, -0.5, 1.12), lens=26, fstop=2.0, c=TEST)
camera('TEST_cabin', (CX + 0.05, row_y(28), 1.55), (CX - 0.4, row_y(22), 1.0), lens=22, fstop=2.8, c=TEST)
camera('TEST_meeting', (MX + 1.5, -2.6, 1.9), (MX - 0.2, 0.6, 0.9), lens=24, fstop=4, c=TEST)
camera('TEST_sky', (SX - 30, 26, 7), (SX, -2, 0), lens=30, fstop=16, c=TEST)

scene.frame_start, scene.frame_end = 1, 1
out = os.path.join(HERE, 'sets.blend')
bpy.ops.wm.save_as_mainfile(filepath=out)
print('saved', out, 'objects:', len(bpy.data.objects))
