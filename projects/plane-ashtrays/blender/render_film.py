"""Render the film (or check frames) from film.blend.
    blender -b film.blend -P render_film.py -- stills <pct> <samples> <frame> [frame ...]   -> ../check/fNNNN.png
    blender -b film.blend -P render_film.py -- anim <start> <end> [pct] [samples] [outdir]   -> ../<outdir or frames>/NNNN.png
Frames that already exist are skipped in anim mode, so an interrupted render resumes where it stopped."""
import json
import os
import sys
import time

import bpy

scene = bpy.context.scene
if os.environ.get('LITE'):
    # 2 GB GPUs (MX250): the full volume grid and shadow pool fill VRAM and each frame crawls.
    scene.eevee.volumetric_tile_size = '8'
    scene.eevee.volumetric_samples = 32
    scene.eevee.shadow_pool_size = '512'
args = sys.argv[sys.argv.index('--') + 1:]
mode = args[0]
PROJ = os.path.abspath(os.path.join(os.path.dirname(bpy.data.filepath), '..'))
VOLS = json.loads(scene.get('vol_ranges', '[]'))
EXPO = json.loads(scene.get('expo_ranges', '[]'))


for _im in bpy.data.images:      # the file is saved on Windows; Linux needs forward slashes
    if _im.filepath:
        _im.filepath = _im.filepath.replace('\\', '/')


def apply_volume(f):
    v = 6.0
    for f0, vol in VOLS:
        if f >= f0:
            v = vol
    scene.eevee.volumetric_end = v
    e = 0.0
    for f0, ex in EXPO:
        if f >= f0:
            e = ex
    scene.view_settings.exposure = e


SPHERES = [o for o in scene.objects if o.type == 'LIGHT_PROBE' and o.data.type == 'SPHERE']


def only_local_probes():
    # Every sphere probe is re-captured on every frame (about 2 s each on an MX250).
    # The sets sit 60+ units apart, so only the probes of the set the camera is in matter.
    cx = scene.camera.matrix_world.translation.x
    for o in SPHERES:
        o.hide_render = abs(o.matrix_world.translation.x - cx) > 30


CARDS = [o for o in bpy.data.collections['CHARACTERS'].all_objects] if 'CHARACTERS' in bpy.data.collections else []


def render_frame(f, path):
    scene.frame_set(f)
    apply_volume(f)
    only_local_probes()
    # Cycles' persistent data shows a card's image as magenta on the first frame it appears, so start
    # from a clean session whenever the set of visible cards changes (every cut).
    now = tuple(o.name for o in CARDS if not o.hide_render)
    scene.render.use_persistent_data = now == render_frame.seen
    render_frame.seen = now
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    # Card image sequences pile up in RAM frame after frame (5.5 GB after 31 frames): free them.
    for img in (bpy.data.images if scene.render.engine != 'CYCLES' else ()):
        if img.source in ('SEQUENCE', 'MOVIE', 'FILE') and img.has_data:
            img.buffers_free()


render_frame.seen = None

if mode == 'list':        # list <f1,f2,...> <pct> <samples> <outdir>: numbered JPEGs, used by the GitHub workflow
    scene.render.resolution_percentage = int(args[2]); scene.cycles.samples = int(args[3])
    scene.render.image_settings.file_format = 'JPEG'; scene.render.image_settings.quality = 96
    out = os.path.join(PROJ, args[4]); os.makedirs(out, exist_ok=True)
    for f in map(int, args[1].split(',')):
        path = os.path.join(out, f'{f:04d}.jpg')
        if not os.path.exists(path):
            t = time.time(); render_frame(f, path); print(f'FRAME {f} {time.time() - t:.1f}s', flush=True)
elif mode == 'stills':
    pct, samples = int(args[1]), int(args[2])
    scene.render.resolution_percentage = pct
    scene.eevee.taa_render_samples = scene.cycles.samples = samples
    out = os.path.join(PROJ, 'check')
    os.makedirs(out, exist_ok=True)
    for f in map(int, args[3:]):
        t = time.time()
        render_frame(f, os.path.join(out, f't{(f - 1) / 30:07.2f}.png'))
        print(f'FRAME {f} {time.time() - t:.1f}s', flush=True)
else:
    start, end = int(args[1]), int(args[2])
    scene.render.resolution_percentage = int(args[3]) if len(args) > 3 else 100
    scene.eevee.taa_render_samples = int(args[4]) if len(args) > 4 else 32
    out = os.path.join(PROJ, args[5] if len(args) > 5 else 'frames')
    os.makedirs(out, exist_ok=True)
    t_all = time.time()
    done = 0
    for f in range(start, end + 1):
        path = os.path.join(out, f'{f:04d}.png')
        if os.path.exists(path) and os.path.getsize(path) > 0:
            continue
        t = time.time()
        render_frame(f, path)
        done += 1
        print(f'FRAME {f} {time.time() - t:.1f}s  ({done} done, {time.time() - t_all:.0f}s total)', flush=True)
