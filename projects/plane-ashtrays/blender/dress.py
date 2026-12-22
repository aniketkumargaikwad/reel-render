"""Set dressing: turns the bare sets into lived-in, illustrated ones. Run on sets.blend:
    blender -b sets.blend -P dress.py        -> saves sets_dressed.blend (shots.py runs on that)
Adds: ink outlines, rear galley, real seats, windows with a view, clutter, bathroom props, city office,
sculpted clouds, sun, moon, stars. Rendering is Cycles, so all light and shadow is ray traced."""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import HERE, M, area_light, box, coll, cyl, emit_mat, hexc, plane, point_light, sphere, text  # noqa: E402

scene = bpy.context.scene
PI = math.pi
rnd = random.Random(23)
O = bpy.data.objects
LAV, CAB, MEET, SKY = (bpy.data.collections[n] for n in ('LAV', 'CABIN', 'MEETING', 'SKY'))
CX, MX, SX = 60.0, 120.0, 1000.0
row_y = lambda n: (23 - n) * 0.82
FY = row_y(16) + 1.1


def drop(*names):
    for o in list(bpy.data.objects):
        if any(o.name == n or (n.endswith('*') and o.name.startswith(n[:-1])) for n in names):
            bpy.data.objects.remove(o, do_unlink=True)


# ------------------------------------------------------------------ materials: culling that Cycles understands, richer surfaces
def nodes(m):
    return m.node_tree.nodes, m.node_tree.links


def camera_cull(m):
    """Room shells: the near wall is invisible to the camera only (Cycles has no backface culling)."""
    N, L = nodes(m)
    out = N['Material Output']; src = out.inputs['Surface'].links[0].from_socket
    geo, lp, mul = N.new('ShaderNodeNewGeometry'), N.new('ShaderNodeLightPath'), N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    L.new(geo.outputs['Backfacing'], mul.inputs[0]); L.new(lp.outputs['Is Camera Ray'], mul.inputs[1])
    tr, mix = N.new('ShaderNodeBsdfTransparent'), N.new('ShaderNodeMixShader')
    L.new(mul.outputs[0], mix.inputs[0]); L.new(src, mix.inputs[1]); L.new(tr.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], out.inputs['Surface'])
    m.use_backface_culling = False


def paint(m, grime=0.28, scale=3.0, tint='#5b4378'):
    """Hand-painted feel: large soft colour patches plus plum in the creases."""
    N, L = nodes(m)
    b = N.get('Principled BSDF')
    if not b or m.get('painted'):
        return
    m['painted'] = 1
    bc = b.inputs['Base Color']
    src = bc.links[0].from_socket if bc.links else None
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.samples = 4; ao.inputs['Distance'].default_value = 0.16
    tc, nz = N.new('ShaderNodeTexCoord'), N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 5
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    ramp = N.new('ShaderNodeMapRange'); ramp.inputs['From Min'].default_value = 0.35; ramp.inputs['From Max'].default_value = 0.68; ramp.inputs['To Max'].default_value = grime
    L.new(nz.outputs['Fac'], ramp.inputs['Value'])
    inv = N.new('ShaderNodeMapRange'); inv.inputs['From Min'].default_value = 0.45; inv.inputs['From Max'].default_value = 1.0; inv.inputs['To Min'].default_value = 0.8; inv.inputs['To Max'].default_value = 0.0
    L.new(ao.outputs['AO'], inv.inputs['Value'])
    mx = N.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; L.new(ramp.outputs[0], mx.inputs[0]); L.new(inv.outputs[0], mx.inputs[1])
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    if src:
        L.new(src, mix.inputs[6])
    else:
        mix.inputs[6].default_value = bc.default_value
    mix.inputs[7].default_value = hexc(tint); L.new(mx.outputs[0], mix.inputs[0]); L.new(mix.outputs[2], bc)


def pattern(name, base, fg, kind, scale, rough=0.85):
    m = M(name, base, rough=rough, bump=0.3, bscale=240)
    N, L = nodes(m); b = N['Principled BSDF']; tc = N.new('ShaderNodeTexCoord')
    if kind == 'checker':
        t = N.new('ShaderNodeTexChecker'); t.inputs['Color1'].default_value = hexc(base); t.inputs['Color2'].default_value = hexc(fg); t.inputs['Scale'].default_value = scale; col = t.outputs['Color']
        L.new(tc.outputs['Object'], t.inputs['Vector'])
    else:
        w = N.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = scale; w.bands_direction = 'DIAGONAL' if kind == 'twill' else 'X'
        L.new(tc.outputs['Object'], w.inputs['Vector']); r = N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = hexc(base); r.color_ramp.elements[1].color = hexc(fg); r.color_ramp.elements[0].position = 0.45
        L.new(w.outputs['Fac'], r.inputs['Fac']); col = r.outputs['Color']
    L.new(col, b.inputs['Base Color'])
    return m


for m in list(bpy.data.materials):
    if m.use_backface_culling:
        camera_cull(m)

# ------------------------------------------------------------------ CABIN
steel = bpy.data.materials['steel']; dark = bpy.data.materials['black_gloss']
fabric = bpy.data.materials['seat_fabric']
N, L = nodes(fabric)     # woven navy with a small orange fleck
b = N['Principled BSDF']; tc = N.new('ShaderNodeTexCoord'); vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 42; L.new(tc.outputs['Object'], vo.inputs['Vector'])
rp = N.new('ShaderNodeValToRGB'); rp.color_ramp.interpolation = 'CONSTANT'; rp.color_ramp.elements[0].color = hexc('#f0954a'); rp.color_ramp.elements[1].color = hexc('#2b4f9c'); rp.color_ramp.elements[1].position = 0.13
L.new(vo.outputs['Distance'], rp.inputs['Fac']); L.new(rp.outputs['Color'], b.inputs['Base Color'])

seat = O['row23_L'].data     # rebuild the shared seat-row mesh: every row updates
bm = bmesh.new()
mats = [fabric, bpy.data.materials['headrest'], bpy.data.materials['seat_shell'], M('piping', '#f08a3c', rough=0.6), M('tray', '#cdd3de', rough=0.35), M('mag_a', '#d8443a', rough=0.4), M('mag_b', '#2f9e8f', rough=0.4), M('belt_web', '#1e2436', rough=0.8), steel]


