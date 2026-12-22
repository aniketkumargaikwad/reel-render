# Executed inside shots.py. One lighting rig per mood; every value switches exactly on the cut.
import bpy as _b
_m = _b.data.materials
_win = {n: _m['window_view'].node_tree.nodes[n] for n in ('VIEW', 'TINT')}
_wn = scene.world.node_tree.nodes
_sun = obj('Sun')
_rise = [o for o in _b.data.objects if o.type == 'LIGHT']
_base = {o.name: o.data.energy for o in _rise}
for o in _rise:                       # one light datablock per object, so each can be animated
    if o.data.users > 1:
        o.data = o.data.copy()
for o in list(_b.data.objects):
    if o.name.startswith('sunbeam'):
        _b.data.objects.remove(o)
_rise = [o for o in _b.data.objects if o.type == 'LIGHT']

# a real sun patch and a visible beam for every right-hand window
from lib import area_light as _al
BEAMS, RAYS = [], []
raym = _b.data.materials.new('godray'); raym.use_nodes = True
_N, _L = raym.node_tree.nodes, raym.node_tree.links; _N.remove(_N['Principled BSDF'])
_uv, _sp = _N.new('ShaderNodeUVMap'), _N.new('ShaderNodeSeparateXYZ'); _L.new(_uv.outputs[0], _sp.inputs[0])
_inv = _N.new('ShaderNodeMath'); _inv.operation = 'SUBTRACT'; _inv.inputs[0].default_value = 1; _L.new(_sp.outputs['X'], _inv.inputs[1])
_pw = _N.new('ShaderNodeMath'); _pw.operation = 'POWER'; _pw.inputs[1].default_value = 1.7; _L.new(_inv.outputs[0], _pw.inputs[0])
_ed = _N.new('ShaderNodeValToRGB'); _e = _ed.color_ramp.elements; _e[0].color = (0, 0, 0, 1); _e[1].color = (0, 0, 0, 1); _e.new(0.25).color = (1, 1, 1, 1); _e.new(0.75).color = (1, 1, 1, 1); _L.new(_sp.outputs['Y'], _ed.inputs[0])
_mu = _N.new('ShaderNodeMath'); _mu.operation = 'MULTIPLY'; _L.new(_pw.outputs[0], _mu.inputs[0]); _L.new(_ed.outputs[0], _mu.inputs[1])
_st = _N.new('ShaderNodeMath'); _st.operation = 'MULTIPLY'; _st.name = 'RAY'; _L.new(_mu.outputs[0], _st.inputs[0])
_em, _tr, _ad = _N.new('ShaderNodeEmission'), _N.new('ShaderNodeBsdfTransparent'), _N.new('ShaderNodeAddShader')
_em.inputs[0].default_value = hexc('#ffc27a'); _L.new(_st.outputs[0], _em.inputs[1]); _L.new(_em.outputs[0], _ad.inputs[0]); _L.new(_tr.outputs[0], _ad.inputs[1]); _L.new(_ad.outputs[0], _N['Material Output'].inputs['Surface'])
for n in range(17, 31):
    y = ROWY(n) - 0.1
    bl = _al(f'beam{n}', (CX + 1.76, y, 1.10), (0, math.radians(77), 0), 0.30, 1.0, '#ffb765', PROPS, size_y=0.24, spread=9)
    BEAMS.append(bl)
    for d in (-0.07, 0.07):
        me = _b.data.meshes.new('ray'); q = bmesh.new()
        vs = [q.verts.new(v) for v in [(CX + 1.80, y + d, 0.93), (CX - 1.3, y + d - 0.10, 0.20), (CX - 1.3, y + d - 0.10, 0.62), (CX + 1.80, y + d, 1.27)]]
        fc = q.faces.new(vs); lay = q.loops.layers.uv.new('UVMap')
        for lp_, c_ in zip(fc.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]): lp_[lay].uv = c_
        q.to_mesh(me); q.free(); me.materials.append(raym); o = _b.data.objects.new(f'ray{n}_{d}', me); PROPS.objects.link(o); RAYS.append(o)
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
# reading lamps: small warm pools at night
READ = []
for n, x in [(23, -0.5), (22, 0.965), (25, -1.2), (20, 1.2), (27, 0.6), (24, 1.1), (19, -1.3)]:
    READ.append(_al(f'read{n}', (CX + x, ROWY(n) + 0.22, 1.66), (0, 0, 0), 0.05, 1.0, '#ffcf87', PROPS, spread=52))
