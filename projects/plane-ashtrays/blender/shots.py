"""The film: 31 shots timed to the voice. Run on sets_dressed.blend (build_sets.py, then dress.py):
    blender -b sets_dressed.blend -P shots.py -- tracks      -> writes ../sprites/tracks.json only
    blender -b sets_dressed.blend -P shots.py -- build       -> builds and saves film.blend (sprites must exist)
All times come from the words in ../vo/take2.json; one camera (CAM) cuts between shots."""
import hashlib
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Euler, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import HERE, M, R, box, coll, cyl, emit_mat, hexc, point_light, sphere, text  # noqa: E402

MODE = (sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'build')
PROJ = os.path.abspath(os.path.join(HERE, '..'))
SPR = os.path.join(PROJ, 'sprites')
FPS = 30
scene = bpy.context.scene
PI = math.pi

# ------------------------------------------------------------------ cues from the voice
VO = json.load(open(os.path.join(PROJ, 'vo', 'take2.json'), encoding='utf-8'))
def norm(w):
    return ''.join(ch for ch in w.lower() if ch.isalnum() or ch in "$'%")
def W(si, word, n=1, edge='s'):
    k = 0
    for x in VO['sentences'][si]['words']:
        if norm(x['w']) == norm(word):
            k += 1
            if k == n:
                return x[edge]
    raise KeyError(f'{word!r} #{n} not in sentence {si}')
def S(si):
    return VO['sentences'][si]['start']
def F(t):
    return int(round(t * FPS)) + 1

LEAD = 0.1
END = VO['duration'] + 0.65
CUTS = [0.0, W(0, "smoking's") - LEAD, S(1) - LEAD, S(2) - LEAD, S(3) - LEAD, S(4) - LEAD, S(5) - LEAD, S(6) - LEAD,
        W(6, 'at') - LEAD, S(7) - LEAD, W(7, 'full') - LEAD, S(8) - LEAD, S(9) - LEAD, W(9, 'while') - LEAD,
        S(10) - LEAD, S(11) - LEAD, S(12) - LEAD, W(12, 'smoke') - LEAD, W(12, 'a') - LEAD, S(13) - LEAD,
        W(13, "there's") - LEAD, S(14) - LEAD, W(14, 'dot') - LEAD, S(15) - LEAD, S(16) - LEAD, W(16, 'on') - LEAD,
        S(17) - LEAD, S(18) - LEAD, W(18, 'than') - LEAD, S(19) - LEAD, S(20) - LEAD, W(20, "it's") - LEAD, END]
SH = {i + 1: (CUTS[i], CUTS[i + 1]) for i in range(len(CUTS) - 1)}   # shot number -> (t0, t1)
scene.frame_start, scene.frame_end = 1, F(END) - 1
scene.render.fps = FPS
scene.render.motion_blur_position = 'START'

# ------------------------------------------------------------------ animation helpers (Blender 5 layered actions)
def fcurves(idb):
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    try:
        return list(act.fcurves)
    except AttributeError:
        from bpy_extras import anim_utils
        cb = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot)
        return list(cb.fcurves) if cb else []

def key(obj, path, value, t, idx=-1):
    setattr_path(obj, path, value)
    obj.keyframe_insert(path, frame=F(t) if isinstance(t, float) else t, index=idx)

def setattr_path(obj, path, value):
    if path == 'location':
        obj.location = value
    elif path == 'scale':
        obj.scale = value if hasattr(value, '__len__') else (value, value, value)
    elif path == 'rotation_euler':
        obj.rotation_euler = value
    else:
        setattr(obj, path, value)

CONSTANT_PATHS = {'hide_render', 'hide_viewport'}
def show(obj, ranges):
    """Visible only inside the given (t0, t1) ranges (seconds), with hard switches (children too)."""
    for ch in obj.children_recursive:
        _show_one(ch, ranges)
    _show_one(obj, ranges)

def _show_one(obj, ranges):
    obj.hide_render = True
    obj.keyframe_insert('hide_render', frame=1)
    for t0, t1 in ranges:
        obj.hide_render = False; obj.keyframe_insert('hide_render', frame=F(t0))
        obj.hide_render = True; obj.keyframe_insert('hide_render', frame=F(t1))
    for fc in fcurves(obj):
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'

def hide_in(obj, ranges):
    """Hidden inside the given ranges, visible elsewhere (children too)."""
    for ch in obj.children_recursive:
        _hide_one(ch, ranges)
    _hide_one(obj, ranges)

def _hide_one(obj, ranges):
    obj.hide_render = False
    obj.keyframe_insert('hide_render', frame=1)
    for t0, t1 in ranges:
        obj.hide_render = True; obj.keyframe_insert('hide_render', frame=F(t0))
        obj.hide_render = False; obj.keyframe_insert('hide_render', frame=F(t1))
    for fc in fcurves(obj):
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT'

def pop(obj, t, base=1.0, dur=0.28, start=0.0):
    """Scale in from `start` with a small overshoot at time t."""
    obj.scale = (start,) * 3 if start > 0 else (0.001,) * 3
    obj.keyframe_insert('scale', frame=1)
    obj.keyframe_insert('scale', frame=F(t))
    obj.scale = (base * 1.18,) * 3; obj.keyframe_insert('scale', frame=F(t + dur * 0.6))
    obj.scale = (base,) * 3; obj.keyframe_insert('scale', frame=F(t + dur))

def obj(name):
    return bpy.data.objects[name]

def W_ranges(*shots):
    return [SH[s] for s in shots]

# ------------------------------------------------------------------ the camera
cam_data = bpy.data.cameras.new('CAM')
cam_data.sensor_width = 36
cam_data.clip_start = 0.02
cam_data.clip_end = 3000
cam_data.dof.use_dof = True
CAM = bpy.data.objects.new('CAM', cam_data)
scene.collection.objects.link(CAM)
scene.camera = CAM
CAM.rotation_mode = 'QUATERNION'
_last_q = [None]
CUT_FRAMES = set()
EXPO = []
VOLS = []   # [frame, volumetric_end]: applied by render_film.py's frame handler (not animatable)

def look_q(loc, look):
    q = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y')
    if _last_q[0] is not None and _last_q[0].dot(q) < 0:
        q.negate()
    _last_q[0] = q
    return q

def cam_key(t_or_f, loc, look, lens, fstop, focus=None, roll=0.0):
    f = t_or_f if isinstance(t_or_f, int) else F(t_or_f)
    CAM.location = loc
    q = look_q(loc, look)
    if roll:
        q = q @ Quaternion((0, 0, 1), roll)
    CAM.rotation_quaternion = q
    CAM.keyframe_insert('location', frame=f)
    CAM.keyframe_insert('rotation_quaternion', frame=f)
    cam_data.lens = lens
    cam_data.dof.aperture_fstop = fstop
    cam_data.dof.focus_distance = focus or (Vector(look) - Vector(loc)).length
    for p in ('lens',):
        cam_data.keyframe_insert(p, frame=f)
    cam_data.dof.keyframe_insert('aperture_fstop', frame=f)
    cam_data.dof.keyframe_insert('focus_distance', frame=f)

def shot(n, A, B, lens=(28, 28), fstop=(2.8, 2.8), mids=(), focus=(None, None), roll=(0.0, 0.0), vol=6.0, exposure=0.0):
    """Camera from framing A=(loc, look) to B over shot n; mids = [(t, loc, look, lens)]; hard cut at the end."""
    t0, t1 = SH[n]
    cam_key(F(t0), A[0], A[1], lens[0], fstop[0], focus[0], roll[0])
    for (tm, lm, km, ln) in mids:
        cam_key(F(tm), lm, km, ln, fstop[0])
    cam_key(F(t1) - 1, B[0], B[1], lens[1], fstop[1], focus[1], roll[1])
    CUT_FRAMES.add(F(t1) - 1)
    VOLS.append([F(t0), vol])
    EXPO.append([F(t0), exposure])