def add(size, loc, mi, bev=0.02, seg=3, rx=0.0):
    t = bmesh.new(); bmesh.ops.create_cube(t, size=1.0); bmesh.ops.scale(t, vec=Vector(size), verts=t.verts)
    bmesh.ops.bevel(t, geom=t.edges[:], offset=min(bev, min(size) * 0.45), segments=seg, affect='EDGES', profile=0.6)
    if rx:
        bmesh.ops.rotate(t, verts=t.verts, cent=(0, 0, 0), matrix=__import__('mathutils').Matrix.Rotation(rx, 3, 'X'))
    bmesh.ops.translate(t, vec=Vector(loc), verts=t.verts)
    for f in t.faces:
        f.material_index = mi; f.smooth = True
    me = bpy.data.meshes.new('_t'); t.to_mesh(me); t.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)


for s in range(3):
    x = s * 0.465
    add((0.43, 0.48, 0.15), (x, 0.0, 0.43), 0, 0.06, 5); add((0.40, 0.10, 0.36), (x, -0.235, 0.66), 0, 0.05, 5, -0.10)
    add((0.41, 0.11, 0.26), (x, -0.265, 0.93), 0, 0.05, 5, -0.10); add((0.31, 0.05, 0.19), (x, -0.215, 1.02), 1, 0.024, 4, -0.10)
    for d in (-1, 1):
        add((0.055, 0.15, 0.24), (x + d * 0.185, -0.225, 0.96), 0, 0.025, 4, -0.10)          # headrest wings
        add((0.012, 0.47, 0.016), (x + d * 0.17, 0.0, 0.507), 3, 0.005, 2); add((0.034, 0.30, 0.012), (x + d * 0.10, -0.04, 0.515), 7, 0.004, 1)
    add((0.36, 0.012, 0.014), (x, -0.18, 0.81), 3, 0.005, 2); add((0.07, 0.05, 0.022), (x, 0.09, 0.522), 8, 0.006, 2)
    add((0.42, 0.05, 0.60), (x, -0.325, 0.78), 2, 0.03, 4, -0.10); add((0.36, 0.022, 0.22), (x, -0.362, 0.80), 4, 0.01, 2, -0.10); add((0.04, 0.02, 0.03), (x, -0.385, 0.915), 8, 0.006, 2)
    add((0.36, 0.03, 0.17), (x, -0.352, 0.565), 2, 0.012, 2, -0.10); add((0.17, 0.012, 0.21), (x - 0.06, -0.345, 0.60), 5 + s % 2, 0.003, 1, -0.16); add((0.15, 0.010, 0.19), (x + 0.07, -0.350, 0.59), 6 - s % 2, 0.003, 1, -0.05)
for s in range(4):
    add((0.052, 0.40, 0.045), (s * 0.465 - 0.2325, 0.0, 0.63), 2, 0.018, 4); add((0.03, 0.30, 0.18), (s * 0.465 - 0.2325, -0.03, 0.53), 2, 0.012, 2); add((0.02, 0.05, 0.02), (s * 0.465 - 0.2325, 0.15, 0.655), 8, 0.005, 2)
for s in (0.2, 0.75):
    add((0.05, 0.42, 0.05), (s, 0, 0.30), 8, 0.012, 2); add((0.045, 0.045, 0.30), (s, 0.16, 0.15), 8, 0.012, 2); add((0.045, 0.045, 0.32), (s, -0.16, 0.15), 8, 0.012, 2)
seat.clear_geometry(); seat.materials.clear()
for m in mats:
    seat.materials.append(m)
bm.to_mesh(seat); bm.free()
for o in O:
    if o.data is seat:
        o.modifiers.clear()

# carpet with a woven border, metal seat tracks, floor path lights
carpet = pattern('carpet2', '#33406e', '#3f5190', 'checker', 26); O['cabin_floor'].data.materials[0] = carpet
drop('aisle_strip_l')
for s in (-1, 1):
    box(f'aisle_edge{s}', (0.035, 17, 0.006), (CX + s * 0.27, 0, 0.003), M('aisle_gold', '#d59a45', rough=0.7), CAB, bevel=0)
    box(f'seat_track{s}', (0.03, 17, 0.012), (CX + s * 0.62, 0, 0.004), steel, CAB, bevel=0.002)
    for k in range(-9, 10):
        box(f'path{s}_{k}', (0.018, 0.07, 0.01), (CX + s * 0.245, k * 0.82 + 0.4, 0.008), emit_mat('path_led', '#ffe0a0', 5), CAB, bevel=0.003)