# street-light style practicals and extra keys
lav_rim = _al('lav_rim', (-0.42, -0.30, 1.95), (math.radians(28), math.radians(-38), 0), 0.45, 1.0, '#ffb870', PROPS, spread=100)
blinds_sun = _b.data.lights.new('blinds_sun', 'SPOT'); blinds_sun.spot_size = math.radians(50); blinds_sun.shadow_soft_size = 0.05; blinds_sun.color = hexc('#ffc98c')[:3]
_bo = _b.data.objects.new('blinds_sun', blinds_sun); _bo.location = (MX + 1.6, 2.86, 2.2); _bo.rotation_euler = (Vector((MX - 0.8, -0.4, 0.4)) - Vector(_bo.location)).to_track_quat('-Z', 'Y').to_euler(); PROPS.objects.link(_bo)

#          downs  windows cove   beam   beamcol    ray   read  view  viewtint            night storm amb   sunE  suncol     sun(elev,az)  lavkey rim  office
MOODS = {
    'golden': (0.50, 0.90, 0.75, 95, '#ffa24e', 1.25, 0.0, 1.5, (1.25, 0.82, 0.52), 0.0, 0.0, 0.75, 6.6, '#ffd3a2', (23, 312), 1.0, 5, 1.0),
    'dawn':   (0.62, 1.10, 0.90, 70, '#ffd49a', 0.85, 0.0, 1.9, (1.10, 0.98, 0.90), 0.0, 0.0, 0.85, 4.2, '#ffe0b0', (24, 160), 1.0, 5, 1.0),
    'night':  (0.045, 0.20, 0.10, 1.6, '#8fb4ff', 0.10, 5.0, 0.35, (0.35, 0.50, 1.10), 1.0, 0.0, 0.3, 0.9, '#a9c4ff', (30, 200), 1.0, 5, 1.0),
    'moon':   (0.05, 0.2, 0.1, 1, '#8fb4ff', 0.1, 4, 0.3, (0.3, 0.5, 1.1), 1.0, 0.0, 0.55, 2.0, '#b4ccff', (28, 25), 1.0, 5, 1.0),
    'storm':  (0.05, 0.2, 0.1, 1, '#8fb4ff', 0.1, 4, 0.3, (0.3, 0.5, 1.1), 1.0, 0.80, 0.30, 2.6, '#a9b8f0', (24, 250), 1.0, 5, 1.0),
    'lav':    (0.30, 0.55, 0.45, 20, '#ff9d48', 0.4, 0, 1.4, (1.2, 0.85, 0.55), 1.0, 0.0, 0.3, 3.0, '#ffd09a', (20, 205), 0.30, 9, 1.0),
    'fire':   (0.30, 0.55, 0.45, 20, '#ff9d48', 0.4, 0, 1.4, (1.2, 0.85, 0.55), 1.0, 0.0, 0.3, 3.0, '#ffd09a', (20, 205), 0.09, 2, 1.0),
    'office': (0.30, 0.55, 0.45, 20, '#ff9d48', 0.4, 0, 1.4, (1.2, 0.85, 0.55), 1.0, 0.0, 0.3, 3.0, '#ffd09a', (20, 205), 0.62, 9, 0.42),
}
def _k(o, path, v, f):
    setattr(o, path, v); o.keyframe_insert(path, frame=f)
