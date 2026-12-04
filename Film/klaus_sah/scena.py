"""Klaus joacă șah cu Robert — cadrul 1 (schiță statică).

Rulare:
  blender -b --factory-startup --python scena.py            # randează cadru.png + salvează scena.blend
  blender --factory-startup --python scena.py               # deschide scena în interfață
"""
import math
import os
import random

import bpy
from mathutils import Vector

AICI = os.path.dirname(os.path.abspath(__file__))
random.seed(7)

# ---------------------------------------------------------------- curățenie
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
scene = bpy.context.scene
col = scene.collection


# ---------------------------------------------------------------- unelte
def material(nume, culoare, metal=0.0, rugozitate=0.5, emisie=None, putere=0.0):
    m = bpy.data.materials.new(nume)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*culoare, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rugozitate
    if emisie:
        p.inputs["Emission Color"].default_value = (*emisie, 1)
        p.inputs["Emission Strength"].default_value = putere
    return m


def obiect(nume, mesh, mat=None, loc=(0, 0, 0), neted=True):
    ob = bpy.data.objects.new(nume, mesh)
    ob.location = loc
    col.objects.link(ob)
    if mat:
        ob.data.materials.append(mat)
    if neted:
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    return ob


def strung(nume, profil, mat, loc=(0, 0, 0), segmente=40):
    """Corp de revoluție dintr-un profil [(raza, z), ...], de jos în sus."""
    verts, inele = [], []
    for r, z in profil:
        if r == 0:
            inele.append([len(verts)])
            verts.append((0, 0, z))
        else:
            inel = []
            for i in range(segmente):
                a = 2 * math.pi * i / segmente
                inel.append(len(verts))
                verts.append((r * math.cos(a), r * math.sin(a), z))
            inele.append(inel)
    fete = []
    for A, B in zip(inele, inele[1:]):
        n = segmente
        if len(A) == 1:
            fete += [(A[0], B[(i + 1) % n], B[i]) for i in range(n)]
        elif len(B) == 1:
            fete += [(A[i], A[(i + 1) % n], B[0]) for i in range(n)]
        else:
            fete += [(A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]) for i in range(n)]
    me = bpy.data.meshes.new(nume)
    me.from_pydata(verts, [], fete)
    me.update()
    return obiect(nume, me, mat, loc)