def finish_camera():
    for idb in (CAM, cam_data, scene):
        for fc in fcurves(idb):
            for kp in fc.keyframe_points:
                f = int(round(kp.co.x))
                if fc.data_path in ('eevee.volumetric_end', 'view_settings.exposure'):
                    kp.interpolation = 'CONSTANT'
                elif f in CUT_FRAMES:
                    kp.interpolation = 'CONSTANT'
                else:
                    kp.interpolation = 'BEZIER'
                    kp.handle_left_type = kp.handle_right_type = 'AUTO_CLAMPED'

# ------------------------------------------------------------------ character cards
TRACKS = []
CHARS = coll('CHARACTERS')
H = {'hank': 1.6, 'dot': 1.5, 'attendant': 1.62, 'eng1': 1.62, 'eng2': 1.66, 'eng3': 1.58}

# time of day per shot: the sprite painter relights each figure to match its set
MOOD_OF = {**{n: 'golden' for n in (2, 3, 4, 5)}, **{n: 'lav' for n in (1, 6, 7, 8, 10, 11, 17, 18, 19, 20, 26, 27, 28)}, 9: 'moon', 12: 'fire', 13: 'fire', 29: 'fire',
           14: 'night', 15: 'storm', **{n: 'office' for n in (16, 22, 23, 24, 25)}, 21: 'golden', 30: 'dawn', 31: 'dawn', 32: 'dawn'}
SPRITE_LIGHT = {'golden': 'sunset', 'lav': 'lav', 'moon': 'night', 'fire': 'fire', 'night': 'night', 'storm': 'night', 'office': 'office', 'dawn': 'day'}
CARD_EMIT = {'golden': 0.92, 'lav': 0.92, 'fire': 0.95, 'night': 0.60, 'office': 0.92, 'dawn': 0.96}

def card(tid, kind, n_or_range, loc, keys, height=None, moves=(), still=False, shadow=True, emit=None, blended=False, loop=0):
    """A camera-facing 2D character. keys: [(t, {pose})] (t in seconds); moves: [(t, loc)]."""
    t0, t1 = SH[n_or_range] if isinstance(n_or_range, int) else n_or_range
    f0, f1 = F(t0), F(t1) - 1
    if loop:
        f0, f1 = 1, loop
    mood = MOOD_OF[next(n for n, (a, b) in SH.items() if a - 1e-6 <= t0 < b)]
    if loop:
        mood = 'dawn'
    fx_card = kind in ('flames', 'smokefx', 'spray')
    if emit is None:
        emit = CARD_EMIT[mood]
    keys = [(keys[0][0], {'light': 'cabin' if loop else SPRITE_LIGHT[mood], **keys[0][1]})] + list(keys[1:])
    kk = [[F(t) if t >= 0 else f0, p] for t, p in keys] or [[f0, {}]]
    tr = {'id': tid, 'kind': kind, 'f0': f0, 'f1': f1, 'keys': kk, 'still': still}
    tr['hash'] = hashlib.sha1(json.dumps(tr, sort_keys=True).encode()).hexdigest()[:12]
    TRACKS.append(tr)
    if MODE != 'build':
        return None
    h = height or H.get(kind, 1.55)
    w = h * 512 / 768
    me = bpy.data.meshes.new(tid)
    bm = bmesh.new()
    vs = [bm.verts.new(v) for v in [(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)]]
    face = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new('UVMap')
    for loop, uvc in zip(face.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[uv].uv = uvc
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(tid, me)
    ob.location = loc
    CHARS.objects.link(ob)
    con = ob.constraints.new('LOCKED_TRACK'); con.target = CAM; con.track_axis = 'TRACK_NEGATIVE_Y'; con.lock_axis = 'LOCK_Z'
    first = os.path.join(SPR, 'out', tid, f'{tid}_0001.png')
    m = bpy.data.materials.new('mat_' + tid)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    N.remove(N['Principled BSDF'])
    tex = N.new('ShaderNodeTexImage')
    img = bpy.data.images.load(first, check_existing=True)
    if not still:
        img.source = 'SEQUENCE'
        tex.image_user.frame_duration = f1 - f0 + 1
        tex.image_user.frame_start = f0
        tex.image_user.frame_offset = 0
        tex.image_user.use_auto_refresh = True
        tex.image_user.use_cyclic = bool(loop)
    tex.image = img
    tex.interpolation = 'Linear'
    em = N.new('ShaderNodeEmission'); em.name = 'EMIT'; em.inputs['Strength'].default_value = emit
    df = N.new('ShaderNodeBsdfDiffuse')
    gain = N.new('ShaderNodeMix'); gain.data_type = 'RGBA'; gain.blend_type = 'MULTIPLY'; gain.inputs[0].default_value = 1.0
    gain.inputs[7].default_value = (0.0, 0.0, 0.0, 1) if fx_card else (0.20, 0.20, 0.20, 1)
    L.new(tex.outputs['Color'], em.inputs['Color'])
    L.new(tex.outputs['Color'], gain.inputs[6]); L.new(gain.outputs[2], df.inputs['Color'])
    add = N.new('ShaderNodeAddShader'); L.new(em.outputs[0], add.inputs[0]); L.new(df.outputs[0], add.inputs[1])
    tr_ = N.new('ShaderNodeBsdfTransparent')
    mix = N.new('ShaderNodeMixShader')
    L.new(tex.outputs['Alpha'], mix.inputs['Fac']); L.new(tr_.outputs[0], mix.inputs[1]); L.new(add.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], N['Material Output'].inputs['Surface'])
    m.surface_render_method = 'BLENDED' if blended else 'DITHERED'
    try:
        m.use_transparent_shadow = True
    except Exception:
        pass
    me.materials.append(m)
    if shadow:
        bl = bpy.data.objects.new(tid + '_blob', bpy.data.meshes.new(tid + '_blob'))
        bb = bmesh.new(); bmesh.ops.create_circle(bb, cap_ends=True, segments=32, radius=0.28); bb.to_mesh(bl.data); bb.free()
        bl.data.materials.append(BLOB); bl.scale = (1.0, 0.55, 1); bl.location = (0, -0.0, 0.006)
        bl.parent = ob; CHARS.objects.link(bl)
    for (tm, lm) in moves:
        ob.location = lm; ob.keyframe_insert('location', frame=F(tm))
    show(ob, [(t0, t1)])
    return ob

BLOB = bpy.data.materials.new('blob'); BLOB.use_nodes = True
_bn = BLOB.node_tree.nodes; _bl = BLOB.node_tree.links
_bn.remove(_bn['Principled BSDF'])
_tc = _bn.new('ShaderNodeTexCoord'); _gr = _bn.new('ShaderNodeTexGradient'); _gr.gradient_type = 'SPHERICAL'
_mp = _bn.new('ShaderNodeMapping'); _mp.inputs['Scale'].default_value = (3.6, 3.6, 3.6)
_bl.new(_tc.outputs['Object'], _mp.inputs['Vector']); _bl.new(_mp.outputs['Vector'], _gr.inputs['Vector'])
_tp = _bn.new('ShaderNodeBsdfTransparent'); _bk = _bn.new('ShaderNodeBsdfDiffuse'); _bk.inputs['Color'].default_value = (0, 0, 0, 1)
_mm = _bn.new('ShaderNodeMath'); _mm.operation = 'MULTIPLY'; _mm.inputs[1].default_value = 0.55
_bl.new(_gr.outputs['Fac'], _mm.inputs[0])
_mx = _bn.new('ShaderNodeMixShader'); _bl.new(_mm.outputs[0], _mx.inputs['Fac']); _bl.new(_tp.outputs[0], _mx.inputs[1]); _bl.new(_bk.outputs[0], _mx.inputs[2])
_bl.new(_mx.outputs[0], _bn['Material Output'].inputs['Surface'])
BLOB.surface_render_method = 'BLENDED'

