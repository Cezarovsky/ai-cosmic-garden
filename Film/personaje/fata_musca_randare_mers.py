import bpy, sys
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
out, frames = argv[0], argv[1]
unghi = argv[2] if len(argv) > 2 else 'lateral'   # 'lateral' sau 'fata'
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 960, 720
sc.eevee.taa_render_samples = 16
cd = bpy.data.cameras.new('c'); cd.lens = 40
co = bpy.data.objects.new('cam_mers', cd); sc.collection.objects.link(co)
t = Vector((0, -0.45, 0.66)); DIR = {'lateral': Vector((1, -0.2, 0.06)), 'fata': Vector((0.12, -1, 0.08))}[unghi]
co.location = t + DIR.normalized() * 3.0
co.rotation_euler = (t - co.location).to_track_quat('-Z', 'Y').to_euler(); sc.camera = co
fl = range(sc.frame_start, sc.frame_end + 1) if frames == 'toate' else [int(x) for x in frames.split(',')]
for f in fl:
    sc.frame_set(f); sc.render.filepath = f'{out}{f:03d}.png'
    bpy.ops.render.render(write_still=True)
print('GATA')