# windows: an actual view (gradient sky + clouds) behind a frame, blinds drawn to different heights, wall panels
view = bpy.data.materials.new('window_view'); view.use_nodes = True
N, L = nodes(view); N.remove(N['Principled BSDF']); em = N.new('ShaderNodeEmission'); em.name = 'VIEW'; geo = N.new('ShaderNodeNewGeometry'); sep = N.new('ShaderNodeSeparateXYZ'); L.new(geo.outputs['Position'], sep.inputs[0])
mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.90; mr.inputs['From Max'].default_value = 1.27; L.new(sep.outputs['Z'], mr.inputs['Value'])
nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 5; nz.inputs['Detail'].default_value = 5; L.new(geo.outputs['Position'], nz.inputs['Vector'])
ad = N.new('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 0.7; ad.inputs[2].default_value = -0.35; L.new(nz.outputs['Fac'], ad.inputs[0])
a2 = N.new('ShaderNodeMath'); L.new(mr.outputs[0], a2.inputs[0]); L.new(ad.outputs[0], a2.inputs[1])
rp = N.new('ShaderNodeValToRGB'); rp.name = 'RAMP'; e = rp.color_ramp.elements; e[0].color = hexc('#fff4e6'); e[1].color = hexc('#4f93e0'); e.new(0.42).color = hexc('#ffe2b8'); e.new(0.5).color = hexc('#a9d2f7')
L.new(a2.outputs[0], rp.inputs['Fac']); L.new(rp.outputs['Color'], em.inputs['Color']); em.inputs['Strength'].default_value = 2.2
tint = N.new('ShaderNodeMix'); tint.name = 'TINT'; tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs[0].default_value = 1; tint.inputs[7].default_value = (1, 1, 1, 1)
L.new(rp.outputs['Color'], tint.inputs[6]); L.new(tint.outputs[2], em.inputs['Color']); L.new(em.outputs[0], N['Material Output'].inputs['Surface'])
blind = M('blind', '#efe8da', rough=0.6)
for o in list(O):
    if o.name.startswith('window') and o.name[6].isdigit():
        o.data.materials.clear(); o.data.materials.append(view)
for n in range(17, 31):
    for s in (-1, 1):
        y = row_y(n) - 0.1; tiltz = s * math.radians(-12); h = rnd.choice([0.05, 0.05, 0.1, 0.16, 0.05, 0.24])
        box(f'blind{n}_{s}', (0.016, 0.27, h), (CX + s * 1.823, y, 1.265 - h / 2), blind, CAB, bevel=0.006, rot=(0, tiltz, 0)); box(f'blindtab{n}_{s}', (0.022, 0.07, 0.014), (CX + s * 1.815, y, 1.27 - h), steel, CAB, bevel=0.004)
        box(f'wallrib{n}_{s}', (0.03, 0.03, 0.95), (CX + s * 1.845, y - 0.41, 1.15), M('wallrib', '#d8cdbb', rough=0.5), CAB, bevel=0.01, rot=(0, s * math.radians(-8), 0))
    for s in (-1, 1):       # overhead bin doors: gap lines, latch, placard; vents and reading lights below
        y = row_y(n)
        box(f'binlatch{n}_{s}', (0.03, 0.13, 0.028), (CX + s * 0.94, y, 1.80), steel, CAB, bevel=0.008); box(f'bingap{n}_{s}', (0.012, 0.012, 0.40), (CX + s * 0.938, y - 0.41, 1.93), dark, CAB, bevel=0, rot=(0, s * math.radians(8), 0))
        for d in (-0.13, 0, 0.13):
            cyl(f'vent{n}_{s}_{d}', 0.022, 0.030, 0.022, (CX + s * 1.12, y + d + 0.24, 1.677), M('vent', '#9aa0ac', rough=0.35), CAB, seg=14); cyl(f'rlamp{n}_{s}_{d}', 0.017, 0.017, 0.008, (CX + s * 1.04, y + d + 0.24, 1.682), emit_mat('readlamp', '#ffdf9e', 14), CAB, seg=14)

# rear galley: closes the fuselage behind the last row (there used to be a hole into the sky)
RY = row_y(31) + 0.1
box('front_top', (3.9, 0.05, 1.0), (CX, FY + 0.02, 2.88), M('partition_top', '#cfc4b2', rough=0.45), CAB, bevel=0)
box('rear_wall', (4.0, 0.08, 4.2), (CX, RY - 0.7, 1.1), M('rear_wall', '#c9b291', rough=0.5, var=0.12), CAB, bevel=0)
curt = M('curtain', '#8a2f4a', rough=0.85)
for s in (-1, 1):
    for k in range(7):
        cyl(f'curtain{s}_{k}', 0.045, 0.055, 1.85, (CX + s * (0.34 + k * 0.062), RY + 0.02 * (k % 2), 0.95), curt, CAB, seg=14)
cyl('curtain_rail', 0.014, 0.014, 1.9, (CX, RY, 1.90), steel, CAB, rot=(0, PI / 2, 0), seg=12)
for r in range(3):
    for c in range(4):
        box(f'galley{r}{c}', (0.21, 0.05, 0.30), (CX - 0.34 + c * 0.225, RY - 0.63, 0.75 + r * 0.33), M('galley_box', '#aab2c0', rough=0.3, metal=0.6), CAB, bevel=0.012); box(f'galleyh{r}{c}', (0.09, 0.02, 0.02), (CX - 0.34 + c * 0.225, RY - 0.60, 0.82 + r * 0.33), M('latch_red', '#d8443a', rough=0.4), CAB, bevel=0.004)
box('exit_plate', (0.36, 0.03, 0.13), (CX, RY + 0.08, 2.05), emit_mat('exit_green', '#1fae62', 3.2), CAB, bevel=0.012); text('exit_txt', 'EXIT', 0.095, (CX, RY + 0.097, 2.05), (PI / 2, 0, PI), emit_mat('exit_white', '#ffffff', 6), CAB)
area_light('galley_light', (CX, RY - 0.3, 1.85), (0, 0, 0), 0.7, 14, '#ffc98a', CAB, size_y=0.3)
# drinks trolley parked at the galley
TY = RY + 0.45
box('cart', (0.30, 0.55, 0.88), (CX, TY, 0.52), M('cart', '#8f9bb0', rough=0.3, metal=0.7), CAB, bevel=0.02); box('cart_top', (0.33, 0.58, 0.03), (CX, TY, 0.975), M('cart_top', '#eceff4', rough=0.4), CAB, bevel=0.01); box('cart_band', (0.305, 0.555, 0.07), (CX, TY, 0.75), M('cart_band', '#f08a3c', rough=0.5), CAB, bevel=0.004)
for k, (dx, dy, c, h) in enumerate([(-0.1, -0.15, '#d8443a', 0.12), (-0.03, -0.18, '#2f9e8f', 0.12), (0.06, -0.12, '#f2c14e', 0.12), (0.1, 0.1, '#5a3a22', 0.22), (-0.08, 0.1, '#e8f0ff', 0.20), (0.0, 0.16, '#d8443a', 0.12), (0.02, 0.0, '#ffffff', 0.09)]):
    cyl(f'can{k}', 0.028, 0.028, h, (CX + dx, TY + dy, 0.99 + h / 2), M(f'can{k}', c, rough=0.25, coat=0.4), CAB, seg=20, bevel=0.005)

# things people leave on seats and in the aisle
def on_seat(row, idx, z=0.51):
    return Vector((CX + [-1.43, -0.965, -0.5, 0.5, 0.965, 1.43][idx], row_y(row), z))


p = on_seat(22, 2); box('blanket', (0.36, 0.34, 0.07), p + Vector((0, 0.02, 0.035)), pattern('blanket', '#c0503e', '#f0c88a', 'checker', 22), CAB, bevel=0.03, seg=4, rot=(0, 0, 0.12)); box('pillow_w', (0.32, 0.12, 0.22), p + Vector((0.02, -0.12, 0.17)), M('pillow_w', '#f3efe6', rough=0.9), CAB, bevel=0.055, seg=5, rot=(-0.3, 0, 0.1))
p = on_seat(21, 2); box('bag', (0.30, 0.18, 0.26), p + Vector((0, -0.03, 0.14)), M('bag', '#6b8f3f', rough=0.8, bump=0.4, bscale=160), CAB, bevel=0.05, seg=4, rot=(0, 0, 0.2)); box('bag_flap', (0.31, 0.19, 0.09), p + Vector((0, -0.028, 0.235)), M('bag2', '#587a31', rough=0.8), CAB, bevel=0.03, rot=(0, 0, 0.2)); box('bag_buckle', (0.05, 0.02, 0.05), p + Vector((-0.02, 0.07, 0.19)), M('gold2', '#e4b24a', rough=0.3, metal=0.8), CAB, bevel=0.006, rot=(0, 0, 0.2))
p = on_seat(21, 1); box('paper1', (0.26, 0.34, 0.012), p + Vector((0, 0.04, 0.012)), M('newsprint', '#e9e4d4', rough=0.9), CAB, bevel=0.003, rot=(0, 0, 0.4))
for k in range(5):
    box(f'newsline{k}', (0.18 - 0.03 * (k % 2), 0.012, 0.002), p + Vector((-0.03 + k * 0.012 - 0.02, 0.12 - k * 0.045, 0.0195)), M('newsink', '#4a4452'), CAB, bevel=0, rot=(0, 0, 0.4))
p = on_seat(20, 2); box('laptop', (0.30, 0.21, 0.014), p + Vector((0, 0.02, 0.012)), M('laptop', '#a9b0bd', rough=0.3, metal=0.7), CAB, bevel=0.006, rot=(0, 0, -0.15)); sphere('headset', 0.05, p + Vector((0.08, 0.05, 0.05)), M('headset', '#d8443a', rough=0.4), CAB, seg=20)
p = on_seat(20, 1); sphere('teddy', 0.085, p + Vector((0, -0.06, 0.09)), M('teddy', '#b07a45', rough=0.95), CAB, seg=20); sphere('teddy_h', 0.065, p + Vector((0, -0.05, 0.22)), M('teddy', '#b07a45'), CAB, seg=20)
for d in (-1, 1):
    sphere(f'teddy_e{d}', 0.026, p + Vector((d * 0.05, -0.055, 0.275)), M('teddy', '#b07a45'), CAB, seg=14); sphere(f'teddy_i{d}', 0.008, p + Vector((d * 0.022, 0.012, 0.235)), dark, CAB, seg=10)
box('suitcase', (0.24, 0.40, 0.17), (CX + 0.43, row_y(20) + 0.42, 0.09), M('suitcase', '#d99a2b', rough=0.5), CAB, bevel=0.03, rot=(0, 0, 0.06)); cyl('cup_floor', 0.03, 0.024, 0.075, (CX - 0.30, row_y(21) + 0.30, 0.03), M('cup', '#f2efe8', rough=0.6), CAB, rot=(PI / 2, 0.5, 0), seg=18)

# ------------------------------------------------------------------ LAVATORY: warm tiles, used bathroom clutter
def recolor(name, col):      # base colour of a flat Principled material
    N_, _ = nodes(bpy.data.materials[name]); s_ = N_['Principled BSDF'].inputs['Base Color']
    for l_ in list(s_.links): bpy.data.materials[name].node_tree.links.remove(l_)
    s_.default_value = hexc(col)
recolor('door_plastic', '#2f7f86'); recolor('floor_rubber', '#4a4560')
box('door_upper', (0.50, 0.006, 0.64), (0, -0.518, 1.19), M('door_cream', '#d9b98a', rough=0.5, var=0.12, vscale=9, bump=0.2, bscale=120), LAV, bevel=0.004)
soap = M('soap', '#e98aa6', rough=0.35, coat=0.5)
cyl('soap_b', 0.032, 0.036, 0.13, (0.06, 0.46, 0.915), soap, LAV, seg=24, bevel=0.008); cyl('soap_n', 0.010, 0.010, 0.05, (0.06, 0.46, 1.0), steel, LAV, seg=14); cyl('soap_s', 0.008, 0.008, 0.05, (0.06, 0.44, 1.025), steel, LAV, seg=12, rot=(PI / 2, 0, 0)); box('soap_l', (0.045, 0.004, 0.05), (0.06, 0.424, 0.91), M('label_w', '#fff7ec', rough=0.6), LAV, bevel=0.002)
cyl('cupstack', 0.028, 0.036, 0.14, (0.17, 0.47, 0.92), M('cup', '#f2efe8'), LAV, seg=22); box('tissue', (0.13, 0.10, 0.07), (0.34, 0.45, 0.885), M('tissue', '#6fb7c9', rough=0.6), LAV, bevel=0.01, rot=(0, 0, 0.12)); sphere('tissue_p', 0.036, (0.34, 0.45, 0.945), bpy.data.materials['paper'], LAV, seg=12, scale=(1, 0.5, 1.1))
for k in range(7):
    s_ = sphere(f'drop{k}', 0.006 + rnd.random() * 0.006, (-0.30 + rnd.random() * 0.5, 0.14 + rnd.random() * 0.08, 0.853), M('water', '#d8f0ff', rough=0.05, coat=1), LAV, seg=10, scale=(1, 1, 0.35))
cyl('roll', 0.055, 0.055, 0.10, (0.462, -0.02, 0.78), bpy.data.materials['paper'], LAV, seg=28, rot=(0, PI / 2, 0)); cyl('roll_c', 0.018, 0.018, 0.102, (0.461, -0.02, 0.78), M('cardboard', '#a9794a', rough=0.9), LAV, seg=18, rot=(0, PI / 2, 0)); box('roll_t', (0.09, 0.004, 0.16), (0.462, -0.074, 0.70), bpy.data.materials['paper'], LAV, bevel=0)
box('scrap', (0.10, 0.08, 0.01), (-0.2, -0.12, 0.01), bpy.data.materials['paper'], LAV, bevel=0.003, rot=(0.1, 0.05, 0.7)); sphere('scrap2', 0.032, (0.02, -0.28, 0.03), bpy.data.materials['paper'], LAV, seg=10)
# paper towels: creased, folded sheets instead of smooth balls
cre = bpy.data.textures.new('crease', 'VORONOI'); cre.noise_scale = 0.045; cre.distance_metric = 'DISTANCE'
for o in list(O):
    if o.name.startswith('towel') and o.name[5:].isdigit():
        t = bmesh.new(); bmesh.ops.create_icosphere(t, subdivisions=4, radius=0.050 + rnd.random() * 0.018)
        for v_ in t.verts: v_.co = Vector((v_.co.x * rnd.uniform(.97, 1.03), v_.co.y, v_.co.z * 0.82))
        o.data = bpy.data.meshes.new(o.name + '_c'); t.to_mesh(o.data); t.free(); o.data.materials.append(bpy.data.materials['paper']); o.modifiers.clear(); o.scale = (1, 1, 1); o.location = (0.2 + (o.location.x - 0.2) * 0.72, 0.33 + (o.location.y - 0.33) * 0.55, max(o.location.z, 0.30)); o.rotation_euler = [rnd.random() * 6 for _ in range(3)]
        d_ = o.modifiers.new('crease', 'DISPLACE'); d_.texture = cre; d_.strength = 0.055; d_.mid_level = 0.45; d_.texture_coords = 'GLOBAL'; e_ = o.modifiers.new('fold', 'DECIMATE'); e_.ratio = 0.16
        for p_ in o.data.polygons: p_.use_smooth = False
box('kick', (1.0, 0.012, 0.09), (0, 0.105, 0.045), M('kick', '#3a3d4a', rough=0.5), LAV, bevel=0.003)
for z in (0.10, 1.045):            # wainscot rails along the side walls
    for s in (-1, 1):
        box(f'rail{s}_{z}', (0.014, 1.08, 0.03), (s * 0.492, 0, z), M('lav_rail', '#b98b56', rough=0.4), LAV, bevel=0.005)
# the hook: door panel frame, screws, a fingerprint-worn ashtray label and a hinge plate, all beside the ashtray
trim = M('door_trim2', '#c8b79c', rough=0.45)
for nm, sz, lc in [('pt', (0.52, 0.008, 0.02), (0, -0.517, 1.52)), ('pb', (0.52, 0.008, 0.02), (0, -0.517, 0.86)), ('pl', (0.02, 0.008, 0.68), (-0.26, -0.517, 1.19)), ('pr', (0.02, 0.008, 0.68), (0.26, -0.517, 1.19))]:
    box('door_' + nm, sz, lc, trim, LAV, bevel=0.004)
for k, (x, z) in enumerate([(-0.185, 1.162), (-0.055, 1.162), (-0.185, 1.078), (-0.055, 1.078), (-0.245, 1.505), (0.245, 1.505), (-0.245, 0.875), (0.245, 0.875)]):
    y = -0.481 if k < 4 else -0.511
    cyl(f'door_screw{k}', 0.0052, 0.0052, 0.004, (x, y, z), bpy.data.materials['steel_dark'], LAV, seg=14, rot=(PI / 2, 0, 0))
box('door_label', (0.15, 0.003, 0.034), (-0.12, -0.5165, 1.035), M('label_k', '#262a38', rough=0.4), LAV, bevel=0.003); text('door_label_t', 'ASHTRAY', 0.022, (-0.12, -0.5135, 1.035), (PI / 2, 0, PI), M('label_w', '#fff7ec'), LAV)
box('door_hook', (0.001, 0.001, 0.001), (0.12, -0.50, 1.44), steel, LAV, bevel=0.01)
box('door_coat', (0.001, 0.001, 0.001), (0.12, -0.485, 1.21), pattern('coat', '#3d6b8e', '#4f86ad', 'twill', 30), LAV, bevel=0.024, seg=4)

# the galley corridor outside the bathroom door (seen when the crew arrives) and a floor under the cutaway shots
COR = coll('CORRIDOR', LAV); cw = M('cor_wall', '#c9a878', rough=0.5, var=0.12, panels=(0.55, 0.9, '#7a5f45'))
box('cor_floor', (7, 7, 0.06), (0, 0, -0.045), pattern('cor_carpet', '#33406e', '#3f5190', 'checker', 9), COR, bevel=0)
box('cor_back', (0.06, 3.0, 2.5), (1.35, -2.06, 1.25), cw, COR, bevel=0); box('cor_ceil', (3.2, 3.0, 0.05), (0.2, -2.06, 2.28), M('cor_ceil', '#e8dcc6', rough=0.6), COR, bevel=0)
for k in range(6):
    cyl(f'cor_curt{k}', 0.05, 0.06, 1.95, (1.22, -0.72 - k * 0.075, 1.05), bpy.data.materials['curtain'], COR, seg=14)
for r_ in range(3):
    for c_ in range(3):
        box(f'cor_box{r_}{c_}', (0.06, 0.24, 0.30), (1.30, -1.36 - c_ * 0.26, 0.62 + r_ * 0.33), bpy.data.materials['galley_box'], COR, bevel=0.012); box(f'cor_lat{r_}{c_}', (0.02, 0.10, 0.02), (1.262, -1.36 - c_ * 0.26, 0.69 + r_ * 0.33), bpy.data.materials['latch_red'], COR, bevel=0.004)
box('cor_strip', (1.6, 0.05, 0.02), (0.3, -1.1, 2.245), emit_mat('cor_strip', '#ffdca6', 9), COR, bevel=0)
area_light('cor_light', (0.3, -1.0, 2.2), (0, 0, 0), 1.2, 26, '#ffd29a', COR, size_y=0.4)

# ------------------------------------------------------------------ MEETING ROOM: blinds with sun stripes, papers, mugs, pinned wall
for k in range(15):
    box(f'slat{k}', (4.2, 0.07, 0.008), (MX, 2.90, 0.80 + k * 0.115), M('slat', '#e8dcc6', rough=0.6), MEET, bevel=0.002, rot=(math.radians(32), 0, 0))
for k, (x, y, r, c) in enumerate([(-1.1, 0.1, 0.2, '#ffffff'), (-0.95, 0.65, -0.3, '#fff3d0'), (0.55, 0.15, 0.1, '#ffffff'), (0.9, 0.7, -0.4, '#d8ecff'), (0.7, 0.62, 0.3, '#ffffff'), (1.2, 0.2, 0.0, '#ffe0d8')]):
    box(f'sheet{k}', (0.21, 0.297, 0.004), (MX + x, y, 0.794 + k * 0.0006), M(f'sheet{c}', c, rough=0.9), MEET, bevel=0, rot=(0, 0, r))
for k, (x, y, c) in enumerate([(-0.75, 0.75, '#d8443a'), (0.35, 0.72, '#2f9e8f'), (1.35, 0.55, '#f2c14e')]):
    cyl(f'mug{k}', 0.042, 0.038, 0.095, (MX + x, y, 0.84), M(f'mug{k}', c, rough=0.3, coat=0.5), MEET, seg=26, bevel=0.005); cyl(f'coffee{k}', 0.036, 0.036, 0.004, (MX + x, y, 0.886), M('coffee', '#3a1d10', rough=0.15), MEET, seg=26)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.026, minor_radius=0.007, location=(MX + x + 0.052, y, 0.84), rotation=(PI / 2, 0, 0)); t = bpy.context.object; t.name = f'mugh{k}'; t.data.materials.append(bpy.data.materials[f'mug{k}'])
    for c_ in t.users_collection: c_.objects.unlink(t)
    MEET.objects.link(t)