# pose shorthands
SEAT = {'seated': True}
ARMS_DOWN = {'armL': [0.25, 0.1], 'armR': [0.25, 0.1]}
LIGHTER_UP = {'armR': [1.0, 1.7], 'handR': 'lighter'}
CIG_UP = {'armR': [1.05, 1.95], 'handR': 'cigarette'}

# ------------------------------------------------------------------ extra props for the film
PROPS = coll('FILM_PROPS')
steel = bpy.data.materials['steel']
def sticker(name, loc, rot, size=1.0, c=PROPS):
    g = bpy.data.objects.new(name, None); g.location = loc; g.rotation_euler = rot; c.objects.link(g)
    parts = [box(name + '_plate', (0.13 * size, 0.004, 0.13 * size), (0, 0, 0), M('sticker_white', '#f6f5f1', rough=0.5), c, bevel=0.01 * size),
             cyl(name + '_ring', 0.052 * size, 0.052 * size, 0.003, (0, -0.003, 0), M('sticker_red', '#e0261d', rough=0.4), c, rot=(PI / 2, 0, 0), seg=48),
             cyl(name + '_ring_in', 0.043 * size, 0.043 * size, 0.003, (0, -0.0045, 0), M('sticker_white', '#f6f5f1'), c, rot=(PI / 2, 0, 0), seg=48),
             box(name + '_cig', (0.06 * size, 0.002, 0.012 * size), (-0.004, -0.006, 0), M('sticker_black', '#202024', rough=0.5), c, bevel=0),
             box(name + '_slash', (0.098 * size, 0.002, 0.009 * size), (0, -0.0075, 0), M('sticker_red', '#e0261d'), c, bevel=0, rot=(0, PI / 4, 0))]
    for p in parts:
        p.parent = g
    return g
sticker('door_sticker', (-0.12, -0.511, 1.31), (0, 0, PI), 1.0)
sticker('out_sticker', (60.0, (23 - 16) * 0.82 + 1.1 - 0.035, 1.34), (0, 0, 0), 1.3)
# hinged trash flap (replaces the fixed one) and a 3D cigarette for macro shots
obj('flap').hide_render = True; obj('flap_push').hide_render = True
fbm = bmesh.new(); bmesh.ops.create_cube(fbm, size=1.0)
bmesh.ops.scale(fbm, vec=Vector((0.26, 0.008, 0.14)), verts=fbm.verts); bmesh.ops.translate(fbm, vec=Vector((0, 0, -0.07)), verts=fbm.verts)
flap = bpy.data.objects.new('flap_hinged', bpy.data.meshes.new('flap_hinged')); fbm.to_mesh(flap.data); fbm.free()
flap.data.materials.append(steel); flap.location = (0.2, 0.099, 0.73); PROPS.objects.link(flap)
ptxt = text('flap_push2', 'PUSH', 0.035, (0, -0.005, -0.07), (PI / 2, 0, 0), bpy.data.materials['black_gloss'], PROPS); ptxt.parent = flap
cig = bpy.data.objects.new('cig3d', None); PROPS.objects.link(cig)
for p in (cyl('cig_paper', 0.0042, 0.0042, 0.06, (0, 0.012, 0), M('cig_paper', '#f7f5ef', rough=0.7), PROPS, rot=(PI / 2, 0, 0), seg=16),
          cyl('cig_filter', 0.0043, 0.0043, 0.022, (0, -0.029, 0), M('cig_filter', '#d99a44', rough=0.6), PROPS, rot=(PI / 2, 0, 0), seg=16),
          sphere('cig_ember', 0.0045, (0, 0.043, 0), emit_mat('ember', '#ff4a10', 22), PROPS, seg=12)):
    p.parent = cig
ember_l = point_light('ember_light', (0, 0.05, 0), 0.0, '#ff6a20', 0.01, PROPS); ember_l.parent = cig
# the rule book
book = box('rule_book', (0.34, 0.25, 0.07), (120 - 0.55, 0.4, 0.83), M('book_red', '#b3241f', rough=0.45, coat=0.4), PROPS, bevel=0.012)
btxt = text('rule_book_title', 'RULES', 0.07, (0, 0, 0.036), (0, 0, 0), M('gold', '#e8c35a', rough=0.3, metal=0.9), PROPS); btxt.parent = book
# grown signs: a parent for the main NO SMOKING sign, plus two extra copies for the side walls
sign_root = bpy.data.objects.new('sign_root', None); sign_root.location = (0, 0.542, 1.8); PROPS.objects.link(sign_root)
for o in list(bpy.data.collections['LAV_sign'].objects):
    o.parent = sign_root; o.location = o.location - Vector((0, 0.542, 1.8))
bpy.data.collections['LAV_sign'].instance_offset = (0, 0.542, 1.8)
extra = []
for i, (loc, rot) in enumerate([((-0.495, 0.05, 1.55), (0, 0, -PI / 2)), ((0.495, 0.25, 1.6), (0, 0, PI / 2))]):
    e = bpy.data.objects.new(f'sign_extra{i}', None); e.instance_type = 'COLLECTION'; e.instance_collection = bpy.data.collections['LAV_sign']
    holder = bpy.data.objects.new(f'sign_extra_holder{i}', None); holder.location = loc; holder.rotation_euler = rot
    PROPS.objects.link(holder); PROPS.objects.link(e); e.parent = holder; e.location = (0, 0, 0)
    extra.append(holder)
# hand-lit flame light (lighter) for the lighting shots
lighter_l = point_light('lighter_light', (0.15, -0.15, 1.3), 0.0, '#ff9a3a', 0.03, PROPS)
# volume noise animation (flames and smoke move)
for mname in ('flames', 'smoke', 'spray', 'clouds', 'puffs'):
    mm = bpy.data.materials.get(mname)
    if not mm:
        continue
    nz = mm.node_tree.nodes.get(mm.get('noise_node', 'Noise Texture'))
    if nz and 'W' in nz.inputs:
        d = nz.inputs['W'].driver_add('default_value').driver
        d.type = 'SCRIPTED'; d.expression = 'frame/14' if mname != 'clouds' else 'frame/200'

