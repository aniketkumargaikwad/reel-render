# Executed inside dress.py: a lofted airliner with painted skin, and sculpted cumulus with haze.
import numpy as np
drop('fuselage', 'nose', 'tailcone', 'wing-1', 'wing1', 'hstab*', 'engine*', 'intake*', 'pylon*', 'fin', 'pwin*', 'cockpit')
TEX = os.path.join(HERE, 'tex')


def mesh(name, verts, faces, mats, uvs=None, smooth=True, idx=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    if uvs:
        lay = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            for li, vi in zip(poly.loop_indices, poly.vertices): lay.data[li].uv = uvs[vi]
    for m_ in (mats if isinstance(mats, (list, tuple)) else [mats]): me.materials.append(m_)
    for k_, poly in enumerate(me.polygons):
        poly.use_smooth = smooth
        if idx: poly.material_index = idx[k_]
    o = bpy.data.objects.new(name, me); SKY.objects.link(o); return o


def img(name, data=False):
    i = bpy.data.images.load(os.path.join(TEX, name), check_existing=True)
    if data: i.colorspace_settings.name = 'Non-Color'
    return i


# ---- fuselage: one continuous skin from radome to tail cone
Ya, Yb, SEG = -23.0, 19.0, 96
def section(y):
    if y > 11.5:                                   # nose: blunt radome, drooped centre line, sloped windshield
        u = (y - 11.5) / 7.5; r_ = 1.95 * max(0.0, 1 - u ** 2.35) ** 0.62; zc = -0.62 * u ** 2.2; return r_, r_ * (1 - 0.10 * u * u), zc
    if y < -9.5:                                   # tail: top stays level, belly sweeps up
        u = (-9.5 - y) / 13.5; s_ = u * u * (3 - 2 * u); top, bot = 1.95 - 0.55 * s_, -1.95 + 2.95 * s_; return max(0.16, 1.95 * (1 - u ** 1.75 * 0.93)), max(0.16, (top - bot) / 2), (top + bot) / 2
    return 1.95, 1.95, 0.0
ys = list(np.linspace(Ya, -9.5, 34)) + list(np.linspace(-9.0, 11.0, 40)) + [11.5 + 7.5 * math.sin(k / 40 * PI / 2) for k in range(41)]
V, UVs, Fc = [], [], []
for y in ys:
    rx, rz, zc = section(y)
    for k in range(SEG + 1):
        th = -PI + 2 * PI * k / SEG; V.append((SX + max(rx, 0.002) * math.sin(th), y, zc + max(rz, 0.002) * math.cos(th))); UVs.append(((y - Ya) / (Yb - Ya), k / SEG))
n_ = SEG + 1
for j in range(len(ys) - 1):
    for k in range(SEG): a = j * n_ + k; Fc.append((a, a + n_, a + n_ + 1, a + 1))
skin = bpy.data.materials.new('livery2'); skin.use_nodes = True; N, L = nodes(skin); b = N['Principled BSDF']
def imnode(name, data=False):
    t = N.new('ShaderNodeTexImage'); t.image = img(name, data); return t
tc_, tr_, tg_ = imnode('livery.png'), imnode('livery_rough.png', True), imnode('livery_glow.png', True)
L.new(tc_.outputs[0], b.inputs['Base Color']); L.new(tr_.outputs[0], b.inputs['Roughness'])
b.inputs['Coat Weight'].default_value = 0.35; b.inputs['Coat Roughness'].default_value = 0.12
bw = N.new('ShaderNodeRGBToBW'); L.new(tc_.outputs[0], bw.inputs[0]); bp_ = N.new('ShaderNodeBump'); bp_.inputs['Strength'].default_value = 0.22; bp_.inputs['Distance'].default_value = 0.02; L.new(bw.outputs[0], bp_.inputs['Height']); L.new(bp_.outputs[0], b.inputs['Normal'])
gm = N.new('ShaderNodeMath'); gm.name = 'WINGLOW'; gm.operation = 'MULTIPLY'; gm.inputs[1].default_value = 0.0; L.new(tg_.outputs[0], gm.inputs[0]); L.new(gm.outputs[0], b.inputs['Emission Strength']); b.inputs['Emission Color'].default_value = hexc('#ffc877')
fus = mesh('fuselage', V, Fc, skin, UVs)

# ---- lifting surfaces: real aerofoil sections swept along the span
alu = M('alu_skin', '#c3c8d2', rough=0.34, metal=0.55, var=0.10, vscale=1.4, panels=(1.35, 0.8, '#8a90a0')); lead = M('leading_edge', '#e6e9ef', rough=0.16, metal=1.0); flapm = M('flap_skin', '#a9b0bd', rough=0.42, metal=0.35); navy = M('fin_navy', '#1d3f7c', rough=0.3, coat=0.5); warm = M('tip_orange', '#f0893a', rough=0.35, coat=0.4)
AF = [(1.0, 0.002), (0.9, 0.013), (0.74, 0.032), (0.55, 0.052), (0.35, 0.062), (0.18, 0.055), (0.07, 0.036), (0.02, 0.019), (0.0, 0.0), (0.02, -0.015), (0.07, -0.026), (0.18, -0.036), (0.35, -0.040), (0.55, -0.032), (0.74, -0.018), (0.9, -0.007), (1.0, -0.002)]
def surface(name, st, mats, vertical=False, cut=None):
    """st: stations (span x, leading edge y, chord, z, thickness scale, cant)."""
    v, f, ix, uv = [], [], [], []; m_ = len(AF)
    for (x, y, c, z, t, cant) in st:
        for (a, h) in AF:
            off = h * c * t; dx, dz = (off, 0) if vertical else (-off * math.sin(cant), off * math.cos(cant))
            v.append((x + dx, y - a * c, z + dz)); uv.append(((y - a * c) * 0.115 + 2.9, (z - 1.2) / 7.4))
    for j in range(len(st) - 1):
        for k in range(m_ - 1):
            a = j * m_ + k; f.append((a, a + 1, a + m_ + 1, a + m_)); u = (AF[k][0] + AF[k + 1][0]) / 2; ix.append(1 if u < 0.05 else 2 if (u > 0.72 and cut and cut[0] <= j < cut[1]) else 0)
    f += [tuple(range(m_)), tuple(reversed(range((len(st) - 1) * m_, len(st) * m_)))]; ix += [0, 0]
    o = mesh(name, v, f, mats, uv, True, ix); bmx = bmesh.new(); bmx.from_mesh(o.data); bmesh.ops.recalc_face_normals(bmx, faces=bmx.faces); bmx.to_mesh(o.data); bmx.free(); return o
for s in (-1, 1):
    A = lambda x, y, c, z, t=1.0, cant=0.0: (SX + s * x, y, c, z, t, s * cant)
    st = [A(1.2, 5.2, 7.4, -1.05, 1.15), A(3.2, 3.95, 6.0, -0.92), A(6.0, 2.2, 4.4, -0.62), A(9.5, 0.2, 3.45, -0.24), A(13.0, -1.85, 2.6, 0.18), A(16.2, -3.75, 1.85, 0.62), A(17.1, -4.35, 1.6, 0.82, 1, 0.35), A(17.7, -4.95, 1.35, 1.25, 1, 0.9), A(18.0, -5.7, 1.05, 2.0, 1, 1.3), A(18.2, -6.6, 0.62, 3.0, 1, 1.42)]
    surface(f'wing{s}', st, [alu, lead, flapm], cut=(1, 5)); 
    surface(f'hstab{s}', [A(0.3, -17.4, 3.2, 1.05), A(3.2, -19.2, 2.2, 1.28), A(6.4, -21.1, 1.25, 1.55)], [alu, lead, flapm], cut=(0, 2))
    for x_, y_, z_, l_ in ((4.2, -2.3, -1.12, 1.5), (7.6, -2.55, -0.72, 1.3), (11.0, -2.8, -0.30, 1.1)): sphere(f'track{s}{x_}', 0.19, (SX + s * x_, y_, z_), flapm, SKY, scale=(0.75, l_ * 4.2, 1.1), seg=24)
    for x0, y0_, x1, y1_, z0, z1 in ((3.6, -1.05, 7.2, -1.45, -0.62, -0.28), (7.5, -1.5, 12.2, -2.62, -0.24, 0.22), (12.5, -2.7, 15.8, -4.45, 0.25, 0.66)):     # flap and aileron gaps
        c_ = Vector((SX + s * (x0 + x1) / 2, (y0_ + y1_) / 2, (z0 + z1) / 2 + 0.02)); v_ = Vector((s * (x1 - x0), y1_ - y0_, z1 - z0)); o = box(f'gap{s}{x0}', (v_.length, 0.05, 0.02), c_, M('gap', '#3a4056', rough=0.7), SKY, bevel=0); o.rotation_euler = v_.to_track_quat('X', 'Z').to_euler()
    # engine: lathed nacelle, polished lip, fan, hot section
    ex, ey, ez = SX + s * 5.9, 3.6, -2.02
    def lathe(name, prof, mat, seg=56):
        v = [(ex + r_ * math.sin(2 * PI * k / seg), ey + y_, ez + r_ * math.cos(2 * PI * k / seg)) for (y_, r_) in prof for k in range(seg)]
        f = [(j * seg + k, j * seg + (k + 1) % seg, (j + 1) * seg + (k + 1) % seg, (j + 1) * seg + k) for j in range(len(prof) - 1) for k in range(seg)]
        o = mesh(name, v, f, mat); bmx = bmesh.new(); bmx.from_mesh(o.data); bmesh.ops.recalc_face_normals(bmx, faces=bmx.faces); bmx.to_mesh(o.data); bmx.free(); return o
    lathe(f'nacelle{s}', [(1.62, 1.03), (1.3, 1.13), (0.6, 1.20), (-0.4, 1.19), (-1.3, 1.08), (-2.1, 0.90), (-2.12, 0.84), (-1.4, 0.86)], M('nacelle_white', '#f1f0ee', rough=0.26, coat=0.5, var=0.05, vscale=2)); lathe(f'nacband{s}', [(-0.55, 1.197), (-0.55, 1.215), (-1.02, 1.145), (-1.02, 1.12)], warm)
    lathe(f'lip{s}', [(1.40, 0.90), (1.62, 0.91), (1.76, 0.95), (1.80, 1.0), (1.76, 1.05), (1.60, 1.085), (1.40, 1.115)], lead); lathe(f'duct{s}', [(1.42, 0.90), (0.9, 0.87), (0.55, 0.87)], M('duct', '#5d6475', rough=0.4, metal=0.5))
    lathe(f'core{s}', [(-1.5, 0.66), (-2.3, 0.60), (-3.0, 0.42), (-3.02, 0.36), (-2.7, 0.34), (-3.5, 0.10), (-3.62, 0.0)], M('hot_steel', '#7a6a62', rough=0.35, metal=0.95, var=0.25, vscale=5))
    for k in range(5): o = box(f'nacline{s}{k}', (0.02, 1.9, 0.02), (ex + math.sin(0.6 + k * 1.2) * 1.195, ey + 0.1, ez + math.cos(0.6 + k * 1.2) * 1.195), M('gap', '#3a4056'), SKY, bevel=0)
    fan = bpy.data.objects.new(f'fanroot{s}', None); fan.location = (ex, ey + 0.72, ez); SKY.objects.link(fan)
    v, f = [], []
    for k in range(22):
        a = 2 * PI * k / 22
        for r_, tw_, w_ in ((0.24, 0.35, 0.075), (0.55, 0.75, 0.11), (0.86, 1.05, 0.125)):
            for q in (-1, 1): aa = a + q * w_ * math.sin(tw_) / r_; v.append((r_ * math.sin(aa), q * w_ * math.cos(tw_), r_ * math.cos(aa)))
        i = k * 6; f += [(i, i + 1, i + 3, i + 2), (i + 2, i + 3, i + 5, i + 4)]
    fb = mesh(f'fanblades{s}', v, f, M('fan_ti', '#8d94a6', rough=0.28, metal=0.9)); fb.parent = fan
    sp = cyl(f'fanspin{s}', 0.26, 0.02, 0.44, (0, 0.20, 0), M('spin_grey', '#d5d8de', rough=0.3), SKY, seg=32, rot=(-PI / 2, 0, 0)); sp.parent = fan
    sw = box(f'fanswirl{s}', (0.05, 0.03, 0.17), (0.08, 0.20, 0.03), M('spin_mark', '#ffffff', rough=0.4), SKY, bevel=0.01, rot=(0.3, 0.7, 0)); sw.parent = fan
    cyl(f'fanback{s}', 0.88, 0.88, 0.02, (ex, ey + 0.52, ez), M('fan_dark', '#11141f', rough=0.8), SKY, seg=40, rot=(PI / 2, 0, 0))
    fan.rotation_euler = (0, 0, 0); fan.keyframe_insert('rotation_euler', frame=1); fan.rotation_euler = (0, 2000 * 0.62, 0); fan.keyframe_insert('rotation_euler', frame=2001)
    # pylon and fairings
    mesh(f'pylon{s}', [(ex + q * w_, y_, z_) for (y_, z_, w_) in ((ey + 0.7, ez + 1.10, .05), (ey - 0.4, ez + 1.62, .13), (ey - 3.3, ez + 1.50, .10), (ey - 3.6, ez + 1.05, .03), (ey - 1.9, ez + 0.95, .13)) for q in (-1, 1)], [(0, 2, 4, 6, 8), (9, 7, 5, 3, 1), (0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6), (6, 7, 9, 8), (8, 9, 1, 0)], alu, None, False)
fm = bpy.data.materials.new('fin_art'); fm.use_nodes = True; N, L = nodes(fm); b = N['Principled BSDF']; t = N.new('ShaderNodeTexImage'); t.image = img('fin.png'); t.extension = 'EXTEND'; L.new(t.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.3; b.inputs['Coat Weight'].default_value = 0.4
F_ = lambda y, c, z, t_=0.9: (SX, y, c, z, t_, 0.0)
surface('fin', [F_(-11.6, 8.6, 1.55, 0.5), F_(-13.9, 6.4, 2.25, 0.8), F_(-15.6, 4.9, 4.0), F_(-17.4, 3.7, 6.1), F_(-19.4, 2.5, 8.3)], [fm, lead, navy], vertical=True, cut=(1, 4))
sphere('belly_fairing', 1.0, (SX, 0.4, -1.30), M('belly_grey', '#8d97ab', rough=0.4, var=0.1), SKY, scale=(1.72, 6.2, 0.98), seg=48)
for y_, h_ in ((8.8, 0.36), (1.0, 0.42), (-6.0, 0.32)): mesh(f'antenna{y_}', [(SX - .03, y_, 1.93), (SX + .03, y_, 1.93), (SX, y_ - 0.55, 1.93), (SX, y_ - 0.42, 1.95 + h_), (SX, y_ - 0.62, 1.95 + h_)], [(0, 1, 3), (1, 2, 4, 3), (2, 0, 3, 4)], alu, None, False)
sphere('satdome', 0.55, (SX, -3.4, 1.90), M('dome_white', '#efeeea', rough=0.35), SKY, scale=(0.9, 2.2, 0.5), seg=32)
for nm, loc, c_ in (('nav_r', (18.1, -5.9, 2.2), '#ff3a30'), ('nav_g', (-18.1, -5.9, 2.2), '#3aff7a'), ('beacon', (0, -1.2, 2.02), '#ff4a30'), ('beacon2', (0, 0.4, -2.32), '#ff4a30'), ('taillight', (0, -23.05, 1.0), '#ffffff')): sphere(nm, 0.11, (SX + loc[0], loc[1], loc[2]), emit_mat('em_' + nm, c_, 30), SKY, seg=14)

# ---- cumulus
drop('cloud_root', 'cloud', 'cloud.*'); bpy.data.materials.remove(bpy.data.materials['cumulus'])
cm = bpy.data.materials.new('cumulus'); cm.use_nodes = True; N, L = nodes(cm); N.remove(N['Principled BSDF'])       # real vapour: light scatters inside
vo = N.new('ShaderNodeVolumePrincipled'); vo.name = 'VOL'; vo.inputs['Density'].default_value = 0.34; vo.inputs['Anisotropy'].default_value = 0.30; vo.inputs['Color'].default_value = (0.985, 0.985, 1.0, 1)
vo.inputs['Emission Color'].default_value = hexc('#b9b4e6'); vo.inputs['Emission Strength'].default_value = 0.03; L.new(vo.outputs[0], N['Material Output'].inputs['Volume'])
tw = bpy.data.textures.new('cW', 'CLOUDS'); tw.noise_scale = 1.3; tw.noise_depth = 4
protos = []
for v_ in range(8):                          # heaps on heaps: big domes, medium billows on them, small florets on those
    cb = bmesh.new(); wide = rnd.uniform(0.9, 1.5); balls = []
    for k in range(9):
        a, d = rnd.random() * 6.28, rnd.random() ** 0.7 * 7.0; balls.append((Vector((math.cos(a) * d * wide, math.sin(a) * d, 0.8 + (1 - d / 7.4) * rnd.uniform(1.0, 5.5))), (3.6 - d * 0.24) * rnd.uniform(0.8, 1.2), 0))
    for gen, (count, ratio) in enumerate(((9, 0.46), (6, 0.42))):
        for (c0, r0, g0) in [q for q in balls if q[2] == gen]:
            for _ in range(count):
                dv = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), abs(rnd.gauss(0.35, 0.9)))).normalized(); balls.append((c0 + dv * r0 * 0.88, r0 * ratio * rnd.uniform(0.7, 1.25), gen + 1))
    for (c0, r0, g0) in balls:
        t = bmesh.new(); bmesh.ops.create_icosphere(t, subdivisions=3 if g0 == 0 else 2, radius=r0); bmesh.ops.translate(t, vec=c0, verts=t.verts); me = bpy.data.meshes.new('_c'); t.to_mesh(me); t.free(); cb.from_mesh(me); bpy.data.meshes.remove(me)
    for vv in cb.verts: vv.co.z = max(vv.co.z, -0.6 + 0.10 * vv.co.z)
    me = bpy.data.meshes.new('_cc'); cb.to_mesh(me); cb.free(); ob = bpy.data.objects.new('tmp', me); scene.collection.objects.link(ob)
    rm = ob.modifiers.new('r', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 0.24
    dm = ob.modifiers.new('d', 'DISPLACE'); dm.texture = tw; dm.strength = 0.85; dm.mid_level = 0.5; r2 = ob.modifiers.new('r2', 'REMESH'); r2.mode = 'VOXEL'; r2.voxel_size = 0.24      # closed again, no holes
    bpy.context.view_layer.update(); me2 = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); me2.name = f'cumulus_f{v_}'; me2.materials.clear(); me2.materials.append(cm)
    for p_ in me2.polygons: p_.use_smooth = True
    bpy.data.objects.remove(ob); protos.append(me2)
