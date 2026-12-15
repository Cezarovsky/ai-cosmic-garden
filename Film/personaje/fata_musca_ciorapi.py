# Fata-Musca: ciorapi trei-sferturi (pana sub genunchi), colorati; deasupra, piele.
# Rulare: blender -b FataMusca001.blend -P fata_musca_ciorapi.py -- <varianta> [salveaza]
# Masca vine din inaltimea de repaus a fiecarui vertex (atribut 'z_repaus'),
# deci ciorapul nu aluneca pe picior la animatie.
import bpy, sys, numpy as np

VARIANTE = {   # culoare de baza, culoare dungi/manseta, model
    'dungi_rosu':   ((0.62, 0.10, 0.10), (0.95, 0.90, 0.80), 'dungi'),
    'dungi_verde':  ((0.20, 0.42, 0.25), (0.95, 0.85, 0.45), 'dungi'),
    'mustar':       ((0.85, 0.62, 0.15), (0.45, 0.25, 0.12), 'manseta'),
    'albastru':     ((0.18, 0.28, 0.55), (0.92, 0.92, 0.95), 'manseta'),
    'curcubeu':     ((0.80, 0.30, 0.45), (0.30, 0.65, 0.75), 'dungi_late'),
}
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
import os
var = os.environ.get('CIORAP') or (argv[0] if argv and argv[0] in VARIANTE else 'curcubeu')   # aleasa de Cezar
BAZA, ACCENT, MODEL = VARIANTE[var]
PIELE = (0.88, 0.71, 0.62)

f = bpy.data.objects['Face.001']; me = f.data
arm = bpy.data.objects['Stylized Cartoon Girl Character']
Z_GEN = (arm.matrix_world @ arm.pose.bones['DEF-shin.L'].head).z
Z_SOLD = (arm.matrix_world @ arm.pose.bones['DEF-thigh.L'].head).z
Z_SUS = Z_GEN - 0.035                     # marginea ciorapului, sub genunchi

# inaltimea de repaus, ca atribut (o data)
co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
z = (co.reshape(-1, 3) @ np.array(f.matrix_world)[:3, :3].T + np.array(f.matrix_world)[:3, 3])[:, 2]
at = me.attributes.get('z_repaus') or me.attributes.new('z_repaus', 'FLOAT', 'POINT')
at.data.foreach_set('value', z.astype(np.float32))

mat = me.materials[0]; N = mat.node_tree.nodes; L = mat.node_tree.links
bsdf = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
TAG = 'Ciorap_'
if 'Ciorap_piele' in N:
    src = N['Ciorap_piele'].inputs['A'].links[0].from_socket
else:
    src = bsdf.inputs['Base Color'].links[0].from_socket
for n in [n for n in N if n.name.startswith(TAG)]: N.remove(n)

def nod(t, nume, **kw):
    n = N.new(t); n.name = TAG + nume
    for k, v in kw.items(): setattr(n, k, v)
    return n
def mth(op, a, b=None, nume=''):
    n = nod('ShaderNodeMath', nume or op + str(len(N)), operation=op)
    for k, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[k].default_value = x
        else: L.new(x, n.inputs[k])
    return n.outputs[0]
def treapta(x, prag, moale):        # 1 sub prag, 0 deasupra, cu margine moale
    m = nod('ShaderNodeMapRange', 'tr' + str(len(N)))
    m.inputs['From Min'].default_value = prag - moale; m.inputs['From Max'].default_value = prag + moale
    m.inputs['To Min'].default_value = 1.0; m.inputs['To Max'].default_value = 0.0
    L.new(x, m.inputs['Value']); return m.outputs['Result']
def mix(a, b, fac, nume):
    m = nod('ShaderNodeMix', nume, data_type='RGBA')
    for sock, v in (('A', a), ('B', b)):
        if isinstance(v, tuple): m.inputs[sock].default_value = (*v, 1)
        else: L.new(v, m.inputs[sock])
    if isinstance(fac, float): m.inputs['Factor'].default_value = fac
    else: L.new(fac, m.inputs['Factor'])
    return m.outputs['Result']

Z = nod('ShaderNodeAttribute', 'z', attribute_name='z_repaus').outputs['Fac']
picior = treapta(Z, Z_SOLD, 0.01)                         # tot ce e sub sold
ciorap = treapta(Z, Z_SUS, 0.0015)
manseta = mth('MULTIPLY', ciorap, mth('GREATER_THAN', Z, Z_SUS - 0.022))
if MODEL == 'dungi':
    dunga = mth('LESS_THAN', mth('FRACT', mth('DIVIDE', Z, 0.028)), 0.45)
    acc = mth('MAXIMUM', manseta, mth('MULTIPLY', dunga, mth('GREATER_THAN', Z, 0.07)))
elif MODEL == 'dungi_late':
    acc = mth('LESS_THAN', mth('FRACT', mth('DIVIDE', Z, 0.06)), 0.5)
else:
    acc = manseta
culoare_ciorap = mix(BAZA, ACCENT, acc, 'culoare')
# tricot: dungulite verticale fine, mai inchise
tric = nod('ShaderNodeTexWave', 'tricot', wave_type='BANDS', bands_direction='X')
tric.inputs['Scale'].default_value = 180; tric.inputs['Distortion'].default_value = 1.5
culoare_ciorap = mix(culoare_ciorap, (0, 0, 0), mth('MULTIPLY', tric.outputs['Fac'], 0.12), 'tricot_mix')
pielea = mix(src, PIELE, picior, 'piele')                 # ciorapii gri pictati -> piele
L.new(mix(pielea, culoare_ciorap, ciorap, 'final'), bsdf.inputs['Base Color'])

if 'salveaza' in argv or os.environ.get('SALVEAZA'):
    bpy.ops.wm.save_mainfile()
print('OK ciorapi', var)