for k in range(9):
    x, z = -3.0 + (k % 3) * 0.42 if k < 6 else 2.6 + (k % 3) * 0.3, 1.2 + (k // 3 % 2) * 0.5
    box(f'pin{k}', (0.30, 0.008, 0.38), (MX + x, 2.975, z), M(f'pin{k}', ['#fff3d0', '#d8ecff', '#ffd9cc'][k % 3], rough=0.9), MEET, bevel=0.002, rot=(0, rnd.uniform(-0.06, 0.06), 0))
drop('plant')                      # a real plant instead of a green ball
for k in range(26):
    a, t_ = k * 2.4, 0.25 + (k % 5) * 0.13
    sphere(f'leaf{k}', 0.19, (MX + 3.0 + math.cos(a) * 0.23, 2.5 + math.sin(a) * 0.23, 0.55 + (k / 26) * 0.75), M('leaf_a' if k % 3 else 'leaf_b', '#3f8f4e' if k % 3 else '#6fb35a', rough=0.5), MEET, scale=(1.25, 0.42, 0.10), seg=16).rotation_euler = (0, -t_ - 0.3, a)
wood2 = M('shelf_wood', '#8a5a36', rough=0.45, var=0.2, vscale=4)     # shelves of binders on the wall behind Dot
for z in (0.55, 1.0, 1.45, 1.9):
    box(f'shelf{z}', (0.26, 2.5, 0.035), (MX + 3.34, 0.9, z), wood2, MEET, bevel=0.005)
    y = -0.28
    while y < 2.05:
        w_, h_ = rnd.uniform(0.035, 0.085), rnd.uniform(0.24, 0.36)
        if rnd.random() < 0.86:
            c_ = rnd.choice(['#c0503e', '#2f7f86', '#d99a2b', '#3f5fa8', '#e9e0cc', '#6b8f3f', '#7a4a8e']); box(f'binder{z}_{y:.2f}', (0.19, w_, h_), (MX + 3.32, y, z + 0.018 + h_ / 2), M('bk' + c_, c_, rough=0.6), MEET, bevel=0.006); box(f'blabel{z}_{y:.2f}', (0.004, w_ * 0.6, 0.06), (MX + 3.223, y, z + h_ * 0.62), M('label_w', '#fff7ec'), MEET, bevel=0)
        y += w_ + 0.006
for y in (-0.36, 2.16):
    box(f'shelfside{y}', (0.28, 0.035, 1.75), (MX + 3.34, y, 1.2), wood2, MEET, bevel=0.005)
cyl('lamp_cord', 0.006, 0.006, 0.7, (MX, 0.4, 2.65), dark, MEET, seg=8); cyl('lamp_shade', 0.30, 0.09, 0.20, (MX, 0.4, 2.24), M('lampshade', '#2f9e8f', rough=0.4), MEET, seg=36); sphere('lamp_bulb', 0.055, (MX, 0.4, 2.14), emit_mat('bulb', '#ffe2a8', 26), MEET, seg=18)
point_light('lamp_pt', (MX, 0.4, 2.06), 60, '#ffd08a', 0.08, MEET)

# ------------------------------------------------------------------ SKY: sculpted cumulus, sun disc, moon, stars
drop('cloud_sea', 'puff*')
cloudm = M('cumulus', '#ffffff', rough=1.0, spec=0.0); N, L = nodes(cloudm); b = N['Principled BSDF']
geo, sep, mr, rp = N.new('ShaderNodeNewGeometry'), N.new('ShaderNodeSeparateXYZ'), N.new('ShaderNodeMapRange'), N.new('ShaderNodeValToRGB')
L.new(geo.outputs['Normal'], sep.inputs[0]); mr.inputs['From Min'].default_value = -0.6; mr.inputs['From Max'].default_value = 0.8; L.new(sep.outputs['Z'], mr.inputs['Value']); L.new(mr.outputs[0], rp.inputs['Fac'])
rp.color_ramp.elements[0].color = hexc('#9d95d6'); rp.color_ramp.elements[1].color = hexc('#ffffff'); L.new(rp.outputs['Color'], b.inputs['Base Color'])
eg = N.new('ShaderNodeMix'); eg.name = 'GLOW'; eg.data_type = 'RGBA'; eg.blend_type = 'MULTIPLY'; eg.inputs[0].default_value = 1; eg.inputs[7].default_value = (1, 1, 1, 1); L.new(rp.outputs['Color'], eg.inputs[6]); L.new(eg.outputs[2], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 0.28
dt = bpy.data.textures.new('cloud_disp', 'CLOUDS'); dt.noise_scale = 2.2; dt.noise_depth = 3
CLOUDS = coll('CLOUDS', SKY); protos = []
for v in range(6):
    cb = bmesh.new()
    for k in range(15):
        a, d = rnd.random() * 6.28, rnd.random() ** 0.7 * 7.5; r = (3.6 - d * 0.26) * (0.75 + rnd.random() * 0.5)
        t = bmesh.new(); bmesh.ops.create_icosphere(t, subdivisions=4, radius=max(1.1, r)); bmesh.ops.scale(t, vec=(1.15, 1.0, 0.86), verts=t.verts); bmesh.ops.translate(t, vec=(math.cos(a) * d * 1.5, math.sin(a) * d, r * 0.55 + rnd.random() * 1.6 * (1 - d / 8)), verts=t.verts)
        me = bpy.data.meshes.new('_c'); t.to_mesh(me); t.free(); cb.from_mesh(me); bpy.data.meshes.remove(me)
    me = bpy.data.meshes.new(f'cumulus{v}'); cb.to_mesh(me); cb.free(); me.materials.append(cloudm)
    ob = bpy.data.objects.new('tmp', me); scene.collection.objects.link(ob); rm = ob.modifiers.new('r', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 0.30; dm = ob.modifiers.new('d', 'DISPLACE'); dm.texture = dt; dm.strength = 1.1; dm.mid_level = 0.45; sm = ob.modifiers.new('s', 'SMOOTH'); sm.iterations = 2
    bpy.context.view_layer.update(); em_ = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); em_.name = f'cumulus_f{v}'
    for f in em_.polygons: f.use_smooth = True
    bpy.data.objects.remove(ob); protos.append(em_)
root = bpy.data.objects.new('cloud_root', None); CLOUDS.objects.link(root)
def cloud(x, y, z, s, flat=0.8):
    o = bpy.data.objects.new('cloud', rnd.choice(protos)); o.location = (SX + x, y, z); o.scale = (s, s, s * flat); o.rotation_euler = (0, 0, rnd.random() * 6.28); o.parent = root; CLOUDS.objects.link(o)
for ix in range(-9, 10):           # a rolling cloud floor to the horizon
    for iy in range(-11, 12):
        cloud(ix * 34 + rnd.uniform(-13, 13), iy * 34 + rnd.uniform(-13, 13), -44 + rnd.uniform(-7, 5), rnd.uniform(1.9, 3.3), rnd.uniform(0.55, 0.95))
for ang in range(0, 360, 9):       # towers on the skyline
    d = rnd.uniform(330, 420); cloud(math.cos(math.radians(ang)) * d, math.sin(math.radians(ang)) * d, -46, rnd.uniform(5, 9), rnd.uniform(0.7, 1.35))
for k in range(7):                 # near wisps sliding past the wing
    cloud(rnd.choice([-1, 1]) * rnd.uniform(26, 60), rnd.uniform(-60, 60), rnd.uniform(-17, -9), rnd.uniform(0.7, 1.2), 0.5)
exec(open(os.path.join(HERE, 'plane.py'), encoding='utf-8').read())
moon_m = emit_mat('moon', '#f3f1ff', 3.2); mo = sphere('moon', 26, (SX + 120, -520, 175), moon_m, SKY, seg=40)
N, L = nodes(moon_m); vz = N.new('ShaderNodeTexVoronoi'); vz.inputs['Scale'].default_value = 0.09; tc = N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'], vz.inputs['Vector']); rr = N.new('ShaderNodeValToRGB'); rr.color_ramp.elements[0].color = hexc('#b9b6dc'); rr.color_ramp.elements[1].color = hexc('#fffef6'); rr.color_ramp.elements[1].position = 0.45; L.new(vz.outputs['Distance'], rr.inputs['Fac']); L.new(rr.outputs['Color'], N['Emission'].inputs['Color'])

# world seen by the camera: day, night (stars) and storm skies, blended by three animated values
w = scene.world; N, L = nodes(w); N.clear(); out = N.new('ShaderNodeOutputWorld')
tc, sep = N.new('ShaderNodeTexCoord'), N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], sep.inputs[0])
def ramp(stops):
    r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position, e[0].color = stops[0][0], hexc(stops[0][1]); e[1].position, e[1].color = stops[-1][0], hexc(stops[-1][1])
    for pos, c in stops[1:-1]:
        e.new(pos).color = hexc(c)
    m_ = N.new('ShaderNodeMapRange'); m_.inputs['From Min'].default_value = -0.12; m_.inputs['From Max'].default_value = 0.62; L.new(sep.outputs['Z'], m_.inputs['Value']); L.new(m_.outputs[0], r.inputs['Fac']); return r