# ------------------------------------------------------------------ passengers (static cards in the cabin)
CX, MX, SX = 60.0, 120.0, 1000.0
ROWY = lambda n: (23 - n) * 0.82
SEAT_X = [-1.43, -0.965, -0.5, 0.5, 0.965, 1.43]
CABIN_SHOTS = [SH[3], SH[4], SH[5], SH[14], SH[21], SH[30], SH[31], SH[32]]
variants = [f'p{k}' for k in range(1, 13)]
# every passenger type is busy with something: 3-second loops
ACT = {
    'p1': [(0, {'expr': 'serious', 'armR': [0.75, 2.0], 'handR': 'phone', 'armL': [0.4, 1.4], 'pupil': [7, 6]}), (1.2, {'pupil': [9, 9], 'tilt': 0.02}), (2.0, {'expr': 'confused', 'pupil': [7, 2]})],
    'p2': [(0, {'expr': 'happy', 'armL': [0.65, 1.9], 'armR': [0.65, 1.9], 'handR': 'cup', 'pupil': [-3, 2], 'tilt': -0.02}), (1.4, {'expr': 'calm', 'armR': [0.75, 2.25], 'tilt': 0.03, 'pupil': [-9, 0]})],
    'p3': [(0, {'expr': 'happy', 'pupil': [-12, -3], 'armR': [2.2, 0.5], 'handR': 'point', 'tilt': 0.03}), (0.9, {'armR': [2.4, 0.3]}), (1.8, {'pupil': [10, 0], 'armR': [2.1, 0.6], 'tilt': -0.03})],
    'p4': [(0, {'expr': 'relaxed', 'tilt': -0.07}), (0.375, {'tilt': 0.05}), (0.75, {'tilt': -0.07}), (1.125, {'tilt': 0.05}), (1.5, {'tilt': -0.07}), (1.875, {'tilt': 0.05}), (2.25, {'tilt': -0.07}), (2.625, {'tilt': 0.05})],
    'p5': [(0, {'expr': 'calm', 'armL': [0.5, 1.7], 'armR': [0.5, 1.7], 'handL': 'book', 'pupil': [-6, 9]}), (1.6, {'pupil': [6, 9]}), (2.2, {'expr': 'amused'})],
    'p6': [(0, {'expr': 'sleep', 'tilt': 0.05, 'armL': [0.35, 1.3], 'armR': [0.35, 1.3], 'squash': 1.0}), (1.5, {'tilt': 0.11, 'squash': 1.02})],
}
ACT.update({'p7': ACT['p1'], 'p8': ACT['p5'], 'p9': [(0, {'expr': 'happy', 'armR': [1.5, 0.9], 'armL': [0.4, 1.2], 'pupil': [10, 0], 'tilt': 0.03}), (0.7, {'expr': 'proud', 'armR': [1.1, 1.4]}), (1.5, {'expr': 'happy', 'armR': [1.7, 0.7], 'tilt': -0.03}), (2.3, {'expr': 'amused'})],
            'p10': [(0, {'expr': 'happy', 'squash': 1.0, 'armL': [2.0, 0.6], 'armR': [2.0, 0.6], 'pupil': [-10, 0]}), (0.35, {'squash': 1.03}), (0.7, {'squash': 0.97, 'armL': [1.5, 1.0]}), (1.05, {'squash': 1.03, 'pupil': [10, 0]}), (1.4, {'squash': 0.97}), (2.2, {'squash': 1.03})],
            'p11': [(0, {'expr': 'sideeye', 'pupil': [14, 0], 'crossed': True, 'tilt': 0.02}), (1.4, {'expr': 'serious', 'pupil': [14, 2]}), (2.2, {'expr': 'sideeye'})], 'p12': [(0, {'expr': 'sleep', 'tilt': -0.08}), (1.5, {'tilt': -0.13, 'squash': 1.02})]})
for v in variants:
    act = ACT[v]; first = {'seated': True, **act[0][1]}
    base = {'expr': 'calm', 'pupil': [0, 0], 'tilt': 0, 'squash': 1}
    first = {**base, **first}
    card(f'pass_{v}', v, (0.0, END), (0, 0, -50), [(-1, first)] + [(t, p) for t, p in act[1:]] + [(3.0, first)], loop=90)
SEATED = {}
if MODE == 'build':
    for n in range(18, 30):
        for sx in SEAT_X:
            if (n == 23 and sx == -0.5) or (19 <= n <= 22 and sx in (-0.5, -0.965)):
                continue   # Hank's seat and the sight line to it
            if R.random() < 0.10 or (n in (20, 21) and sx in (-0.5, -0.965)):
                continue
            ix = SEAT_X.index(sx)      # the least-used face that nobody within two rows or seats is wearing
            near = {q for (m, j), q in SEATED.items() if abs(m - n) <= 2 and abs(j - ix) <= 2}
            v = min((q for q in variants if q not in near), key=lambda q: (sum(1 for w_ in SEATED.values() if w_ == q), (variants.index(q) * 7 + n * 5 + ix) % 12), default=variants[(n + ix) % 12])
            SEATED[(n, ix)] = v
            src = obj(f'pass_{v}')
            o = src.copy(); o.data = src.data; o.animation_data_clear(); o.name = f'pax_{n}_{sx}'
            o.location = (CX + sx, ROWY(n) - 0.02, 0.0); CHARS.objects.link(o)
            o.scale = (0.97 + R.random() * 0.06,) * 3
            show(o, CABIN_SHOTS)
            for ch in src.children:
                b2 = ch.copy(); b2.parent = o; CHARS.objects.link(b2)
    for v in variants:
        obj(f'pass_{v}').hide_render = True
        for fc in fcurves(obj(f'pass_{v}')):
            obj(f'pass_{v}').animation_data.action = None

# ------------------------------------------------------------------ objects hidden per shot
DOOR = ['lav_door', 'door_lock', 'door_handle', 'ashtray_housing', 'ashtray_inner', 'ashtray_lid', 'door_sticker']
DOOR += [o.name for o in bpy.data.objects if o.name.startswith(('door_upper', 'door_p', 'door_screw', 'door_label', 'door_hook', 'door_coat')) and o.name not in DOOR]
CABINET = ['cabinet_front', 'cabinet_body', 'flap_hinged']
door_out_shots = [6, 8, 13, 20]
xray_shots = [11, 12, 13, 29]
for name in DOOR:
    hide_in(obj(name), W_ranges(*door_out_shots))
for name in CABINET:
    hide_in(obj(name), W_ranges(*xray_shots))
for o in list(bpy.data.objects):           # the toilet stood between the camera and the bin
    if o.name.startswith('toilet') or o.name.startswith('kick'):
        hide_in(o, W_ranges(11, 29))
hide_in(extra[1], W_ranges(12, 27))          # the back of the side-wall sign covered Hank

# ================================================================== SHOTS
# 1  macro on the door ashtray under the NO SMOKING sticker; the lid flips open on "ashtrays"
shot(1, ((0.02, 0.50, 1.36), (0.02, -0.5, 1.19)), ((-0.02, 0.06, 1.25), (-0.10, -0.5, 1.19)), lens=(25, 40), fstop=(4.0, 2.8),
     mids=[(W(0, 'need') - 0.05, (0.0, 0.44, 1.34), (0.0, -0.5, 1.19), 27)])
