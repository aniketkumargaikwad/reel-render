"""Small helpers for building sets from primitives in Blender 5.3 (bpy + bmesh).
Every mesh is built at real size (object scale stays 1), so procedural textures read in metres."""
import math
import os
import random

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
FONT_PATH = os.path.join(ROOT, 'coded-short', 'assets', 'fonts', 'Poppins-ExtraBold.ttf')
R = random.Random(7)


def hexc(h, a=1.0):
    h = h.lstrip('#')
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (*lin, a)


def coll(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in (parent or bpy.context.scene.collection).children:
        (parent or bpy.context.scene.collection).children.link(c)
    return c


_mats = {}


def M(name, base, rough=0.5, metal=0.0, emission=None, es=0.0, var=0.0, vscale=6.0, bump=0.0, bscale=60.0,
      panels=None, cull=False, coat=0.0, alpha=1.0, spec=0.5):
    """Principled material. var = colour variation from noise, bump = micro bump strength,
    panels = (panel_w, panel_h, seam_colour) for plastic wall panelling."""
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt, N, L = m.node_tree, m.node_tree.nodes, m.node_tree.links
    b = N['Principled BSDF']
    b.inputs['Base Color'].default_value = hexc(base)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if 'Specular IOR Level' in b.inputs:
        b.inputs['Specular IOR Level'].default_value = spec
    if coat and 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = coat
    if emission:
        b.inputs['Emission Color'].default_value = hexc(emission)
        b.inputs['Emission Strength'].default_value = es
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
    tc = N.new('ShaderNodeTexCoord')
    color_out = None
    if var > 0:
        nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = vscale; nz.inputs['Detail'].default_value = 6
        L.new(tc.outputs['Object'], nz.inputs['Vector'])
        ramp = N.new('ShaderNodeValToRGB')
        c0, c1 = hexc(base), hexc(base)
        ramp.color_ramp.elements[0].color = tuple(x * (1 - var) for x in c0[:3]) + (1,)
        ramp.color_ramp.elements[1].color = tuple(min(1, x * (1 + var * 0.6)) for x in c1[:3]) + (1,)
        L.new(nz.outputs['Fac'], ramp.inputs['Fac'])
        color_out = ramp.outputs['Color']
    height = None
    if panels:
        pw, ph, seam = panels
        br = N.new('ShaderNodeTexBrick')
        br.offset = 0.0
        br.inputs['Color1'].default_value = hexc(base); br.inputs['Color2'].default_value = hexc(base)
        br.inputs['Mortar'].default_value = hexc(seam)
        br.inputs['Scale'].default_value = 1.0
        br.inputs['Mortar Size'].default_value = 0.004
        br.inputs['Brick Width'].default_value = pw
        br.inputs['Row Height'].default_value = ph
        L.new(tc.outputs['Object'], br.inputs['Vector'])
        if color_out is not None:
            mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
            mix.inputs[0].default_value = 1.0
            L.new(color_out, mix.inputs[6]); L.new(br.outputs['Color'], mix.inputs[7])
            color_out = mix.outputs[2]
        else:
            color_out = br.outputs['Color']
        height = br.outputs['Fac']
    if color_out is not None:
        L.new(color_out, b.inputs['Base Color'])
    if bump > 0 or height is not None:
        bn = N.new('ShaderNodeBump'); bn.inputs['Strength'].default_value = max(bump, 0.25) if height is not None else bump
        bn.inputs['Distance'].default_value = 0.002 if height is not None else 0.001
        if height is not None:
            bn.invert = True
            L.new(height, bn.inputs['Height'])
        else:
            nz2 = N.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = bscale; nz2.inputs['Detail'].default_value = 8
            L.new(tc.outputs['Object'], nz2.inputs['Vector']); L.new(nz2.outputs['Fac'], bn.inputs['Height'])
        L.new(bn.outputs['Normal'], b.inputs['Normal'])
    m.use_backface_culling = cull
    m.diffuse_color = hexc(base)
    _mats[name] = m
    return m


def emit_mat(name, color, strength=5.0):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N = m.node_tree.nodes
    N.remove(N['Principled BSDF'])
    e = N.new('ShaderNodeEmission'); e.inputs['Color'].default_value = hexc(color); e.inputs['Strength'].default_value = strength
    m.node_tree.links.new(e.outputs[0], N['Material Output'].inputs['Surface'])
    _mats[name] = m
    return m


def image_mat(name, path, emission=0.0, alpha=True, rough=0.6):
    """Material with an image texture (sprites, signs). emission>0 makes it self-lit (flat 2D look)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N['Principled BSDF']
    tex = N.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(path, check_existing=True)
    tex.interpolation = 'Cubic'
    L.new(tex.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    if emission > 0:
        L.new(tex.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emission
    if alpha:
        L.new(tex.outputs['Alpha'], b.inputs['Alpha'])
        m.surface_render_method = 'DITHERED'
    return m, tex


def _finish(name, bm, mat, c, loc, rot, bevel, seg, smooth):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler = rot
    if isinstance(mat, (list, tuple)):
        for mm in mat:
            me.materials.append(mm)
    elif mat:
        me.materials.append(mat)
    c.objects.link(ob)
    if bevel > 0:
        md = ob.modifiers.new('bevel', 'BEVEL')
        md.width = bevel; md.segments = seg; md.limit_method = 'ANGLE'; md.harden_normals = True
        for p in me.polygons:
            p.use_smooth = True
    elif smooth:
        for p in me.polygons:
            p.use_smooth = True
    return ob


def box(name, size, loc, mat, c, bevel=0.004, seg=3, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    return _finish(name, bm, mat, c, loc, rot, bevel, seg, False)


def cyl(name, r1, r2, depth, loc, mat, c, seg=40, rot=(0, 0, 0), bevel=0.0, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=depth)
    ob = _finish(name, bm, mat, c, loc, rot, bevel, 2, smooth)
    if smooth and bevel == 0:
        md = ob.modifiers.new('smooth', 'NODES') if False else None
    return ob


def sphere(name, r, loc, mat, c, scale=(1, 1, 1), seg=32):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    bmesh.ops.scale(bm, vec=Vector(scale), verts=bm.verts)
    return _finish(name, bm, mat, c, loc, (0, 0, 0), 0, 2, True)


def plane(name, w, h, loc, rot, mat, c):
    bm = bmesh.new()
    bm.loops.layers.uv.new('UVMap')
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5, calc_uvs=True)
    bmesh.ops.scale(bm, vec=Vector((w, h, 1)), verts=bm.verts)
    return _finish(name, bm, mat, c, loc, rot, 0, 1, False)


def room(name, x0, x1, y0, y1, z0, z1, mats, c):
    """Inward-facing box (dollhouse): with backface culling the near wall vanishes for outside cameras.
    mats = dict(floor, ceil, wall) -> faces get material by normal."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector((x1 - x0, y1 - y0, z1 - z0)), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)), verts=bm.verts)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.normal_update()
    order = [mats['wall'], mats['floor'], mats['ceil']]
    for f in bm.faces:
        n = f.normal
        f.material_index = 1 if n.z > 0.5 else 2 if n.z < -0.5 else 0
    return _finish(name, bm, order, c, (0, 0, 0), (0, 0, 0), 0, 1, False)


def text(name, body, size, loc, rot, mat, c, extrude=0.0015, align='CENTER', bold=True):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    cu.align_y = 'CENTER'
    if os.path.exists(FONT_PATH):
        cu.font = bpy.data.fonts.load(FONT_PATH, check_existing=True)
    ob = bpy.data.objects.new(name, cu)
    ob.location = loc
    ob.rotation_euler = rot
    cu.materials.append(mat)
    c.objects.link(ob)
    return ob


def area_light(name, loc, rot, size, energy, color='#ffffff', c=None, size_y=None, spread=180, shadow=True):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.color = hexc(color)[:3]
    ld.shape = 'RECTANGLE'
    ld.size = size
    ld.size_y = size_y or size
    ld.spread = math.radians(spread)
    ld.use_shadow = shadow
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    ob.rotation_euler = rot
    (c or bpy.context.scene.collection).objects.link(ob)
    return ob


def point_light(name, loc, energy, color='#ffffff', radius=0.05, c=None):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy = energy
    ld.color = hexc(color)[:3]
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    (c or bpy.context.scene.collection).objects.link(ob)
    return ob


def volume_mat(name, color, density=1.0, noise_scale=3.0, emission=None, es=0.0, contrast=0.6, animate_w=0.0, falloff=True):
    """Principled Volume shaped by noise (smoke, flames, extinguisher spray, clouds)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N['Principled BSDF'])
    v = N.new('ShaderNodeVolumePrincipled')
    v.inputs['Color'].default_value = hexc(color)
    nz = N.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'
    nz.inputs['Scale'].default_value = noise_scale; nz.inputs['Detail'].default_value = 4
    tc = N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'], nz.inputs['Vector'])
    # radial falloff so the volume fades before the box edges
    grad = N.new('ShaderNodeTexGradient'); grad.gradient_type = 'SPHERICAL'
    L.new(tc.outputs['Generated'], grad.inputs['Vector']) if False else L.new(tc.outputs['Object'], grad.inputs['Vector'])
    mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
    ramp = N.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = contrast; ramp.color_ramp.elements[1].position = min(0.99, contrast + 0.25)
    L.new(nz.outputs['Fac'], mul.inputs[0])
    if falloff:
        L.new(grad.outputs['Fac'], mul.inputs[1])
    else:
        mul.inputs[1].default_value = 1.0
    L.new(mul.outputs[0], ramp.inputs['Fac'])
    dens = N.new('ShaderNodeMath'); dens.operation = 'MULTIPLY'; dens.inputs[1].default_value = density
    L.new(ramp.outputs['Color'], dens.inputs[0])
    L.new(dens.outputs[0], v.inputs['Density'])
    if emission:
        v.inputs['Emission Color'].default_value = hexc(emission)
        es_m = N.new('ShaderNodeMath'); es_m.operation = 'MULTIPLY'; es_m.inputs[1].default_value = es
        L.new(ramp.outputs['Color'], es_m.inputs[0]); L.new(es_m.outputs[0], v.inputs['Emission Strength'])
    L.new(v.outputs[0], N['Material Output'].inputs['Volume'])
    m['noise_node'] = nz.name
    return m


def camera(name, loc, look_at, lens=24.0, fstop=2.8, focus=None, c=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_width = 36
    cd.clip_start = 0.02
    cd.clip_end = 2000
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = fstop
    ob = bpy.data.objects.new(name, cd)
    ob.location = loc
    aim(ob, look_at)
    cd.dof.focus_distance = focus or (Vector(look_at) - Vector(loc)).length
    (c or bpy.context.scene.collection).objects.link(ob)
    return ob


def aim(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
