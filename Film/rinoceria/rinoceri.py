"""Cetățenii din Rinoceria: rinoceri bipezi pe scheletul Mixamo.

Rulare: blender -b --factory-startup --python rinoceri.py -- [test]
  salvează rinoceri.blend; cu `test` randează și rinoceri.png

Fiecare rinocer = un schelet Mixamo (kaya.fbx) + un corp modelat din bile
topite într-o singură piele (voxel remesh) și legat automat de oase.
Merge cu orice animație Mixamo pentru bipezi (mers, pază, cărat).
Stil: toon + contur Freestyle, ca scena lui Andy din FataMusca/Grafica.
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

AICI = os.path.dirname(os.path.abspath(__file__))
ARGUMENTE = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TEST = "test" in ARGUMENTE
FBX = "/home/cezar/Pictures/Mixamo/kaya.fbx"

bpy.ops.wm.read_factory_settings(use_empty=True)
scena = bpy.context.scene

DEGETE = ("Thumb", "Index", "Middle", "Ring")  # trei degete late + degetul mare
# oasele pe care le folosește un rinocer; restul (păr, buzunare, pălărie) nu deformează
OASE_CORP = {"Hips", "Spine", "Spine1", "Spine2", "Neck", "Head"} | {
    p + o for p in ("Left", "Right")
    for o in ("Shoulder", "Arm", "ForeArm", "Hand", "UpLeg", "Leg", "Foot", "ToeBase",
              *(f"Hand{d}{i}" for d in DEGETE for i in (1, 2, 3)))}


# ---------------------------------------------------------------- materiale toon
def toon(nume, culoare, luciu=0.0):
    m = bpy.data.materials.new(nume)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    iesire = nt.nodes.new("ShaderNodeOutputMaterial")
    emisie = nt.nodes.new("ShaderNodeEmission")
    difuz = nt.nodes.new("ShaderNodeBsdfDiffuse")
    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    trepte = nt.nodes.new("ShaderNodeValToRGB")
    trepte.color_ramp.interpolation = "CONSTANT"
    el = trepte.color_ramp.elements
    el[0].position, el[0].color = 0.0, (0.55, 0.55, 0.55, 1)
    el[1].position, el[1].color = 0.35, (1, 1, 1, 1)
    if luciu:
        el.new(0.85).color = (1 + luciu, 1 + luciu, 1 + luciu, 1)
    rgb = nt.nodes.new("ShaderNodeRGB")
    rgb.outputs[0].default_value = (*culoare, 1)
    inm = nt.nodes.new("ShaderNodeVectorMath")
    inm.operation = "MULTIPLY"
    nt.links.new(difuz.outputs[0], s2r.inputs[0])
    nt.links.new(s2r.outputs["Color"], trepte.inputs[0])
    nt.links.new(trepte.outputs["Color"], inm.inputs[0])
    nt.links.new(rgb.outputs[0], inm.inputs[1])
    nt.links.new(inm.outputs[0], emisie.inputs["Color"])
    nt.links.new(emisie.outputs[0], iesire.inputs["Surface"])
    return m


M = {
    "piele": toon("Piele", (0.50, 0.47, 0.44)),
    "corn": toon("Corn", (0.80, 0.74, 0.62)),
    "ochi": toon("Ochi", (0.05, 0.04, 0.04)),
    "unghie": toon("Unghie", (0.36, 0.33, 0.30)),
    "otel": toon("Otel", (0.62, 0.65, 0.70), luciu=0.5),
    "piele_tabacita": toon("Curea", (0.40, 0.25, 0.14)),
    "lemn": toon("Lemn", (0.52, 0.36, 0.20)),
    "pamant": toon("Pavaj", (0.78, 0.72, 0.60)),
}


# ---------------------------------------------------------------- unelte de modelat
def ovoid(bm, centru, raze, rot=Matrix.Identity(3), seg=24):
    mat = Matrix.Translation(centru) @ rot.to_4x4() @ Matrix.Diagonal((*raze, 1))
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=1, matrix=mat)


def os_gros(bm, p0, p1, r0, r1=None):
    """Mădular: un ovoid întins de la p0 la p1, plus o bilă în articulație."""
    r1 = r0 if r1 is None else r1
    d = p1 - p0
    rot = d.to_track_quat("Z", "Y").to_matrix()
    ovoid(bm, (p0 + p1) / 2, ((r0 + r1) / 2, (r0 + r1) / 2, d.length / 2 * 1.15), rot, seg=20)
    ovoid(bm, p0, (r0, r0, r0), seg=16)


def con(bm, baza, varf, r):
    d = varf - baza
    rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    mat = Matrix.Translation((baza + varf) / 2) @ rot
    bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=r, radius2=0.002,
                          depth=d.length, matrix=mat)


def obiect(nume, bm, mat, colectie):
    me = bpy.data.meshes.new(nume)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(nume, me)
    ob.data.materials.append(mat)
    colectie.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    return ob


def aplica(ob, tip, **setari):
    mod = ob.modifiers.new(tip, tip)
    for k, v in setari.items():
        setattr(mod, k, v)
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob]):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def lipeste_de_os(ob, schelet, os_):
    """Piesă rigidă (corn, epolet): urmează un singur os."""
    lume = ob.matrix_world.copy()
    ob.parent, ob.parent_type, ob.parent_bone = schelet, "BONE", "mixamorig:" + os_
    bpy.context.view_layer.update()
    ob.matrix_world = lume


def imbraca(haina, corp, schelet):
    """Haină moale (șorț, platoșă): ia ponderile oaselor de la pielea de dedesubt."""
    haina.parent = schelet
    haina.matrix_parent_inverse = schelet.matrix_world.inverted()
    dt =haina.modifiers.new("ponderi", "DATA_TRANSFER")
    dt.object = corp
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "POLYINTERP_NEAREST"
    dt.layers_vgroup_select_src = "ALL"
    dt.layers_vgroup_select_dst = "NAME"
    with bpy.context.temp_override(object=haina, active_object=haina, selected_objects=[haina]):
        bpy.ops.object.datalayout_transfer(modifier=dt.name)
        bpy.ops.object.modifier_apply(modifier=dt.name)
    haina.modifiers.new("schelet", "ARMATURE").object = schelet


def sectiune(corp, z):
    """Lățimea și adâncimea corpului la înălțimea z (pentru curele)."""
    pts = [corp.matrix_world @ v.co for v in corp.data.vertices]
    felie = [p for p in pts if abs(p.z - z) < 0.012]
    cx = sum(p.x for p in felie) / len(felie)
    return (max(abs(p.x - cx) for p in felie), min(p.y for p in felie), max(p.y for p in felie))


def foaie(bm, x0, x1, z0, z1, y, nx=12, nz=16, ingust=None):
    """Panou vertical (șorț); `ingust` = (z, lățime) îngustează partea de sus (pieptarul)."""
    grila = []
    for j in range(nz + 1):
        z = z0 + (z1 - z0) * j / nz
        a, b = x0, x1
        if ingust and z > ingust[0]:
            mijloc, jum = (x0 + x1) / 2, ingust[1] / 2
            a, b = mijloc - jum, mijloc + jum
        grila.append([bm.verts.new((a + (b - a) * i / nx, y, z)) for i in range(nx + 1)])
    for j in range(nz):
        for i in range(nx):
            bm.faces.new((grila[j][i], grila[j][i + 1], grila[j + 1][i + 1], grila[j + 1][i]))


def inel(bm, centru, rx, ry, grosime):
    mat = Matrix.Translation(centru) @ Matrix.Diagonal((rx, ry, 1, 1))
    bmesh.ops.create_circle(bm, cap_ends=False, segments=32, radius=1, matrix=mat)
    # transformat în bandă: extrudat pe verticală
    margine = [e for e in bm.edges if e.is_boundary and all(abs(v.co.z - centru.z) < 1e-5 for v in e.verts)]
    ext = bmesh.ops.extrude_edge_only(bm, edges=margine)
    bmesh.ops.translate(bm, verts=[v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)],
                        vec=(0, 0, grosime))


# ---------------------------------------------------------------- un rinocer
def rinocer(nume, x, rol, culoare_sort=None):
    colectie = bpy.data.collections.new(nume)
    scena.collection.children.link(colectie)

    inainte = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=FBX)
    noi = set(bpy.data.objects) - inainte
    schelet = next(o for o in noi if o.type == "ARMATURE")
    for o in noi:
        for c in o.users_collection:
            c.objects.unlink(o)
        if o is not schelet:
            bpy.data.objects.remove(o, do_unlink=True)
    colectie.objects.link(schelet)
    schelet.name = nume + "_schelet"
    schelet.location.x = x
    bpy.context.view_layer.update()
    for b in schelet.data.bones:
        b.use_deform = b.name.replace("mixamorig:", "") in OASE_CORP

    lm = schelet.matrix_world

    def C(os_):
        return lm @ schelet.data.bones["mixamorig:" + os_].head_local

    def V(os_):
        return lm @ schelet.data.bones["mixamorig:" + os_].tail_local

    X = Vector((x, 0, 0))
    bm = bmesh.new()
    # trunchiul: butoi greu, burtă în față, cocoașă de mușchi la ceafă
    ovoid(bm, X + Vector((0, 0.0, 1.05)), (0.30, 0.25, 0.34))
    ovoid(bm, X + Vector((0, -0.08, 0.90)), (0.29, 0.21, 0.25))
    ovoid(bm, X + Vector((0, 0.0, 0.74)), (0.28, 0.21, 0.16))
    ovoid(bm, X + Vector((0, 0.07, 1.30)), (0.27, 0.19, 0.15))  # cocoașa de mușchi
    ovoid(bm, C("Neck") + Vector((0, -0.04, 0.04)), (0.19, 0.18, 0.13))
    # capul: mare, lung, cu botul spre față și ușor în jos
    aplecat = Matrix.Rotation(math.radians(-18), 3, "X")
    ovoid(bm, C("Head") + Vector((0, -0.12, 0.08)), (0.15, 0.25, 0.14), aplecat)
    ovoid(bm, C("Head") + Vector((0, -0.31, 0.0)), (0.115, 0.11, 0.10), aplecat)
    ovoid(bm, C("Head") + Vector((0, -0.36, -0.05)), (0.095, 0.07, 0.065))  # buza de sus
    # brațe și picioare groase, ca niște coloane
    for p in ("Left", "Right"):
        ovoid(bm, C(p + "Arm"), (0.15, 0.15, 0.14))
        os_gros(bm, C(p + "Arm"), V(p + "Arm"), 0.11, 0.09)
        os_gros(bm, C(p + "ForeArm"), V(p + "ForeArm"), 0.09, 0.07)
        os_gros(bm, V(p + "ForeArm"), C(p + "Hand"), 0.07, 0.065)  # Kaya are un gol la încheietură
        ovoid(bm, C(p + "Hand") + (V(p + "Hand") - C(p + "Hand")) * 0.3, (0.06, 0.06, 0.045))
        for d in DEGETE:
            r = 0.03 if d == "Thumb" else 0.026
            for i in (1, 2, 3):
                os_gros(bm, C(f"{p}Hand{d}{i}"), V(f"{p}Hand{d}{i}"), r, r * 0.9)
        os_gros(bm, C(p + "UpLeg"), V(p + "UpLeg"), 0.16, 0.13)
        os_gros(bm, C(p + "Leg"), V(p + "Leg") + Vector((0, 0, 0.05)), 0.13, 0.12)
        talpa = C(p + "Foot")
        ovoid(bm, Vector((talpa.x, talpa.y - 0.05, 0.06)), (0.13, 0.15, 0.07))
    # coada scurtă
    os_gros(bm, X + Vector((0, 0.17, 0.78)), X + Vector((0, 0.27, 0.56)), 0.035, 0.02)
    corp = obiect(nume + "_corp", bm, M["piele"], colectie)

    aplica(corp, "REMESH", mode="VOXEL", voxel_size=0.012)
    aplica(corp, "SMOOTH", factor=0.8, iterations=6)
    for p in corp.data.polygons:
        p.use_smooth = True

    # legat de schelet cu ponderi automate
    bpy.ops.object.select_all(action="DESELECT")
    corp.select_set(True)
    schelet.select_set(True)
    bpy.context.view_layer.objects.active = schelet
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")

    # piese rigide pe cap: coarne, urechi, ochi
    cap = C("Head")

    def pe_piele(start, directie):
        """Punctul unde o rază trasă din afară atinge pielea."""
        ok, loc, *_ = corp.ray_cast(corp.matrix_world.inverted() @ start, directie)
        return corp.matrix_world @ loc if ok else start

    bm = bmesh.new()
    nas = pe_piele(cap + Vector((0, -0.34, 0.5)), Vector((0, 0, -1)))
    frunte = pe_piele(cap + Vector((0, -0.17, 0.5)), Vector((0, 0, -1)))
    con(bm, nas - Vector((0, 0, 0.03)), nas + Vector((0, -0.07, 0.24)), 0.055)
    con(bm, frunte - Vector((0, 0, 0.02)), frunte + Vector((0, -0.02, 0.10)), 0.04)
    corn = obiect(nume + "_coarne", bm, M["corn"], colectie)
    bm = bmesh.new()
    for p in ("Left", "Right"):
        talpa = C(p + "Foot")
        for dx in (-0.055, 0, 0.055):  # trei unghii la fiecare picior
            ovoid(bm, Vector((talpa.x + dx, talpa.y - 0.17 + abs(dx) * 0.6, 0.035)), (0.032, 0.03, 0.028))
    unghii = obiect(nume + "_unghii", bm, M["unghie"], colectie)
    bm = bmesh.new()
    for p in (-1, 1):
        ochi_loc = pe_piele(cap + Vector((p * 0.5, -0.17, 0.12)), Vector((-p, 0, 0)))
        ovoid(bm, ochi_loc, (0.02, 0.022, 0.016))
    ochi = obiect(nume + "_ochi", bm, M["ochi"], colectie)
    bm = bmesh.new()
    for p in (-1, 1):
        rot = Matrix.Rotation(math.radians(p * 25), 3, "Y")
        ovoid(bm, cap + Vector((p * 0.10, 0.04, 0.24)), (0.045, 0.022, 0.08), rot)
    urechi = obiect(nume + "_urechi", bm, M["piele"], colectie)
    for o in (corn, ochi, urechi):
        lipeste_de_os(o, schelet, "Head")

    haine = [unghii]
    if rol == "soldat":
        # platoșă simplă pe piept și spate, centură, epoleți
        lat, y_fata, y_spate = sectiune(corp, 1.12)
        bm = bmesh.new()
        foaie(bm, x - lat * 0.7, x + lat * 0.7, 0.92, 1.22, y_fata - 0.05)
        foaie(bm, x - lat * 0.7, x + lat * 0.7, 0.92, 1.22, y_spate + 0.05)
        platosa = obiect(nume + "_platosa", bm, M["otel"], colectie)
        aplica(platosa, "SHRINKWRAP", target=corp, wrap_method="NEAREST_SURFACEPOINT", offset=0.02)
        aplica(platosa, "SOLIDIFY", thickness=0.012, offset=1)
        lipeste_de_os(platosa, schelet, "Spine1")  # metalul nu se îndoaie
        lat, y_fata, y_spate = sectiune(corp, 0.86)
        bm = bmesh.new()
        inel(bm, Vector((x, (y_fata + y_spate) / 2, 0.84)), lat + 0.015, (y_spate - y_fata) / 2 + 0.015, 0.06)
        centura = obiect(nume + "_centura", bm, M["piele_tabacita"], colectie)
        aplica(centura, "SOLIDIFY", thickness=0.012, offset=1)
        lipeste_de_os(centura, schelet, "Hips")
        for p in ("Left", "Right"):
            bm = bmesh.new()
            ovoid(bm, C(p + "Arm") + Vector((0, 0, 0.03)), (0.15, 0.14, 0.09))
            ep = obiect(nume + "_epolet_" + p, bm, M["otel"], colectie)
            lipeste_de_os(ep, schelet, p + "Shoulder")
    else:
        # șorț de bucătărie / de piață: pieptar, fustă până la genunchi, bretele
        _, y_fata, _ = sectiune(corp, 0.92)
        bm = bmesh.new()
        foaie(bm, x - 0.24, x + 0.24, 0.42, 1.24, y_fata - 0.04, ingust=(1.0, 0.30))
        sort = obiect(nume + "_sort", bm, toon("Sort_" + nume, culoare_sort), colectie)
        aplica(sort, "SHRINKWRAP", target=corp, wrap_method="NEAREST_SURFACEPOINT", offset=0.015)
        aplica(sort, "SOLIDIFY", thickness=0.008, offset=1)
        haine.append(sort)
        lat, y_fata, y_spate = sectiune(corp, 0.92)
        bm = bmesh.new()
        inel(bm, Vector((x, (y_fata + y_spate) / 2, 0.90)), lat + 0.012, (y_spate - y_fata) / 2 + 0.012, 0.035)
        snur = obiect(nume + "_snur", bm, toon("Snur_" + nume, culoare_sort), colectie)
        aplica(snur, "SOLIDIFY", thickness=0.008, offset=1)
        haine.append(snur)
    for h in haine:
        imbraca(h, corp, schelet)
    return schelet, corp


def roteste(schelet, os_, x=0, y=0, z=0, ordine="XYZ"):
    b = schelet.pose.bones["mixamorig:" + os_]
    b.rotation_mode = ordine
    b.rotation_euler = (math.radians(x), math.radians(y), math.radians(z))


def halebarda(nume, schelet, colectie):
    """Prăjină de 2.3 m cu topor, vârf și cârlig; ținută în mâna dreaptă."""
    bm = bmesh.new()
    mat = Matrix.Translation((0, 0, 1.15))
    bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.018, radius2=0.018, depth=2.3, matrix=mat)
    coada = obiect(nume + "_coada", bm, M["lemn"], colectie)
    bm = bmesh.new()
    contur = [(0.02, 2.05), (0.20, 1.98), (0.24, 2.12), (0.22, 2.26), (0.02, 2.22),
              (-0.02, 2.24), (-0.12, 2.30), (-0.02, 2.16)]
    vs = [bm.verts.new((px, 0, pz)) for px, pz in contur]
    fata = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[fata])
    bmesh.ops.translate(bm, verts=[v for v in ext["geom"] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0.012, 0))
    bmesh.ops.translate(bm, verts=bm.verts[:], vec=(0, -0.006, 0))
    con(bm, Vector((0, 0, 2.28)), Vector((0, 0, 2.52)), 0.03)
    lama = obiect(nume + "_lama", bm, M["otel"], colectie)
    lama.parent = coada
    return coada


# ---------------------------------------------------------------- scena: poarta Rinoceriei
soldat, _ = rinocer("Soldat", -1.0, "soldat")
negustor, _ = rinocer("Negustor", 0.0, "piata", (0.78, 0.22, 0.18))
bucatar, _ = rinocer("Bucatareasa", 1.0, "piata", (0.25, 0.48, 0.70))

# postura: brațele coborâte pe lângă corpul gros
for s in (soldat, negustor, bucatar):
    roteste(s, "LeftArm", 45, 0, 0)  # depărtate de burtă, altfel se scufundă în ea
    roteste(s, "RightArm", 45, 0, 0)
    roteste(s, "LeftForeArm", 0, 0, -12)
    roteste(s, "RightForeArm", 0, 0, 12)
    roteste(s, "Head", 6, 0, 0)
# soldatul ține halebarda: antebrațul înainte, pumnul strâns pe prăjină
roteste(soldat, "RightForeArm", 0, 0, -75)
for d in ("Index", "Middle", "Ring"):
    for i, u in enumerate((80, 90, 60)):
        roteste(soldat, f"RightHand{d}{i + 1}", u, 0, 0)
roteste(soldat, "RightHandThumb1", 0, 0, 30)
roteste(negustor, "Head", 6, 0, -15)
bpy.context.view_layer.update()

mana = soldat.matrix_world @ soldat.pose.bones["mixamorig:RightHand"].head
deget = soldat.matrix_world @ soldat.pose.bones["mixamorig:RightHandMiddle1"].head
h = halebarda("Halebarda", soldat, bpy.data.collections["Soldat"])
h.location = (mana + deget) / 2 + Vector((0, -0.03, -1.2))
bpy.context.view_layer.update()
lipeste_de_os(h, soldat, "RightHand")

# ---------------------------------------------------------------- decor, lumină, cameră
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=30)
pamant = obiect("Pavaj", bm, M["pamant"], scena.collection)

soare_d = bpy.data.lights.new("Soare", "SUN")
soare_d.energy = 3
soare = bpy.data.objects.new("Soare", soare_d)
soare.rotation_euler = (math.radians(50), 0, math.radians(-35))
scena.collection.objects.link(soare)

lume = bpy.data.worlds.new("Cer")
lume.use_nodes = True
lume.node_tree.nodes["Background"].inputs["Color"].default_value = (0.93, 0.89, 0.80, 1)
scena.world = lume

cam_d = bpy.data.cameras.new("Camera")
cam_d.lens = 40
cam = bpy.data.objects.new("Camera", cam_d)
cam.location = (1.6, -5.2, 1.5)
cam.rotation_euler = (Vector((0, 0, 1.0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
scena.collection.objects.link(cam)
scena.camera = cam

ids = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
scena.render.engine = next(e for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if e in ids)
scena.render.resolution_x, scena.render.resolution_y = 1920, 1080
scena.view_settings.view_transform = "Standard"
r = scena.render
r.use_freestyle = True
r.line_thickness_mode = "ABSOLUTE"
r.line_thickness = 1.4
fs = scena.view_layers[0].freestyle_settings
ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("Contur")
ls.linestyle = ls.linestyle or bpy.data.linestyles.new("Contur")
ls.select_silhouette = ls.select_border = ls.select_crease = True
ls.linestyle.color = (0.22, 0.15, 0.10)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AICI, "rinoceri.blend"))
if TEST:
    r.resolution_percentage = 50
    for unghi, loc in (("fata", (2.4, -5.0, 1.4)), ("profil", (-6.0, -0.6, 1.2))):
        cam.location = loc
        cam.rotation_euler = (Vector((0, 0, 0.95)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        r.filepath = os.path.join(AICI, f"rinoceri_{unghi}.png")
        bpy.ops.render.render(write_still=True)