_a = W(0, 'ashtrays')
# he is already up to something on frame 1: puff, swagger, spots the sign, jumps, hides it, whistles, then ducks out
_NC = {'handR': None, 'smoke': 0.0}
card('hank_s01', 'hank', 1, (0.21, -0.30, 0.0), [
    (-1, {'expr': 'proud', 'pupil': [0, 0], 'armR': [1.25, 1.75], 'handR': 'cigarette', 'smoke': 1.0, 'armL': [0.9, 1.7], 'tilt': -0.10, 'squash': 0.93}),
    (0.10, {'tilt': 0.05, 'squash': 1.03, 'armR': [1.05, 2.15]}), (0.22, {'expr': 'relaxed', 'squash': 0.99, 'tilt': 0.02}), (0.38, {'expr': 'smug', 'pupil': [2, -2], 'tilt': -0.05, 'armR': [1.35, 1.45]}),
    (0.52, {'expr': 'sideeye', 'pupil': [15, -4], 'tilt': 0.02, 'squash': 0.97}), (0.64, {'expr': 'sideeye', 'pupil': [16, -6], 'squash': 0.90}),
    (0.72, {'expr': 'shock', 'pupil': [15, -6], 'squash': 1.035, 'tilt': -0.13, 'armL': [2.3, 0.5], 'armR': [1.9, 0.9], 'sweat': 1.0}), (0.84, {'squash': 1.02, 'tilt': -0.09}),
    (0.98, {'expr': 'panic', 'pupil': [-8, 0], 'tilt': 0.07, 'squash': 0.97, 'armR': [0.9, 0.4]}), (1.10, {**_NC, 'armR': [0.15, -0.5], 'armL': [0.4, 0.5], 'pupil': [8, 0], 'tilt': -0.04}),
    (1.24, {'expr': 'innocent', 'pupil': [-2, -12], 'notes': 1.0, 'squash': 1.03, 'tilt': 0.05, 'sweat': 0.5}), (1.50, {'tilt': -0.05, 'squash': 0.98}), (1.76, {'tilt': 0.05, 'squash': 1.02}),
    (_a - 0.20, {'expr': 'sideeye', 'pupil': [15, 8], 'notes': 0.0, 'tilt': 0.02, 'squash': 0.95}), (_a + 0.10, {'expr': 'sideeye', 'squash': 0.92}),
    (_a + 0.18, {'expr': 'shock', 'pupil': [14, 8], 'tilt': -0.12, 'squash': 1.035, 'armL': [2.2, 0.4], 'armR': [2.0, 0.6]}), (_a + 0.34, {'squash': 1.0})],
    moves=[(0.0, (0.25, -0.30, -0.03)), (0.12, (0.20, -0.30, 0.0)), (0.66, (0.20, -0.30, 0.0)), (0.76, (0.235, -0.30, 0.085)), (0.90, (0.225, -0.30, 0.0)), (_a + 0.12, (0.21, -0.30, 0.0)), (_a + 0.22, (0.25, -0.30, 0.075)), (_a + 0.36, (0.27, -0.30, 0.0)), (_a + 0.62, (0.62, -0.30, -0.06))], shadow=False)
if MODE == 'build':
    obj('hank_s01').visible_shadow = False      # his flat card threw a ruler-straight edge across the door
lid = obj('ashtray_lid')
key(lid, 'rotation_euler', (0, 0, 0), 1); key(lid, 'rotation_euler', (0, 0, 0), W(0, 'ashtrays') - 0.05)
key(lid, 'rotation_euler', (1.25, 0, 0), W(0, 'ashtrays') + 0.25); key(lid, 'rotation_euler', (1.15, 0, 0), W(0, 'ashtrays') + 0.4)
key(lid, 'rotation_euler', (1.15, 0, 0), SH[1][1] - 0.04); key(lid, 'rotation_euler', (0, 0, 0), SH[1][1])

# 2  the airliner above the clouds ("Smoking's banned since 2000")
shot(2, ((SX - 30, 22, 7), (SX, 2, 0)), ((SX - 25, 8, 4.5), (SX, -1, 0)), lens=(32, 32), fstop=(16, 16), vol=900)
for nm in ['cloud_root']:
    o = obj(nm); y0 = o.location.y
    o.location.y = y0; o.keyframe_insert('location', index=1, frame=1)
    o.location.y = y0 - 9 * END; o.keyframe_insert('location', index=1, frame=F(END))
    for fc in fcurves(o):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'

# 3  down the aisle to Hank in row 23
shot(3, ((CX + 0.18, 3.1, 1.45), (CX - 0.45, 0.0, 0.95)), ((CX + 0.02, 1.05, 1.27), (CX - 0.5, -0.05, 1.02)), lens=(26, 35), fstop=(2.8, 2.2))
card('hank_s03', 'hank', 3, (CX - 0.5, -0.02, 0.0), [
    (-1, {**SEAT, 'expr': 'smug', 'pupil': [-6, 4], 'armL': [0.8, 1.9], 'handL': 'cigarette', 'armR': [0.3, 0.6]}),
    (W(1, 'hank') + 0.2, {'expr': 'proud'}), (W(1, 'row'), {'expr': 'smug', 'armL': [1.0, 2.0]})], shadow=False)

# 4  the seatbelt sign goes off
shot(4, ((CX + 0.10, 0.92, 1.16), (CX - 0.56, 0.0, 1.32)), ((CX - 0.68, -0.05, 1.4), (CX - 1.0, -0.2, 1.68)), lens=(26, 46), fstop=(3.5, 2.8),
     mids=[(W(2, 'seatbelt') - 0.12, (CX + 0.02, 0.84, 1.16), (CX - 0.58, 0.0, 1.36), 27), (W(2, 'goes') + 0.05, (CX - 0.62, 0.02, 1.38), (CX - 1.0, -0.2, 1.68), 44)])
belt = obj('seatbelt_icon').data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
belt.default_value = 6; belt.keyframe_insert('default_value', frame=1); belt.keyframe_insert('default_value', frame=F(W(2, 'off')))
belt.default_value = 0; belt.keyframe_insert('default_value', frame=F(W(2, 'off')) + 1)
card('hank_s04', 'hank', 4, (CX - 0.5, -0.02, 0.0), [(-1, {**SEAT, 'expr': 'smug', 'pupil': [10, -14], 'armL': [0.8, 1.9], 'handL': 'cigarette'}),
                                                    (W(2, 'off'), {'expr': 'proud', 'pupil': [12, -16]})], shadow=False)

# 5  he's in the bathroom, door locked (OCCUPIED)
FY = (23 - 16) * 0.82 + 1.1
shot(5, ((CX - 0.3, 3.4, 1.42), (CX + 0.45, FY, 1.0)), ((CX + 0.7, FY - 0.45, 1.08), (CX + 0.8, FY - 0.06, 1.05)), lens=(26, 45), fstop=(2.8, 2.0),
     mids=[(S(3) + 0.95, (CX - 0.15, 4.6, 1.35), (CX + 0.5, FY, 1.05), 30)])
card('hank_s05', 'hank', (SH[5][0], S(3) + 0.85), (CX + 0.1, 5.6, 0.0), [(-1, {'expr': 'sideeye', 'pupil': [-12, 0], 'legL': [0.5, -0.6], 'legR': [-0.1, 0.5]}), (SH[5][0] + 0.22, {'legL': [-0.1, 0.5], 'legR': [0.5, -0.6]}), (SH[5][0] + 0.44, {'legL': [0.5, -0.6], 'legR': [-0.1, 0.5]}), (SH[5][0] + 0.66, {'legL': [-0.1, 0.5], 'legR': [0.5, -0.6]}), (SH[5][0] + 0.8, {'expr': 'determined', 'tilt': 0.12, 'armL': [0.9, 0.4], 'armR': [0.7, 0.4]})],
     moves=[(SH[5][0], (CX + 0.1, 5.6, 0.0)), (S(3) + 0.8, (CX + 0.55, FY - 0.25, 0.0))])
vac, occ = obj('occ_vacant'), obj('occ_occupied')
show(occ, [(W(3, 'locked'), END)]); hide_in(vac, [(W(3, 'locked'), END)])

# 6  and he lights up anyway (inside, NO SMOKING sign behind him)
shot(6, ((0.06, -1.5, 1.42), (0.0, 0.2, 1.38)), ((0.05, -1.08, 1.4), (0.0, 0.2, 1.4)), lens=(30, 34), fstop=(2.8, 2.8))
tl = W(4, 'lights')
card('hank_s06', 'hank', 6, (0.0, 0.02, 0.0), [(-1, {'expr': 'smug', 'armR': [0.3, 0.2], 'armL': [0.3, 0.2]}),
                                              (tl - 0.25, {**LIGHTER_UP, 'flame': 0}), (tl, {'flame': 1.0}),
                                              (tl + 0.45, {'expr': 'relaxed', 'smoke': 1.0, 'flame': 0, 'handR': None, 'armR': [0.4, 0.3]})])
