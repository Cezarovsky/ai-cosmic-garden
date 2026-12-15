# Fata-Musca: o pereche de aripi transparente, de musca, pana la jumatatea pulpei.
# Fiecare aripa e un obiect separat, cu originea la radacina (se poate roti pentru batai),
# legat de osul pieptului. Rulare: blender -b FataMusca001.blend -P fata_musca_aripi.py
import bpy, bmesh, math, numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

LATIME = 0.20            # latimea maxima a aripii (m)
DESFACERE = 0.38         # cat de tare se departeaza lateral (x pe unitate de cadere)
SPATE = 0.62             # cat de tare se departeaza de spate (peste poala evazata)
NU, NS = 48, 16

arm = bpy.data.objects['Stylized Cartoon Girl Character']
arm.data.pose_position = 'REST'          # construim pe poza de repaus, nu pe cadrul animat
bpy.context.view_layer.update()
AM = arm.matrix_world
def bone_w(n, tail=False):
    b = arm.pose.bones[n]; return AM @ (b.tail if tail else b.head)

z_rad = bone_w('DEF-upper_arm.L').z - 0.045                       # intre omoplati
z_sold, z_gen = bone_w('DEF-thigh.L').z, bone_w('DEF-shin.L').z
z_varf = (z_sold + z_gen) / 2                                     # jumatatea pulpei
print('radacina', z_rad, 'varf', z_varf)

dg = bpy.context.evaluated_depsgraph_get()
rob = bpy.data.objects['Fata_rochie']
re = rob.evaluated_get(dg); rm = re.to_mesh()
bvh = BVHTree.FromPolygons([rob.matrix_world @ v.co for v in rm.vertices], [list(p.vertices) for p in rm.polygons])
re.to_mesh_clear()

# --- material: membrana aproape invizibila, irizata, cu nervuri
m = bpy.data.materials.get('Fata_aripa') or bpy.data.materials.new('Fata_aripa')
m.use_nodes = True
try: m.surface_render_method = 'BLENDED'
except Exception: m.blend_method = 'BLEND'
m.use_backface_culling = False
nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
out = N.new('ShaderNodeOutputMaterial'); out.location = (900, 0)
bs = N.new('ShaderNodeBsdfPrincipled'); bs.location = (600, 0)
bs.inputs['Roughness'].default_value = 0.12
bs.inputs['IOR'].default_value = 1.45
for k, v in (('Thin Film Thickness', 380.0), ('Thin Film IOR', 1.4)):
    if k in bs.inputs: bs.inputs[k].default_value = v
uvn = N.new('ShaderNodeUVMap'); uvn.uv_map = 'UV'; uvn.location = (-1300, 0)
sep = N.new('ShaderNodeSeparateXYZ'); sep.location = (-1100, 0)
L.new(uvn.outputs['UV'], sep.inputs[0])
U, S = sep.outputs['X'], sep.outputs['Y']
def mth(op, a, b=None):
    n = N.new('ShaderNodeMath'); n.operation = op
    for k, x in enumerate((a, b)):
        if x is None: continue
        if isinstance(x, (int, float)): n.inputs[k].default_value = x
        else: L.new(x, n.inputs[k])
    return n.outputs[0]
def linie(x, c, w):              # 1 pe linia x=c, latime w, margine moale
    d = mth('ABSOLUTE', mth('SUBTRACT', x, c))
    return mth('SUBTRACT', 1.0, mth('MINIMUM', mth('DIVIDE', mth('MAXIMUM', mth('SUBTRACT', d, w), 0.0), w), 1.0))
def intre(x, a, b):              # 1 cand a<x<b
    return mth('MULTIPLY', mth('GREATER_THAN', x, a), mth('LESS_THAN', x, b))
nerv = linie(S, 0.97, 0.012)                                       # costa, mai groasa
for c in (0.78, 0.58, 0.38, 0.18):
    nerv = mth('MAXIMUM', nerv, mth('MULTIPLY', linie(S, c, 0.0045), intre(U, 0.02, 0.97)))
