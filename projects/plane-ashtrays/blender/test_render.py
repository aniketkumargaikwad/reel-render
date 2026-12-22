"""Render one still per TEST camera: blender -b sets.blend -P test_render.py -- <pct> <samples> [names...]"""
import bpy, os, sys, time
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
pct = int(argv[0]) if argv else 50
samples = int(argv[1]) if len(argv) > 1 else 16
only = argv[2:]
s = bpy.context.scene
s.render.resolution_percentage = pct
s.eevee.taa_render_samples = samples
out = os.path.join(os.path.dirname(bpy.data.filepath), 'test')
os.makedirs(out, exist_ok=True)
for cam in [o for o in bpy.data.objects if o.type == 'CAMERA' and o.name.startswith('TEST_')]:
    if only and cam.name not in only:
        continue
    s.camera = cam
    s.render.filepath = os.path.join(out, cam.name + '.png')
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f'RENDERED {cam.name} {time.time() - t:.1f}s')