print('cloud faces', [len(p_.polygons) for p_ in protos])
for c_ in list(bpy.data.collections):
    if c_.name == 'CLOUDS': CLOUDS = c_
root = bpy.data.objects.new('cloud_root', None); CLOUDS.objects.link(root)
def cloud(x, y, z, s, flat=0.8):
    o = bpy.data.objects.new('cloud', rnd.choice(protos)); o.location = (SX + x, y, z); o.scale = (s * rnd.uniform(.85, 1.25), s, s * flat); o.rotation_euler = (0, 0, rnd.random() * 6.28); o.parent = root; CLOUDS.objects.link(o)
for ix in range(-11, 12):                    # broken cloud deck: big and small heaps with real gaps of shadowed haze
    for iy in range(-13, 14):
        q = rnd.random(); cloud(ix * 33 + rnd.uniform(-15, 15), iy * 33 + rnd.uniform(-15, 15), -50 + rnd.uniform(-6, 5), rnd.uniform(1.2, 2.1) if q < 0.45 else rnd.uniform(2.1, 3.5), rnd.uniform(0.45, 0.8) if q < 0.7 else rnd.uniform(0.9, 1.25))
for ang in range(0, 360, 8): d = rnd.uniform(340, 430); cloud(math.cos(math.radians(ang)) * d, math.sin(math.radians(ang)) * d, -48, rnd.uniform(4.5, 8.5), rnd.uniform(0.7, 1.5))
for k in range(8): cloud(rnd.choice([-1, 1]) * rnd.uniform(30, 62), rnd.uniform(-70, 60), rnd.uniform(-20, -13), rnd.uniform(0.45, 0.8), 0.45)
# lower deck: soft stratus that fills the gaps instead of bare sky
low = bpy.data.materials.new('stratus'); low.use_nodes = True; N, L = nodes(low); N.remove(N['Principled BSDF']); g2 = N.new('ShaderNodeNewGeometry'); n3 = N.new('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 0.022; n3.inputs['Detail'].default_value = 8; L.new(g2.outputs['Position'], n3.inputs['Vector'])
r3 = N.new('ShaderNodeValToRGB'); r3.color_ramp.elements[0].position = 0.35; r3.color_ramp.elements[1].position = 0.68; r3.color_ramp.elements[0].color = hexc('#7f9cc9'); r3.color_ramp.elements[1].color = hexc('#e9e6f0'); L.new(n3.outputs['Fac'], r3.inputs[0])
tn = N.new('ShaderNodeMix'); tn.name = 'STRATUS'; tn.data_type = 'RGBA'; tn.blend_type = 'MULTIPLY'; tn.inputs[0].default_value = 1; tn.inputs[7].default_value = (1, 1, 1, 1); L.new(r3.outputs[0], tn.inputs[6]); e3 = N.new('ShaderNodeEmission'); L.new(tn.outputs[2], e3.inputs[0]); e3.inputs[1].default_value = 0.8; L.new(e3.outputs[0], N['Material Output'].inputs['Surface'])
plane('stratus', 2600, 2600, (SX, 0, -62), (0, 0, 0), low, SKY)