lighter_l.location = (0.18, -0.12, 1.25)
for t, e in [(1.0, 0), (tl - 0.02, 0), (tl, 25), (tl + 0.1, 18), (tl + 0.2, 27), (tl + 0.4, 0)]:
    lighter_l.data.energy = e; lighter_l.data.keyframe_insert('energy', frame=F(t) if t > 1 else 1)

# 7  then somebody knocks (door shakes, Hank freezes)
shot(7, ((0.32, 0.46, 1.48), (-0.05, -0.52, 1.2)), ((0.28, 0.36, 1.45), (-0.05, -0.52, 1.18)), lens=(22, 24), fstop=(2.8, 2.8))
door = obj('lav_door'); y0 = door.location.y
for i, tk in enumerate([W(5, 'knocks'), W(5, 'knocks') + 0.2, W(5, 'knocks') + 0.4]):
    door.location.y = y0; door.keyframe_insert('location', index=1, frame=F(tk) - 1)
    door.location.y = y0 + 0.012; door.keyframe_insert('location', index=1, frame=F(tk))
    door.location.y = y0; door.keyframe_insert('location', index=1, frame=F(tk) + 2)
card('hank_s07', 'hank', 7, (0.15, -0.12, 0.0), [(-1, {'expr': 'relaxed', 'smoke': 1.0}), (W(5, 'knocks') + 0.05, {'expr': 'shock', 'sweat': 0.6, 'squash': 1.04}),
                                                (W(5, 'knocks') + 0.5, {'expr': 'panic', 'sweat': 1.0, 'squash': 1.0})])

# 8  panic: the camera whips around Hank
t0, t1 = SH[8]
# three quick swings while pushing in; the arc stays inside the doorway so the walls always fill the frame
orbit = []
for i, (deg, rad, hgt) in enumerate([(-103, 1.52, 1.50), (-78, 1.44, 1.38), (-101, 1.36, 1.46), (-79, 1.26, 1.34), (-98, 1.16, 1.42), (-88, 1.02, 1.32)]):
    a = math.radians(deg)
    orbit.append((t0 + (t1 - t0) * i / 5, (rad * math.cos(a), rad * math.sin(a), hgt), (0, 0, 1.24)))
shot(8, (orbit[0][1], orbit[0][2]), (orbit[-1][1], orbit[-1][2]), lens=(26, 26), fstop=(3.5, 3.5), mids=[(t, l, k, 26) for t, l, k in orbit[1:-1]], roll=(0.07, -0.05))
pk = [(-1, {'expr': 'panic', 'sweat': 1.0, 'smoke': 1.0, 'armL': [2.4, 0.5], 'armR': [2.6, 0.3]})]
for i in range(8):
    tm = t0 + 0.28 * (i + 1)
    pk.append((tm, {'armL': [2.6, 0.3] if i % 2 else [1.6, 0.9], 'armR': [1.5, 1.0] if i % 2 else [2.7, 0.2], 'tilt': 0.08 if i % 2 else -0.08}))
card('hank_s08', 'hank', 8, (0.0, 0.0, 0.0), pk)

# 9  ...at 35,000 feet? (low front angle, label added in the edit)
shot(9, ((SX + 15, 36, -5), (SX, 8, 1)), ((SX + 12, 29, -3.5), (SX, 6, 1)), lens=(26, 28), fstop=(16, 16), vol=900)

# 10 the trash bin: the cigarette is pushed through the flap
shot(10, ((0.34, -0.36, 0.64), (0.2, 0.1, 0.66)), ((0.28, -0.2, 0.65), (0.2, 0.1, 0.66)), lens=(40, 45), fstop=(2.0, 2.0))
tb = W(7, 'bin')
show(cig, [SH[10], SH[11], SH[28], SH[29]])
key(cig, 'location', (0.2, -0.06, 0.66), SH[10][0]); key(cig, 'rotation_euler', (0, 0, 0), SH[10][0])
key(cig, 'location', (0.2, -0.02, 0.66), tb - 0.25); key(cig, 'location', (0.2, 0.16, 0.66), tb + 0.15)
key(flap, 'rotation_euler', (0, 0, 0), 1); key(flap, 'rotation_euler', (0, 0, 0), tb - 0.12)
key(flap, 'rotation_euler', (-0.9, 0, 0), tb + 0.08); key(flap, 'rotation_euler', (0, 0, 0), tb + 0.5)
ember_l.data.energy = 0.6; ember_l.data.keyframe_insert('energy', frame=1)

# 11 full of paper towels (x-ray: cabinet front removed); the cigarette lands
shot(11, ((0.26, -0.48, 0.82), (0.2, 0.33, 0.5)), ((0.23, -0.33, 0.76), (0.2, 0.33, 0.5)), lens=(30, 34), fstop=(2.8, 2.8))
key(cig, 'location', (0.2, 0.3, 0.74), SH[11][0]); key(cig, 'rotation_euler', (0.6, 0.3, 0), SH[11][0])
key(cig, 'location', (0.21, 0.33, 0.6), W(7, 'paper')); key(cig, 'rotation_euler', (1.3, 0.5, 0.2), W(7, 'paper'))

# 12 ten minutes later, the bin's on fire (wide cutaway)
shot(12, ((1.62, -0.25, 1.3), (0.0, 0.12, 0.9)), ((1.25, -0.12, 1.12), (0.05, 0.2, 0.75)), lens=(22, 26), fstop=(4, 4))
fire, smoke, spray = obj('fire_vol'), obj('smoke_vol'), obj('spray_vol')
tf = W(8, 'fire')
for o in (fire, smoke, spray):   # volumes overlapping the vanity are culled in this build: effects are 2D cards instead
    o.hide_render = True
card('fx_smoke12', 'smokefx', (SH[12][0], SH[13][1]), (0.15, 0.25, 0.55), [(-1, {'k': 0.2}), (tf, {'k': 0.7}), (SH[13][1], {'k': 1.0})], height=1.5, shadow=False, emit=0.9, blended=True)
card('fx_fire12', 'flames', (tf - 0.1, W(9, 'two')), (0.2, 0.3, 0.3), [(-1, {'k': 0.15}), (tf + 0.35, {'k': 1.0}), (W(9, 'two') - 0.3, {'k': 1.0}), (W(9, 'two'), {'k': 0.1})],
     height=0.75, shadow=False, emit=1.6, blended=True)
card('fx_fire29', 'flames', (SH[29][0] + 0.6, SH[29][1]), (0.2, 0.3, 0.32), [(-1, {'k': 0.1}), (SH[29][1], {'k': 0.6})], height=0.6, shadow=False, emit=1.6, blended=True)
fl = obj('fire_light')
for t in [x / 10 for x in range(int(tf * 10) - 2, int(W(9, 'two') * 10) + 2)]:
    fl.data.energy = 0 if t < tf - 0.1 or t > W(9, 'two') else 18 + 10 * math.sin(t * 37) + 6 * math.sin(t * 91)
    fl.data.keyframe_insert('energy', frame=F(t))

# 13 the crew empties two extinguishers (attendant at the open door)
shot(13, ((-1.7, -0.3, 1.38), (0.0, -0.42, 1.0)), ((-1.45, -0.32, 1.32), (0.0, -0.38, 0.95)), lens=(20, 22), fstop=(4, 4))
card('att_s13', 'attendant', 13, (0.05, -0.82, 0.0), [(-1, {'expr': 'determined', 'armR': [1.25, 0.2], 'handR': 'extinguisher', 'armL': [1.0, 0.5]}),
                                                      (W(9, 'two'), {'expr': 'angry'})])
card('fx_spray13', 'spray', (W(9, 'empties') - 0.05, SH[13][1]), (0.05, -0.25, 0.35), [(-1, {'k': 0.3}), (W(9, 'empties') + 0.4, {'k': 1.0})],
     height=1.3, shadow=False, emit=1.1, blended=True)

