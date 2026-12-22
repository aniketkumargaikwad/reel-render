"""Bake every volume light probe (GI) and save: blender -b sets.blend -P bake.py"""
import bpy, time
for ob in [o for o in bpy.data.objects if o.type == 'LIGHT_PROBE' and o.data.type == 'VOLUME']:
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    t = time.time(); r = bpy.ops.object.lightprobe_cache_bake(subset='ACTIVE')
    print('BAKED', ob.name, r, f'{time.time() - t:.1f}s')
bpy.ops.wm.save_mainfile()