day = ramp([(0, '#ffd9a0'), (0.16, '#ffe9c4'), (0.30, '#a8d6f5'), (0.6, '#4d9be6'), (1, '#1f5fc0')]); ngt = ramp([(0, '#5a4f9a'), (0.17, '#3c3f86'), (0.45, '#1a2050'), (1, '#090c26')]); stm = ramp([(0, '#6d6a86'), (0.2, '#4b4d6c'), (0.6, '#2c2e48'), (1, '#191a2e')])
cmp_ = N.new('ShaderNodeMapping'); cmp_.inputs['Scale'].default_value = (1.2, 5.0, 9.0); cmp_.inputs['Rotation'].default_value = (0, 0, 0.5); L.new(tc.outputs['Generated'], cmp_.inputs['Vector'])
ci = N.new('ShaderNodeTexNoise'); ci.inputs['Scale'].default_value = 1.6; ci.inputs['Detail'].default_value = 9; ci.inputs['Distortion'].default_value = 0.7; L.new(cmp_.outputs[0], ci.inputs['Vector'])
cr = N.new('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = 0.50; cr.inputs['From Max'].default_value = 0.78; cr.inputs['To Max'].default_value = 0.62; L.new(ci.outputs['Fac'], cr.inputs['Value'])
dayc = N.new('ShaderNodeMix'); dayc.data_type = 'RGBA'; dayc.inputs[7].default_value = hexc('#fff3e6'); L.new(cr.outputs[0], dayc.inputs[0]); L.new(day.outputs[0], dayc.inputs[6])
st = N.new('ShaderNodeTexVoronoi'); st.inputs['Scale'].default_value = 95; L.new(tc.outputs['Generated'], st.inputs['Vector']); sr = N.new('ShaderNodeMapRange'); sr.inputs['From Min'].default_value = 0.075; sr.inputs['From Max'].default_value = 0.02; sr.inputs['To Max'].default_value = 1.6; L.new(st.outputs['Distance'], sr.inputs['Value'])
stars = N.new('ShaderNodeMix'); stars.data_type = 'RGBA'; stars.blend_type = 'ADD'; stars.inputs[0].default_value = 1; L.new(ngt.outputs[0], stars.inputs[6]); L.new(sr.outputs[0], stars.inputs[7])
def fac(name):
    v = N.new('ShaderNodeValue'); v.name = name; v.outputs[0].default_value = 0; return v
m1 = N.new('ShaderNodeMix'); m1.data_type = 'RGBA'; L.new(fac('NIGHT').outputs[0], m1.inputs[0]); L.new(dayc.outputs[2], m1.inputs[6]); L.new(stars.outputs[2], m1.inputs[7])
m2 = N.new('ShaderNodeMix'); m2.data_type = 'RGBA'; L.new(fac('STORM').outputs[0], m2.inputs[0]); L.new(m1.outputs[2], m2.inputs[6]); L.new(stm.outputs[0], m2.inputs[7])
cam, amb = N.new('ShaderNodeBackground'), N.new('ShaderNodeBackground'); L.new(m2.outputs[2], cam.inputs[0]); L.new(m2.outputs[2], amb.inputs[0]); L.new(fac('AMBIENT').outputs[0], amb.inputs[1])
lp, mx = N.new('ShaderNodeLightPath'), N.new('ShaderNodeMixShader'); L.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); L.new(amb.outputs[0], mx.inputs[1]); L.new(cam.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])