# 14 while Hank acts surprised (back in his seat, whistling)
shot(14, ((CX + 0.38, 1.45, 1.36), (CX - 0.5, 0.0, 1.05)), ((CX + 0.18, 0.92, 1.26), (CX - 0.5, -0.05, 1.1)), lens=(32, 40), fstop=(2.2, 2.0))
card('hank_s14', 'hank', 14, (CX - 0.5, -0.02, 0.0), [(-1, {**SEAT, 'expr': 'innocent', 'notes': 1.0, 'pupil': [0, -10]}),
                                                      (W(9, 'surprised'), {'expr': 'shock', 'notes': 0.0, 'pupil': [0, 0], 'armL': [1.2, 1.6], 'armR': [1.2, 1.6]})],
     shadow=False)

# 15 bin fires have brought planes down before (ominous, darker)
shot(15, ((SX + 7, -32, -3.5), (SX, 0, 0.5)), ((SX + 5.5, -26, -2.6), (SX, 2, 0.5)), lens=(24, 26), fstop=(16, 16), vol=900, exposure=-0.15)
roll = obj('fuselage')

# 16 so the rules get tougher: the rule book slams down
shot(16, ((MX - 0.65, -0.95, 0.98), (MX + 0.1, 0.55, 0.92)), ((MX - 0.55, -0.7, 0.95), (MX + 0.1, 0.55, 0.9)), lens=(26, 30), fstop=(2.8, 2.8))
tt = W(11, 'tougher')
show(book, [(SH[16][0], SH[24][1])])
key(book, 'location', (MX - 0.55, 0.4, 1.6), SH[16][0]); key(book, 'location', (MX - 0.55, 0.4, 1.6), tt - 0.25)
key(book, 'location', (MX - 0.55, 0.4, 0.825), tt); key(book, 'location', (MX - 0.55, 0.4, 0.86), tt + 0.08); key(book, 'location', (MX - 0.55, 0.4, 0.825), tt + 0.16)
card('eng2_s16', 'eng2', 16, (MX + 0.35, 1.25, 0.0), [(-1, {'expr': 'angry', 'armR': [2.4, 0.3], 'handR': 'fist', 'armL': [0.4, 0.3]}),
                                                      (tt, {'armR': [1.2, 0.5], 'anger': 1.0})])
card('eng1_s16', 'eng1', 16, (MX - 1.1, 1.35, 0.0), [(-1, {'expr': 'serious', 'crossed': True})])

# 17 bigger signs (they grow, and copies pop onto the side walls)
shot(17, ((0.0, -0.35, 1.48), (0.0, 0.55, 1.68)), ((0.0, -0.22, 1.5), (0.0, 0.55, 1.7)), lens=(18, 18), fstop=(4, 4))
tg = W(12, 'bigger')
sign_root.scale = (1, 1, 1); sign_root.keyframe_insert('scale', frame=1); sign_root.keyframe_insert('scale', frame=F(tg))
sign_root.scale = (2.6,) * 3; sign_root.keyframe_insert('scale', frame=F(tg + 0.18))
sign_root.scale = (2.2,) * 3; sign_root.keyframe_insert('scale', frame=F(tg + 0.32))
sign_root.location.z = 1.8; sign_root.keyframe_insert('location', index=2, frame=F(tg))
sign_root.location.z = 1.72; sign_root.keyframe_insert('location', index=2, frame=F(tg + 0.2))
for i, h in enumerate(extra):
    pop(h, W(12, 'signs') + 0.12 * i, base=0.7)

# 18 smoke detectors (one pops onto the ceiling, LED blinking)
shot(18, ((0.05, -0.02, 1.55), (0.25, -0.2, 2.08)), ((0.12, -0.08, 1.68), (0.25, -0.2, 2.08)), lens=(30, 34), fstop=(2.8, 2.8))
det_root = bpy.data.objects.new('det_root', None); det_root.location = (0.25, -0.2, 2.09); PROPS.objects.link(det_root)
for o in list(bpy.data.collections['LAV_detector'].objects):
    o.parent = det_root; o.location = o.location - Vector((0.25, -0.2, 2.09))
pop(det_root, W(12, 'detectors') + 0.1)
led = bpy.data.materials['led_red'].node_tree.nodes['Emission'].inputs['Strength']
for i in range(int(END * 2)):
    led.default_value = 25 if i % 2 == 0 else 0
    led.keyframe_insert('default_value', frame=F(i * 0.5))

# 19 a $2,000 fine just for touching one (the real placard text)
shot(19, ((-0.02, -0.25, 1.73), (-0.5, -0.25, 1.72)), ((-0.12, -0.25, 1.72), (-0.5, -0.25, 1.72)), lens=(42, 48), fstop=(2.8, 2.8))
pop(obj('placard'), SH[19][0] - 0.3); obj('placard_text').parent = obj('placard'); obj('placard_text').location = (0.005, 0, 0)

# 20 Hank smokes anyway (giant signs, detector blinking)
shot(20, ((0.0, -1.35, 1.45), (0.0, 0.2, 1.5)), ((0.0, -1.1, 1.45), (0.0, 0.2, 1.5)), lens=(24, 26), fstop=(2.8, 2.8))
card('hank_s20', 'hank', 20, (0.0, 0.0, 0.0), [(-1, {'expr': 'relaxed', 'smoke': 1.0, 'pupil': [6, -6]}), (W(13, 'anyway'), {'expr': 'smug', 'cough': 0.8})])

# 21 there's always a Hank (side-eye to camera)
shot(21, ((CX + 0.45, 1.05, 1.32), (CX - 0.5, -0.02, 1.12)), ((CX + 0.38, 0.9, 1.3), (CX - 0.5, -0.02, 1.13)), lens=(26, 28), fstop=(2.0, 2.0))
card('hank_s21', 'hank', 21, (CX - 0.5, -0.02, 0.0), [(-1, {**SEAT, 'expr': 'sideeye', 'pupil': [16, 2], 'smoke': 0.0}), (W(13, 'hank', 2), {'expr': 'smug', 'pupil': [16, 2]})], shadow=False)

# 22 engineers arguing; 23 quiet Dot raises her hand
shot(22, ((MX - 1.7, -1.3, 1.32), (MX + 0.5, 1.0, 1.0)), ((MX - 1.45, -1.05, 1.3), (MX + 0.5, 1.0, 1.02)), lens=(26, 28), fstop=(4, 4))
card('eng1_s22', 'eng1', (SH[22][0], SH[23][1]), (MX - 0.6, 1.3, 0.0), [(-1, {'expr': 'yelling', 'armL': [2.2, 0.4], 'armR': [1.4, 0.8], 'anger': 0.8}),
                                                                      (SH[22][0] + 0.6, {'armL': [1.4, 0.8], 'armR': [2.3, 0.4]}),
                                                                      (SH[22][0] + 1.2, {'armL': [2.3, 0.3], 'armR': [1.3, 0.9]}),
                                                                      (W(14, 'dot'), {'expr': 'confused', 'anger': 0.0, 'armL': [0.4, 0.3], 'armR': [0.4, 0.3]})])
card('eng2_s22', 'eng2', (SH[22][0], SH[23][1]), (MX + 0.4, 1.3, 0.0), [(-1, {'expr': 'angry', 'armR': [2.4, 0.3], 'handR': 'point', 'anger': 1.0}),
                                                                      (SH[22][0] + 0.9, {'armR': [1.6, 0.4]}),
                                                                      (W(14, 'dot'), {'expr': 'confused', 'anger': 0.0, 'armR': [0.4, 0.3], 'handR': None})])