def cutie(nume, dim, loc, mat, rot=(0, 0, 0), tesitura=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.active_object
    ob.name = nume
    ob.scale = dim
    ob.data.materials.append(mat)
    if tesitura:
        bpy.ops.object.transform_apply(scale=True)
        b = ob.modifiers.new("tesitura", "BEVEL")
        b.width, b.segments = tesitura, 3
    return ob


def sfera(nume, raza, loc, mat, scala=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=raza, location=loc, segments=32, ring_count=16)
    ob = bpy.context.active_object
    ob.name = nume
    ob.scale = scala
    ob.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return ob


def bara(nume, p1, p2, raza, mat):
    """Cilindru între două puncte — oase de braț, degete, antene."""
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    bpy.ops.mesh.primitive_cylinder_add(radius=raza, depth=d.length, location=(p1 + p2) / 2, vertices=24)
    ob = bpy.context.active_object
    ob.name = nume
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = d.to_track_quat("Z", "Y")
    ob.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return ob


# ---------------------------------------------------------------- materiale
M = {
    "podea": material("podea", (0.09, 0.06, 0.04), rugozitate=0.6),
    "perete": material("perete", (0.32, 0.33, 0.31), rugozitate=0.9),
    "tabla_alba": material("tabla_alba", (0.85, 0.86, 0.84), rugozitate=0.35),
    "carioca": material("carioca", (0.02, 0.05, 0.15), rugozitate=0.6),
    "masa": material("masa", (0.16, 0.09, 0.05), rugozitate=0.4),
    "lemn_deschis": material("lemn_deschis", (0.55, 0.38, 0.2), rugozitate=0.35),
    "alb": material("piese_albe", (0.78, 0.7, 0.55), rugozitate=0.25),
    "negru": material("piese_negre", (0.03, 0.025, 0.02), rugozitate=0.2),
    "ceas": material("ceas", (0.12, 0.1, 0.08), rugozitate=0.4),
    "klaus": material("klaus_vopsea", (0.3, 0.38, 0.33), metal=0.7, rugozitate=0.42),
    "crom": material("crom", (0.8, 0.8, 0.8), metal=1.0, rugozitate=0.15),
    "fier": material("fier_inchis", (0.08, 0.08, 0.09), metal=0.9, rugozitate=0.5),
    "ochi": material("ochi", (1, 0.6, 0.2), emisie=(1, 0.55, 0.15), putere=12),
    "palton": material("palton", (0.05, 0.055, 0.06), rugozitate=0.95),
    "par": material("par_carunt", (0.35, 0.34, 0.33), rugozitate=0.8),
    "abajur": material("abajur", (0.15, 0.3, 0.2), metal=0.5, rugozitate=0.4),
}
LUMINITE = [
    material(f"led_{i}", c, emisie=c, putere=p)
    for i, (c, p) in enumerate([
        ((1, 0.1, 0.05), 8), ((1, 0.6, 0.1), 8), ((0.2, 1, 0.3), 6), ((0.2, 0.5, 1), 6), ((0.1, 0.1, 0.1), 0),
    ])
]

# ---------------------------------------------------------------- camera (biroul lui Peter)
podea = obiect("podea", bpy.data.meshes.new("podea"), M["podea"], neted=False)
podea.data.from_pydata([(-5, -5, 0), (5, -5, 0), (5, 5, 0), (-5, 5, 0)], [], [(0, 1, 2, 3)])
cutie("perete_spate", (8, 0.1, 3.2), (0, 2.6, 1.6), M["perete"])
cutie("perete_stanga", (0.1, 8, 3.2), (-2.6, 0, 1.6), M["perete"])

# tabla albă plină de schemele de decomisionare ale lui Klaus
cutie("tabla_alba", (2.2, 0.03, 1.1), (0.3, 2.53, 1.55), M["tabla_alba"])
for i in range(46):
    x = random.uniform(-0.7, 1.3)
    z = random.uniform(1.1, 2.0)
    lung = random.uniform(0.05, 0.35)
    unghi = random.choice([0, 0, 0, math.pi / 2, random.uniform(-0.6, 0.6)])
    cutie(f"schema_{i}", (lung, 0.005, 0.008), (x, 2.51, z), M["carioca"], rot=(0, unghi, 0))

# masa
MASA_Z = 0.75
cutie("blat", (1.1, 0.85, 0.04), (0, 0, MASA_Z - 0.02), M["masa"], tesitura=0.006)
for sx in (-1, 1):
    for sy in (-1, 1):
        cutie(f"picior_{sx}{sy}", (0.05, 0.05, MASA_Z - 0.04), (sx * 0.5, sy * 0.37, (MASA_Z - 0.04) / 2), M["masa"])

# ---------------------------------------------------------------- tabla de șah
P = 0.05  # latura unui pătrat
cutie("rama", (8 * P + 0.03, 8 * P + 0.03, 0.02), (0, 0, MASA_Z + 0.01), M["masa"], tesitura=0.004)
bpy.ops.mesh.primitive_plane_add(size=8 * P, location=(0, 0, MASA_Z + 0.0205))
patrate = bpy.context.active_object
patrate.name = "patrate"
mp = bpy.data.materials.new("patrate")
mp.use_nodes = True
nt = mp.node_tree
sah = nt.nodes.new("ShaderNodeTexChecker")
sah.inputs["Scale"].default_value = 8
sah.inputs["Color1"].default_value = (0.55, 0.38, 0.2, 1)
sah.inputs["Color2"].default_value = (0.12, 0.06, 0.03, 1)
uv = nt.nodes.new("ShaderNodeTexCoord")
nt.links.new(uv.outputs["UV"], sah.inputs["Vector"])
nt.links.new(sah.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.3
patrate.data.materials.append(mp)

PROFILE = {
    "pion": [(0, 0), (0.016, 0), (0.016, 0.004), (0.012, 0.007), (0.007, 0.018), (0.009, 0.021),
             (0.006, 0.023), (0.008, 0.028), (0.008, 0.033), (0.005, 0.037), (0, 0.038)],
    "tura": [(0, 0), (0.018, 0), (0.018, 0.005), (0.013, 0.009), (0.011, 0.034), (0.014, 0.037),
             (0.014, 0.046), (0.009, 0.046), (0.009, 0.043), (0, 0.043)],
    "nebun": [(0, 0), (0.017, 0), (0.017, 0.005), (0.012, 0.009), (0.007, 0.03), (0.01, 0.033),
              (0.007, 0.035), (0.009, 0.042), (0.007, 0.05), (0.003, 0.054), (0.004, 0.057), (0, 0.059)],
    "regina": [(0, 0), (0.019, 0), (0.019, 0.005), (0.013, 0.01), (0.008, 0.038), (0.012, 0.042),
               (0.008, 0.045), (0.012, 0.058), (0.007, 0.062), (0.004, 0.066), (0, 0.067)],
    "rege": [(0, 0), (0.019, 0), (0.019, 0.005), (0.013, 0.01), (0.008, 0.042), (0.012, 0.046),
             (0.008, 0.049), (0.011, 0.062), (0.004, 0.064), (0, 0.065)],
    "cal": [(0, 0), (0.017, 0), (0.017, 0.005), (0.012, 0.009), (0.01, 0.016), (0, 0.017)],
}


def piesa(tip, loc, mat, spre=1):
    x, y, z = loc
    ob = strung(tip, PROFILE[tip], mat, loc)
    if tip == "rege":
        cutie("cruce_v", (0.003, 0.003, 0.014), (x, y, z + 0.071), mat)
        cutie("cruce_o", (0.01, 0.003, 0.003), (x, y, z + 0.072), mat)
    if tip == "cal":  # gât + cap, privind spre adversar
        cutie("cal_gat", (0.012, 0.016, 0.03), (x, y, z + 0.03), mat, rot=(spre * -0.35, 0, 0), tesitura=0.003)
        cutie("cal_cap", (0.011, 0.026, 0.012), (x, y + spre * 0.01, z + 0.043), mat, rot=(spre * 0.4, 0, 0), tesitura=0.003)
    return ob


def pe_patrat(camp):
    f = "abcdefgh".index(camp[0])
    r = int(camp[1]) - 1
    return ((f - 3.5) * P, (r - 3.5) * P, MASA_Z + 0.021)


# mijloc de partidă; Robert are albele (spre -y), Klaus negrele (spre +y)
ALBE = {"e1": "rege", "d2": "regina", "a1": "tura", "f1": "tura", "c4": "nebun", "f3": "cal",
        "a2": "pion", "b2": "pion", "c3": "pion", "e4": "pion", "f2": "pion", "g2": "pion", "h3": "pion"}
NEGRE = {"g8": "rege", "d8": "regina", "a8": "tura", "e8": "tura", "e6": "nebun", "f6": "cal",
         "a7": "pion", "b6": "pion", "c5": "pion", "d6": "pion", "f7": "pion", "g7": "pion", "h7": "pion"}
for camp, tip in ALBE.items():
    piesa(tip, pe_patrat(camp), M["alb"], spre=1)
for camp, tip in NEGRE.items():
    if camp == "f6":
        continue  # calul pe care îl ține Klaus în degete
    piesa(tip, pe_patrat(camp), M["negru"], spre=-1)
# piese capturate, lângă tablă
piesa("cal", (-0.29, 0.12, MASA_Z), M["alb"])
piesa("pion", (-0.3, 0.17, MASA_Z), M["alb"])
piesa("nebun", (0.28, -0.14, MASA_Z), M["negru"], spre=-1)

# ceasul de șah
cutie("ceas", (0.17, 0.07, 0.08), (0.34, 0.02, MASA_Z + 0.04), M["ceas"], tesitura=0.006)
for i, sx in enumerate((-1, 1)):
    bara(f"buton_{i}", (0.34 + sx * 0.045, 0.02, MASA_Z + 0.08), (0.34 + sx * 0.045, 0.02, MASA_Z + 0.095 - i * 0.008), 0.008, M["crom"])
    bpy.ops.mesh.primitive_cylinder_add(radius=0.025, depth=0.004, location=(0.34 + sx * 0.042, -0.016, MASA_Z + 0.045),
                                        rotation=(math.pi / 2, 0, 0))
    bpy.context.active_object.data.materials.append(M["alb"])

# ---------------------------------------------------------------- Klaus
# Cap umanoid de film SF anii '50, corp greu de numit umanoid, luminițe nesigure, degete surprinzător de agile.
KY = 0.75  # stă dincolo de masă, cu fața spre -y
strung("klaus_baza", [(0, 0.02), (0.36, 0.02), (0.38, 0.08), (0.34, 0.16), (0.22, 0.2), (0, 0.2)], M["fier"], (0, KY, 0))
for i in range(3):
    a = i * 2 * math.pi / 3 + 0.5
    bpy.ops.mesh.primitive_torus_add(major_radius=0.05, minor_radius=0.02,
                                     location=(0.3 * math.cos(a), KY + 0.3 * math.sin(a), 0.05),
                                     rotation=(math.pi / 2, 0, a))
    bpy.context.active_object.data.materials.append(M["fier"])
strung("klaus_trunchi", [(0, 0.2), (0.2, 0.2), (0.28, 0.32), (0.33, 0.6), (0.3, 0.92), (0.2, 1.04), (0.1, 1.06), (0, 1.06)],
       M["klaus"], (0, KY, 0))
for z in (0.32, 0.92):  # inele de nituri
    bpy.ops.mesh.primitive_torus_add(major_radius=0.29 if z < 0.5 else 0.3, minor_radius=0.012, location=(0, KY, z))
    bpy.context.active_object.data.materials.append(M["crom"])
# panou de luminițe pe piept — unele funcționale, altele doar decorative
cutie("panou", (0.24, 0.03, 0.18), (0, KY - 0.315, 0.66), M["fier"], rot=(-0.08, 0, 0), tesitura=0.01)
for r in range(3):
    for c in range(5):
        sfera(f"led_{r}{c}", 0.011, (-0.08 + c * 0.04, KY - 0.338 + r * 0.007, 0.6 + r * 0.05), random.choice(LUMINITE))
# gât-burduf
for i in range(6):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.07, minor_radius=0.016, location=(0, KY, 1.07 + i * 0.026))
    bpy.context.active_object.data.materials.append(M["fier"])
# capul
HZ = 1.22
strung("klaus_cap", [(0, HZ), (0.12, HZ), (0.16, HZ + 0.04), (0.17, HZ + 0.14), (0.15, HZ + 0.22), (0.1, HZ + 0.27),
                     (0, HZ + 0.29)], M["klaus"], (0, KY, 0))
cap_rot = (math.pi / 2, 0, 0)
for sx in (-1, 1):
    bara(f"ochi_tub_{sx}", (sx * 0.06, KY - 0.13, HZ + 0.15), (sx * 0.06, KY - 0.2, HZ + 0.14), 0.035, M["crom"])
    sfera(f"ochi_{sx}", 0.027, (sx * 0.06, KY - 0.2, HZ + 0.14), M["ochi"], scala=(1, 0.5, 1))
    bara(f"ureche_{sx}", (sx * 0.16, KY, HZ + 0.14), (sx * 0.2, KY, HZ + 0.14), 0.045, M["crom"])
    bara(f"antena_{sx}", (sx * 0.2, KY, HZ + 0.14), (sx * 0.24, KY + 0.02, HZ + 0.36), 0.005, M["crom"])
    sfera(f"antena_bila_{sx}", 0.014, (sx * 0.24, KY + 0.02, HZ + 0.36), LUMINITE[1])
for i in range(4):  # grila gurii
    cutie(f"gura_{i}", (0.1, 0.01, 0.006), (0, KY - 0.155, HZ + 0.05 + i * 0.016), M["fier"], rot=(-0.25, 0, 0))


def brat(sx, umar, cot, incheietura, deget_varf):
    sfera(f"umar_{sx}", 0.06, umar, M["crom"])
    bara(f"brat_{sx}", umar, cot, 0.032, M["klaus"])
    sfera(f"cot_{sx}", 0.04, cot, M["fier"])
    bara(f"antebrat_{sx}", cot, incheietura, 0.026, M["klaus"])
    sfera(f"incheietura_{sx}", 0.028, incheietura, M["fier"])
    i = Vector(incheietura)
    for k, dx in enumerate((-0.022, -0.007, 0.008, 0.023)):
        baza = i + Vector((dx, -0.02, -0.01))
        varf = Vector(deget_varf) + Vector((dx * 0.35, 0, 0))
        mijloc = baza.lerp(varf, 0.5) + Vector((0, -0.012, 0.018))
        bara(f"deget_{sx}{k}a", baza, mijloc, 0.0055, M["crom"])
        bara(f"deget_{sx}{k}b", mijloc, varf, 0.0045, M["crom"])
        sfera(f"deget_{sx}{k}c", 0.006, mijloc, M["fier"])


# mâna dreaptă ridică un cal negru de pe f6; stânga se odihnește lângă ceas
f6 = Vector(pe_patrat("f6"))
brat(-1, (-0.33, KY - 0.05, 0.86), (-0.3, KY - 0.35, 0.9), (0.06, f6.y + 0.07, MASA_Z + 0.16), (f6.x, f6.y + 0.005, MASA_Z + 0.105))
piesa("cal", (f6.x, f6.y, MASA_Z + 0.055), M["negru"], spre=-1)
brat(1, (0.33, KY - 0.05, 0.86), (0.42, KY - 0.3, 0.8), (0.38, 0.13, MASA_Z + 0.05), (0.37, 0.07, MASA_Z + 0.02))

# ---------------------------------------------------------------- Robert (din spate, peste umăr)
RY, RX = -0.6, -0.12
sfera("robert_umeri", 0.2, (RX, RY, 1.0), M["palton"], scala=(1.2, 0.55, 0.45))
sfera("robert_gat", 0.055, (RX, RY + 0.02, 1.1), M["palton"])
sfera("robert_cap", 0.095, (RX, RY + 0.03, 1.22), M["par"], scala=(0.95, 1.05, 1.15))

# lampa de birou
strung("abajur", [(0.09, 0), (0.06, 0.05), (0.03, 0.1), (0, 0.11)], M["abajur"], (0.42, 0.28, MASA_Z + 0.42))
bara("tija_lampa", (0.48, 0.32, MASA_Z), (0.43, 0.29, MASA_Z + 0.5), 0.008, M["crom"])
cutie("baza_lampa", (0.12, 0.12, 0.02), (0.48, 0.32, MASA_Z + 0.01), M["fier"], tesitura=0.005)

# ---------------------------------------------------------------- lumină: frig afară, cald la masă
lume = scene.world or bpy.data.worlds.new("lume")
scene.world = lume
lume.use_nodes = True
lume.node_tree.nodes["Background"].inputs["Color"].default_value = (0.01, 0.015, 0.025, 1)
lume.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4


def lumina(nume, tip, loc, culoare, putere, marime=None, tinta=None):
    d = bpy.data.lights.new(nume, tip)
    d.color = culoare
    d.energy = putere
    if marime:
        if tip == "POINT":
            d.shadow_soft_size = marime
        else:
            d.size = marime
    ob = bpy.data.objects.new(nume, d)
    ob.location = loc
    col.objects.link(ob)
    if tinta:
        c = ob.constraints.new("TRACK_TO")
        c.target = tinta
    return ob


tinta_lum = bpy.data.objects.new("tinta_lumini", None)
tinta_lum.location = (0, 0.2, MASA_Z)
col.objects.link(tinta_lum)
lumina("fereastra", "AREA", (-2.4, 0.6, 1.9), (0.55, 0.7, 1.0), 260, marime=1.6, tinta=tinta_lum)
lumina("bec_lampa", "POINT", (0.42, 0.28, MASA_Z + 0.4), (1.0, 0.62, 0.3), 60, marime=0.03)
lumina("contur", "AREA", (1.2, 2.2, 2.2), (0.6, 0.75, 1.0), 120, marime=1.0, tinta=bpy.data.objects["klaus_cap"])

# ---------------------------------------------------------------- camera
tinta_cam = bpy.data.objects.new("tinta_camera", None)
tinta_cam.location = (0.0, 0.3, 1.0)
col.objects.link(tinta_cam)
focus = bpy.data.objects.new("focus_cal", None)  # claritatea cade pe calul din degetele lui Klaus
focus.location = (f6.x, f6.y, MASA_Z + 0.09)
col.objects.link(focus)
cam_data = bpy.data.cameras.new("camera")
cam_data.lens = 35
cam_data.dof.use_dof = True
cam_data.dof.focus_object = focus
cam_data.dof.aperture_fstop = 2.8
cam = bpy.data.objects.new("camera", cam_data)
cam.location = (0.35, -1.25, 1.55)
col.objects.link(cam)
cam.constraints.new("TRACK_TO").target = tinta_cam
scene.camera = cam

# ---------------------------------------------------------------- randare
scene.render.engine = "CYCLES"
pref = bpy.context.preferences.addons["cycles"].preferences
pref.compute_device_type = "OPTIX"
pref.get_devices()
for d in pref.devices:
    d.use = d.type == "OPTIX"
scene.cycles.device = "GPU"
scene.cycles.samples = 256
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.filepath = os.path.join(AICI, "cadru.png")

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AICI, "scena.blend"))
if bpy.app.background:
    bpy.ops.render.render(write_still=True)