nerv = mth('MAXIMUM', nerv, linie(S, 0.0, 0.007))                  # marginea din spate
nerv = mth('MAXIMUM', nerv, mth('MULTIPLY', linie(U, 0.36, 0.006), intre(S, 0.58, 0.78)))   # nervuri transversale
nerv = mth('MAXIMUM', nerv, mth('MULTIPLY', linie(U, 0.55, 0.005), intre(S, 0.38, 0.58)))
nerv = mth('MAXIMUM', nerv, mth('MULTIPLY', linie(U, 0.70, 0.005), intre(S, 0.18, 0.38)))
baza = mth('SUBTRACT', 1.0, mth('MINIMUM', mth('DIVIDE', U, 0.08), 1.0))  # radacina mai opaca
nerv = mth('MAXIMUM', nerv, mth('MULTIPLY', baza, 0.8))
col = N.new('ShaderNodeMix'); col.data_type = 'RGBA'; col.location = (300, 100)
col.inputs['A'].default_value = (0.70, 0.78, 0.86, 1)       # membrana fumurie
col.inputs['B'].default_value = (0.34, 0.29, 0.25, 1)       # nervuri
L.new(nerv, col.inputs['Factor'])
# curcubeu pe unde membrana se vede pieziș (in loc de thin-film, pe care Eevee nu-l face)
lw = N.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
rb = N.new('ShaderNodeValToRGB'); e = rb.color_ramp.elements
e[0].position, e[0].color = 0.0, (0.75, 0.85, 1.0, 1)
e[1].position, e[1].color = 1.0, (1.0, 0.75, 0.95, 1)
for pos, c in ((0.35, (0.70, 1.0, 0.90, 1)), (0.65, (1.0, 0.95, 0.65, 1))):
    el = e.new(pos); el.color = c
L.new(lw.outputs['Facing'], rb.inputs['Fac'])
ir = N.new('ShaderNodeMix'); ir.data_type = 'RGBA'; ir.blend_type = 'SCREEN'
L.new(mth('MULTIPLY', lw.outputs['Facing'], mth('SUBTRACT', 1.0, nerv)), ir.inputs['Factor'])
L.new(col.outputs['Result'], ir.inputs['A']); L.new(rb.outputs['Color'], ir.inputs['B'])
L.new(ir.outputs['Result'], bs.inputs['Base Color'])
alfa = N.new('ShaderNodeMapRange'); alfa.location = (300, -150)
alfa.inputs["To Min"].default_value = 0.30; alfa.inputs['To Max'].default_value = 0.85
L.new(nerv, alfa.inputs['Value']); L.new(alfa.outputs['Result'], bs.inputs['Alpha'])
L.new(bs.outputs['BSDF'], out.inputs['Surface'])

# --- forma (u de-a lungul, s de-a latul: 0 marginea din spate, 1 costa)
def contur(u):
    # elipsa alungita cu varf lat si rotund, plus o tulpina ingusta la radacina
    lat = LATIME * math.sqrt(max(0.0, 1 - ((u - 0.53) / 0.47) ** 2))
    lat = max(lat, 0.010 * (1 - u))
    costa = 0.012 * math.sin(math.pi * u)
    return -lat + costa, costa                                       # (marginea din spate, costa)

for side, sg in (('L', 1), ('R', -1)):
    name = 'Fata_aripa.' + side
    old = bpy.data.objects.get(name)
    if old:
        om = old.data; bpy.data.objects.remove(old); bpy.data.meshes.remove(om)
    # radacina: pe spatele rochiei
    o = Vector((sg * 0.035, 0.0, z_rad))
    hit = bvh.ray_cast(o, Vector((0, 1, 0)), 0.5)
    root = (hit[0] if hit[0] is not None else Vector((o.x, 0.09, z_rad))) + Vector((0, 0.008, 0))
    D = Vector((sg * DESFACERE, SPATE, -1)).normalized()
    Lng = (root.z - z_varf) / -D.z
    Wd = D.cross(Vector((0, 1, 0))).normalized() * sg               # latimea: spre exterior
    if Wd.x * sg < 0: Wd = -Wd
    Nn = D.cross(Wd).normalized()
    if Nn.y < 0: Nn = -Nn                                            # normala spre spate
    bm = bmesh.new(); uvs = {}
    grid = []
    for i in range(NU + 1):
        u = (i / NU) ** 0.9
        tr, co = contur(u)
        row = []
        for j in range(NS + 1):
            s = j / NS
            vv = tr + (co - tr) * s                                  # spre exterior = costa
            bomb = 0.018 * math.sin(math.pi * s) * math.sin(math.pi * u)
            # costa pe marginea dinspre coloana, corpul aripii spre exterior
            p = D * (u * Lng) + Wd * (-vv) + Nn * bomb
            row.append(bm.verts.new(p)); uvs[row[-1]] = (u, s)
        grid.append(row)
    uvl = bm.loops.layers.uv.new('UV')
    for i in range(NU):
        for j in range(NS):
            f = bm.faces.new([grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]])
            for l in f.loops: l[uvl].uv = uvs[l.vert]
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    rob.users_collection[0].objects.link(ob)
    ob.matrix_world = Matrix.Translation(root)
    ob.parent = arm; ob.parent_type = 'BONE'; ob.parent_bone = 'DEF-spine.003'
    ob.matrix_world = Matrix.Translation(root)
    print(name, 'lungime', round(Lng, 3), 'radacina', tuple(round(c, 3) for c in root))

arm.data.pose_position = 'POSE'
bpy.ops.wm.save_mainfile()
print('OK aripi')