def _constant(ids):
    for i in ids:
        for fc in fcurves(i):
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
_ids = set()
for n, (t0, t1) in SH.items():
    f = F(t0); dn, wi, co, be, bc, ra, rd, vw, vt, ni, sto, am, se, sc, (el, az), lk, ri, of = MOODS[MOOD_OF[n]]
    for o in _rise:
        if o.name not in _b.data.objects: continue
        nm = o.name; k = dn if nm.startswith('cabin_down') else wi if nm.startswith('cabin_win') else co if nm.startswith('uplight') else lk if nm in ('lav_key', 'mood_light', 'lav_mirror_bounce') else of if nm.startswith('meet_light') else None
        if k is not None: _k(o.data, 'energy', _base[nm] * k, f); _ids.add(o.data)
    for o in BEAMS: _k(o.data, 'energy', be, f); _k(o.data, 'color', hexc(bc)[:3], f); _ids.add(o.data)
    for o in READ: _k(o.data, 'energy', rd, f); _ids.add(o.data)
    _k(lav_rim.data, 'energy', ri, f); _ids.add(lav_rim.data)
    for sock, v in [(_st.inputs[1], ra), (_win['VIEW'].inputs['Strength'], vw), (_win['TINT'].inputs[7], (*vt, 1)), (_em.inputs[0], hexc(bc))]:
        sock.default_value = v; sock.keyframe_insert('default_value', frame=f)
    _ids |= {raym.node_tree, _m['window_view'].node_tree}
    for nm, v in (('NIGHT', ni), ('STORM', sto), ('AMBIENT', am)):
        s_ = _wn[nm].outputs[0]; s_.default_value = v; s_.keyframe_insert('default_value', frame=f)
    _ids.add(scene.world.node_tree)
    _k(_sun.data, 'energy', se, f); _k(_sun.data, 'color', hexc(sc)[:3], f); _k(_sun, 'rotation_euler', (math.radians(90 - el), 0, math.radians(az)), f); _ids |= {_sun.data, _sun}
    pe = {'golden': 0.92, 'dawn': 0.96, 'night': 0.55}.get(MOOD_OF[n], 0.9)      # passengers dim with the cabin
    for v in (variants if MODE == 'build' else ()):
        s_ = _m[f'mat_pass_{v}'].node_tree.nodes['EMIT'].inputs['Strength']; s_.default_value = pe; s_.keyframe_insert('default_value', frame=f); _ids.add(_m[f'mat_pass_{v}'].node_tree)
    g_ = {'moon': 0.0035, 'storm': 0.0025}.get(MOOD_OF[n], 0.011)      # clouds stop glowing after dark
    s_ = _m['cumulus'].node_tree.nodes['VOL'].inputs['Emission Strength']; s_.default_value = g_; s_.keyframe_insert('default_value', frame=f); _ids.add(_m['cumulus'].node_tree)
    hz_, wg_, sr_ = {'moon': ('#474f96', 5.0, (0.10, 0.12, 0.30)), 'storm': ('#3d4163', 4.0, (0.09, 0.10, 0.20))}.get(MOOD_OF[n], ('#a9bdf0', 0.10, (1.0, 0.93, 0.90)))
    for tree_, sock, v in ((_m['cumulus'].node_tree, _m['cumulus'].node_tree.nodes['VOL'].inputs['Emission Color'], hexc(hz_)), (_m['livery2'].node_tree, _m['livery2'].node_tree.nodes['WINGLOW'].inputs[1], wg_), (_m['stratus'].node_tree, _m['stratus'].node_tree.nodes['STRATUS'].inputs[7], (*sr_, 1))):
        sock.default_value = v; sock.keyframe_insert('default_value', frame=f); _ids.add(tree_)
_bo.data.energy = 900
bin_key = _al('bin_key', (-0.05, -0.30, 1.05), (0, 0, 0), 0.25, 0.0, '#ffd2a0', PROPS, shadow=True); bin_key.rotation_euler = (Vector((0.2, 0.33, 0.5)) - Vector(bin_key.location)).to_track_quat('-Z', 'Y').to_euler()
for n in SH:
    _k(bin_key.data, 'energy', {11: 9.0, 29: 3.5}.get(n, 0.0), F(SH[n][0]))
