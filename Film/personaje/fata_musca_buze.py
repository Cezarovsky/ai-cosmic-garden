# Fata-Musca: buzele (masca din textura -> roz cald). Rulare: blender -b FataMusca001.blend -P fata_musca_buze.py
import bpy
CULOARE, PUTERE = (0.68, 0.27, 0.30), 1.0   # saturat: subsurface-ul pielii il spala
mat = bpy.data.objects['Face.001'].data.materials[0]
N = mat.node_tree.nodes
mx = N['Buze_naturale']
mx.inputs['B'].default_value = (*CULOARE, 1)
# factorul: masca * 0.85 -> masca * PUTERE
f = mx.inputs['Factor'].links[0].from_node
for i in f.inputs:
    if not i.is_linked and abs(i.default_value - 0.85) < 1e-6: i.default_value = PUTERE
print('factor nod', f.name, f.operation if hasattr(f, 'operation') else '', [getattr(i, 'default_value', None) for i in f.inputs if not i.is_linked])
bpy.ops.wm.save_mainfile(); print('OK buze')