card('eng3_s22', 'eng3', (SH[22][0], SH[23][1]), (MX - 0.3, -0.5, 0.0), [(-1, {'expr': 'yelling', 'armL': [2.0, 0.6], 'armR': [2.0, 0.6]}),
                                                                       (W(14, 'dot'), {'expr': 'confused', 'armL': [0.4, 0.3], 'armR': [0.4, 0.3]})])
card('dot_s22', 'dot', (SH[22][0], SH[25][1]), (MX + 1.85, 0.5, 0.0), [(-1, {'expr': 'calm', 'armL': [0.3, 0.3], 'armR': [0.3, 0.3]}),
                                                                     (W(14, 'says'), {'armR': [2.7, 0.1], 'expr': 'calm'}),
                                                                     (SH[24][0] + 0.2, {'armR': [1.3, 1.0], 'handR': 'ashtray'}),
                                                                     (W(15, 'ashtray'), {'armR': [1.2, 0.6], 'handR': None, 'expr': 'amused'})])
shot(23, ((MX + 0.3, -0.35, 1.28), (MX + 1.85, 0.5, 1.15)), ((MX + 0.9, 0.0, 1.22), (MX + 1.85, 0.5, 1.15)), lens=(40, 55), fstop=(2.0, 1.8))

# 24 "put an ashtray in every bathroom": the tiny ashtray lands on the blueprint
shot(24, ((MX - 0.2, -0.3, 1.4), (MX - 0.15, 0.35, 0.79)), ((MX - 0.18, -0.12, 1.22), (MX - 0.1, 0.33, 0.79)), lens=(32, 40), fstop=(2.8, 2.8))
mini = obj('mini_ashtray'); pop(mini, W(15, 'ashtray') + 0.05)

# 25 "An ashtray." shocked engineers
shot(25, ((MX - 0.55, -0.35, 1.28), (MX - 0.6, 1.3, 1.2)), ((MX - 0.58, 0.1, 1.25), (MX - 0.6, 1.3, 1.2)), lens=(40, 55), fstop=(2.0, 2.0))
card('eng1_s25', 'eng1', 25, (MX - 0.6, 1.3, 0.0), [(-1, {'expr': 'shock', 'sweat': 0.8, 'armL': [0.6, 1.4], 'armR': [0.6, 1.4]})])
card('eng3_s25', 'eng3', 25, (MX - 1.3, 1.6, 0.0), [(-1, {'expr': 'shock', 'pupil': [10, 0]})])

# 26 "On a plane where smoking's illegal": the sticker and the ashtray together (callback to the hook)
shot(26, ((0.28, 0.12, 1.28), (-0.12, -0.5, 1.24)), ((-0.3, 0.05, 1.26), (-0.12, -0.5, 1.24)), lens=(38, 40), fstop=(2.0, 2.0))

# 27 because Hank's going to smoke no matter what (from the side wall)
shot(27, ((1.55, 0.2, 1.45), (0.0, 0.0, 1.32)), ((1.3, 0.12, 1.42), (0.0, 0.0, 1.35)), lens=(30, 34), fstop=(2.8, 2.8))
tl2 = W(17, 'going')
card('hank_s27', 'hank', 27, (-0.05, 0.0, 0.0), [(-1, {'expr': 'sideeye', **LIGHTER_UP, 'pupil': [14, 0]}), (tl2, {'flame': 1.0}),
                                                (tl2 + 0.5, {'smoke': 1.0, 'flame': 0, 'handR': None, 'armR': [0.4, 0.3], 'expr': 'relaxed'})])

# 28 ...he drops it in a metal box: cigarette into the ashtray, lid closes on "box"
shot(28, ((0.12, -0.02, 1.24), (-0.12, -0.48, 1.12)), ((0.04, -0.15, 1.2), (-0.12, -0.48, 1.12)), lens=(48, 55), fstop=(1.8, 1.8))
to = SH[28][0]; tbx = W(18, 'box')
key(lid, 'rotation_euler', (0, 0, 0), to); key(lid, 'rotation_euler', (1.2, 0, 0), to + 0.35)
key(lid, 'rotation_euler', (1.2, 0, 0), tbx - 0.1); key(lid, 'rotation_euler', (0, 0, 0), tbx + 0.12)
key(cig, 'location', (-0.05, -0.2, 1.22), to); key(cig, 'rotation_euler', (0.3, 0, 0.4), to)
key(cig, 'location', (-0.12, -0.46, 1.14), W(18, 'drops') + 0.25); key(cig, 'rotation_euler', (0.9, 0, 0.3), W(18, 'drops') + 0.25)
key(cig, 'location', (-0.12, -0.49, 1.1), tbx - 0.1)

# 29 ...than a bin full of paper (x-ray bin, smouldering)
shot(29, ((0.3, -0.42, 0.78), (0.2, 0.33, 0.5)), ((0.26, -0.3, 0.72), (0.2, 0.33, 0.5)), lens=(30, 34), fstop=(2.8, 2.8))
key(cig, 'location', (0.21, 0.33, 0.6), SH[29][0]); key(cig, 'rotation_euler', (1.3, 0.5, 0.2), SH[29][0])

# 30 so the law still says every plane bathroom needs one (outside ashtray, pull back)
shot(30, ((CX + 0.08, FY - 0.42, 1.14), (CX + 0.05, FY - 0.05, 1.12)), ((CX - 0.15, FY - 2.6, 1.55), (CX + 0.25, FY, 1.1)), lens=(50, 28), fstop=(2.0, 2.8))

# 31 the ashtray's not for Hank (deadpan); 32 it's for everyone else on the plane (rise over the cabin)
shot(31, ((CX + 0.55, 0.75, 1.3), (CX - 0.5, -0.02, 1.12)), ((CX + 0.48, 0.65, 1.28), (CX - 0.5, -0.02, 1.12)), lens=(28, 30), fstop=(2.0, 2.0))
card('hank_s31', 'hank', 31, (CX - 0.5, -0.02, 0.0), [(-1, {**SEAT, 'expr': 'sideeye', 'pupil': [16, 2]}), (W(20, 'hank') + 0.1, {'expr': 'deflated'})], shadow=False)
shot(32, ((CX, 2.6, 1.42), (CX, -4.0, 0.95)), ((CX, 4.6, 2.08), (CX, -6.0, 0.55)), lens=(20, 20), fstop=(4, 4))
card('hank_s32', 'hank', 32, (CX - 0.5, -0.02, 0.0), [(-1, {**SEAT, 'expr': 'deflated'})], shadow=False)

exec(open(os.path.join(HERE, 'moods.py'), encoding='utf-8').read())   # sun, moon, lamps, storm, fire per shot
finish_camera()
scene['vol_ranges'] = json.dumps(sorted(VOLS))
scene['expo_ranges'] = json.dumps(sorted(EXPO))

# ------------------------------------------------------------------ output
json.dump(TRACKS, open(os.path.join(SPR, 'tracks.json'), 'w'), indent=0)
print(f'TRACKS {len(TRACKS)}  SHOTS {len(SH)}  frames {scene.frame_end}')
json.dump({str(k): v for k, v in SH.items()}, open(os.path.join(PROJ, 'shots.json'), 'w'), indent=1)
if MODE == 'build':
    scene.render.filepath = os.path.join(PROJ, 'frames', '')
    scene.render.image_settings.file_format = 'PNG'
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'film.blend'))
    bpy.ops.file.make_paths_relative()          # so the same file renders on Linux
    for im in bpy.data.images:
        im.filepath = im.filepath.replace('\\', '/')
    bpy.ops.wm.save_mainfile()
    print('SAVED film.blend')