# ------------------------------------------------------------------ painted surfaces and ink outlines
bpy.data.materials['sign_white'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 2.2
NOPAINT = ('steel', 'steel_dark', 'mirror', 'black_gloss', 'cumulus', 'water', 'blueprint', 'livery', 'livery2', 'fin_art', 'stratus', 'leading_edge', 'fan_ti', 'hot_steel')
for m in bpy.data.materials:
    if m.use_nodes and m.name not in NOPAINT and not m.name.startswith('nosmoke') and not m.name.startswith('belt'):
        paint(m)
inkm = bpy.data.materials.new('INK'); inkm.use_nodes = True; N, L = nodes(inkm); N.remove(N['Principled BSDF'])
g_, t_, e_, x_ = N.new('ShaderNodeNewGeometry'), N.new('ShaderNodeBsdfTransparent'), N.new('ShaderNodeEmission'), N.new('ShaderNodeMixShader'); e_.inputs[0].default_value = hexc('#1f1420'); e_.inputs[1].default_value = 1
L.new(g_.outputs['Backfacing'], x_.inputs[0]); L.new(t_.outputs[0], x_.inputs[1]); L.new(e_.outputs[0], x_.inputs[2]); L.new(x_.outputs[0], N['Material Output'].inputs['Surface'])
SKIP = ('lav_room', 'meet_room', 'fuselage_in', 'cabin_floor', 'mirror', 'window', 'uplight', 'cove', 'cloud', 'moon', 'nav_', 'beacon', 'taillight', 'stratus', 'fan', 'gap', 'nacline', 'track', 'antenna', 'nacband', 'duct', 'core', 'rear_wall', 'newsline', 'fire_vol', 'smoke_vol', 'spray_vol', 'path', 'towel', 'drop', 'mood', 'lav_ceiling', 'sheet', 'blade', 'nosmoke', 'smoke_led', 'psu_', 'row23', 'seat_track', 'flap', 'partition')
thick = {'LAV': 0.0022, 'CABIN': 0.0042, 'MEETING': 0.0045, 'SKY': 0.028}
def outline(o, th):
    h = o.copy(); h.name = 'ink_' + o.name; h.data = o.data.copy() if len(o.data.materials) == 0 else o.data
    for c_ in o.users_collection: c_.objects.link(h)
    for s_ in h.material_slots:
        s_.link = 'OBJECT'; s_.material = inkm
    d = h.modifiers.new('ink', 'DISPLACE'); d.strength = th; d.mid_level = 0
    for a_ in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter', 'visible_shadow'): setattr(h, a_, False)
n = 0
for top in (LAV, CAB, MEET, SKY):
    for o in list(top.all_objects):
        if o.type == 'MESH' and not o.name.startswith(SKIP) and o.data.materials and len(o.data.polygons) > 1:
            outline(o, thick[top.name]); n += 1
print('ink outlines', n)

# ------------------------------------------------------------------ Cycles
r = scene.render; r.engine = 'CYCLES'; c = scene.cycles; c.device = 'CPU'; c.samples = 40; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
c.max_bounces = 6; c.volume_bounces = 4; c.diffuse_bounces = 3; c.glossy_bounces = 3; c.transparent_max_bounces = 24; c.sample_clamp_indirect = 4; c.caustics_reflective = c.caustics_refractive = False; c.use_light_tree = True; c.blur_glossy = 1.0
r.use_persistent_data = True; r.use_motion_blur = False
scene.view_settings.look = 'None'
try:
    scene.view_settings.view_transform = 'Khronos PBR Neutral'
except Exception:
    scene.view_settings.view_transform = 'Standard'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'sets_dressed.blend'))
print('saved sets_dressed.blend', len(bpy.data.objects), scene.view_settings.view_transform)
