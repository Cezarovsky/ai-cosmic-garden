# Randari de proba pentru Fata-Musca: blender -b FataMusca001.blend -P fata_musca_randare.py -- <prefix> [vederi]
import bpy, sys, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
prefix = argv[0] if argv else '/tmp/fata'
vederi = argv[1].split(',') if len(argv) > 1 else ['fata']
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 1200, 900
sc.eevee.taa_render_samples = 32
cam0 = sc.camera
cad = {  # nume: (tinta, directie, distanta, lentila)
    'fata': None,
    'umeri': (Vector((0, 0, 1.135)), Vector((0.25, -1, 0.05)), 1.25, 50),
    'spate': (Vector((0, 0, 1.10)), Vector((-0.3, 1, 0.15)), 1.35, 50),
    'profil': (Vector((0, 0, 1.135)), Vector((1, -0.08, 0.05)), 1.25, 50),
    'spate_tot': (Vector((0, 0, 0.80)), Vector((-0.55, 1, 0.12)), 2.5, 50),
    'profil_tot': (Vector((0, 0, 0.80)), Vector((1, 0.35, 0.08)), 2.5, 50),
    'spate_drept': (Vector((0, 0, 0.80)), Vector((0, 1, 0.1)), 2.5, 50),
    'picioare': (Vector((0, 0, 0.32)), Vector((0.35, -1, 0.15)), 1.3, 50),
    'pantofi': (Vector((0, -0.05, 0.04)), Vector((0.55, -1, 0.5)), 0.55, 50),
    'tot': (Vector((0, 0, 0.70)), Vector((0.3, -1, 0.1)), 3.2, 50),
}
for v in vederi:
    if cad.get(v) is None:
        sc.camera = cam0
    else:
        t, d, dist, lens = cad[v]
        cd = bpy.data.cameras.new('tmp'); cd.lens = lens
        co = bpy.data.objects.new('tmp_cam', cd); sc.collection.objects.link(co)
        co.location = t + d.normalized() * dist
        co.rotation_euler = (t - co.location).to_track_quat('-Z', 'Y').to_euler()
        sc.camera = co
    sc.render.filepath = f'{prefix}_{v}.png'
    bpy.ops.render.render(write_still=True)
    print('RANDAT', sc.render.filepath)