_ids.add(bin_key.data)
_constant(_ids)
# lightning over the storm shot
t15 = SH[15][0]
flash = _b.data.lights.new('lightning', 'SUN'); flash.color = hexc('#cfd8ff')[:3]; _fo = _b.data.objects.new('lightning', flash); _fo.rotation_euler = (math.radians(50), 0, math.radians(20)); PROPS.objects.link(_fo)
for t, e in [(0.0, 0), (t15 + 0.55, 6), (t15 + 0.62, 0), (t15 + 0.70, 8), (t15 + 0.86, 0), (t15 + 1.75, 7), (t15 + 1.83, 0)]:
    flash.energy = e; flash.keyframe_insert('energy', frame=F(t))
# the bolt itself, and driving rain
from lib import emit_mat as _emat
import random as _rd
_rr = _rd.Random(5); q = bmesh.new()
def _bolt(p, d, w, n_):
    for _ in range(n_):
        e_ = p + Vector((d.x + _rr.uniform(-5, 5), 0, d.z + _rr.uniform(-2, 2)))
        q.faces.new([q.verts.new(v) for v in (p + Vector((-w, 0, 0)), p + Vector((w, 0, 0)), e_ + Vector((w * .9, 0, 0)), e_ + Vector((-w * .9, 0, 0)))])
        if w > 0.35 and _rr.random() < 0.4: _bolt(e_, Vector((_rr.choice([-5, 5]), 0, -5)), w * 0.45, 4)
        p, w = e_, w * 0.95
_bolt(Vector((SX - 38, 150, 85)), Vector((1.2, 0, -8)), 0.75, 16)
me = _b.data.meshes.new('bolt'); q.to_mesh(me); q.free(); me.materials.append(_emat('bolt', '#e6ecff', 30)); bolt = _b.data.objects.new('bolt', me); PROPS.objects.link(bolt)
show(bolt, [(t15 + 0.55, t15 + 0.62), (t15 + 0.70, t15 + 0.90), (t15 + 1.75, t15 + 1.84)])
q = bmesh.new()
for _ in range(2600):
    x_, y_, z_ = SX + 6 + _rr.uniform(-16, 16), _rr.uniform(-22, 8), _rr.uniform(-20, 150); L_, w_ = _rr.uniform(0.5, 1.3), 0.007
    q.faces.new([q.verts.new(v) for v in ((x_ - w_, y_, z_), (x_ + w_, y_, z_), (x_ + w_ + L_ * .22, y_, z_ + L_), (x_ - w_ + L_ * .22, y_, z_ + L_))])
me = _b.data.meshes.new('rain'); q.to_mesh(me); q.free(); me.materials.append(_emat('rain', '#aebce8', 0.75)); rain = _b.data.objects.new('rain', me); PROPS.objects.link(rain); rain.visible_shadow = rain.visible_diffuse = rain.visible_glossy = False
rain.location = (0, 0, 0); rain.keyframe_insert('location', frame=F(t15)); rain.location = (-27, 0, -122); rain.keyframe_insert('location', frame=F(SH[15][1]))
for fc in fcurves(rain):
    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
show_ranges = [SH[15]]
rain.hide_render = True; rain.keyframe_insert('hide_render', frame=1); rain.hide_render = False; rain.keyframe_insert('hide_render', frame=F(t15)); rain.hide_render = True; rain.keyframe_insert('hide_render', frame=F(SH[15][1]))
for o in list(_b.data.collections['CORRIDOR'].all_objects):      # corridor: floor in the cutaways, walls only when the crew comes
    show(o, W_ranges(12, 13, 29) if 'cor_floor' in o.name else W_ranges(13))
_constant([flash]); hide = obj('moon'); show(hide, [SH[9]])
# outlines follow whatever their object does
for h in list(_b.data.objects):
    if not h.name.startswith('ink_'): continue
    s_ = _b.data.objects.get(h.name[4:])
    if s_ is None: continue
    if s_.parent is not h.parent: h.parent = s_.parent
    h.location, h.scale, h.rotation_euler = s_.location, s_.scale, s_.rotation_euler
    if s_.animation_data and s_.animation_data.action:
        h.animation_data_create(); h.animation_data.action = s_.animation_data.action
        try: h.animation_data.action_slot = s_.animation_data.action_slot
        except Exception: pass
    elif s_.hide_render: h.hide_render = True
