"""Un pumn care se desface încet până la o palmă deschisă.

Rulare: blender -b --factory-startup --python pumn.py -- [test|blend]
  fără argument: randează animația în cadre/ și scrie pumn.mp4 (cu ffmpeg)
  test: randează doar 3 cadre de control (pumn, jumătate, palmă)
  blend: doar salvează scena în pumn.blend, fără randare
"""
import math
import os
import sys

import bpy
from mathutils import Vector

AICI = os.path.dirname(os.path.abspath(__file__))
ARGUMENTE = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TEST = "test" in ARGUMENTE
DOAR_BLEND = "blend" in ARGUMENTE
FBX = "/home/cezar/Pictures/Mixamo/kaya.fbx"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=FBX)
schelet = bpy.data.objects["Armature"]
oase = schelet.pose.bones
scena = bpy.context.scene


def roteste(nume, x=0, y=0, z=0, cadru=None, ordine="XYZ"):
    b = oase["mixamorig:" + nume]
    b.rotation_mode = ordine
    b.rotation_euler = (math.radians(x), math.radians(y), math.radians(z))
    if cadru is not None:
        b.keyframe_insert("rotation_euler", frame=cadru)


# ---------------------------------------------------------------- brațul: antebraț vertical, palma spre cameră
roteste("RightArm", x=35)
roteste("RightForeArm", x=-90, y=90, ordine="YXZ")  # răsucit pe axa lui, apoi ridicat vertical

# ---------------------------------------------------------------- degetele
# axa X locală îndoaie falangele spre palmă
DEGETE = ["Index", "Middle", "Ring", "Pinky"]
PUMN = (90, 105, 80)       # falanga 1, 2, 3
PALMA = (0, 0, 0)
DEGET_DESFACERE = {"Index": 0, "Middle": 5, "Ring": 10, "Pinky": 16}  # întârziere în cadre: arătătorul primul
EVANTAI = {"Index": -6, "Middle": 0, "Ring": 5, "Pinky": 11}        # degetele se răsfiră puțin la final
DEGET_MARE_PUMN = dict(Thumb1=(0, 0, 40), Thumb2=(0, 0, 40), Thumb3=(0, 0, 30))  # înfășurat peste degete
DEGET_MARE_PALMA = dict(Thumb1=(0, 0, -10), Thumb2=(0, 0, 0), Thumb3=(0, 0, 0))

START, DURATA, FINAL = 30, 110, 190   # 24 cadre/s: ~1 s pumn, ~4.5 s deschidere, ~2 s palmă


def poza_mana(cadru, f):
    """f = 0 pumn, 1 palmă. Fiecare deget are întârzierea lui."""
    for d in DEGETE:
        for i in range(3):
            unghi = PUMN[i] * (1 - f)
            roteste(f"RightHand{d}{i + 1}", x=unghi, z=EVANTAI[d] * f if i == 0 else 0, cadru=cadru)
    for k in DEGET_MARE_PUMN:
        a, b = DEGET_MARE_PUMN[k], DEGET_MARE_PALMA[k]
        roteste(f"RightHand{k}", *[a[j] + (b[j] - a[j]) * f for j in range(3)], cadru=cadru)


def cheie_deget(d, cadru, f):
    for i in range(3):
        roteste(f"RightHand{d}{i + 1}", x=PUMN[i] * (1 - f), z=EVANTAI[d] * f if i == 0 else 0, cadru=cadru)


poza_mana(1, 0)
for d in DEGETE:
    cheie_deget(d, START + DEGET_DESFACERE[d], 0)
    cheie_deget(d, START + DURATA + DEGET_DESFACERE[d], 1)
for k in DEGET_MARE_PUMN:  # degetul mare se desface primul
    a, b = DEGET_MARE_PUMN[k], DEGET_MARE_PALMA[k]
    roteste(f"RightHand{k}", *a, cadru=START - 6)
    roteste(f"RightHand{k}", *b, cadru=START + DURATA - 15)

# curbe line: pornire și oprire lentă
for fc in schelet.animation_data.action.fcurves if hasattr(schelet.animation_data.action, "fcurves") else []:
    for k in fc.keyframe_points:
        k.interpolation = "BEZIER"
        k.easing = "EASE_IN_OUT"

scena.frame_start, scena.frame_end = 1, FINAL
scena.render.fps = 24

# ---------------------------------------------------------------- camera și lumina, centrate pe mână
scena.frame_set(START + DURATA)
bpy.context.view_layer.update()
lume_m = schelet.matrix_world
mana = (lume_m @ oase["mixamorig:RightHand"].head + lume_m @ oase["mixamorig:RightHandMiddle4"].head) / 2
palma = (lume_m.to_3x3() @ oase["mixamorig:RightHand"].matrix.to_3x3().col[2]).normalized()
if palma.y > 0:  # normala palmei trebuie să vină spre cameră (−y)
    palma = -palma
tinta = bpy.data.objects.new("tinta", None)
tinta.location = mana
scena.collection.objects.link(tinta)

cam_d = bpy.data.cameras.new("cam")
cam_d.lens = 85
cam_d.dof.use_dof = True
cam_d.dof.focus_object = tinta
cam_d.dof.aperture_fstop = 2.8
cam = bpy.data.objects.new("cam", cam_d)
cam.location = mana + palma * 1.0 + Vector((0.2, 0, 0.04))
cam.constraints.new("TRACK_TO").target = tinta
scena.collection.objects.link(cam)
scena.camera = cam


def lumina(nume, tip, loc, culoare, putere, marime):
    d = bpy.data.lights.new(nume, tip)
    d.color, d.energy = culoare, putere
    if tip == "AREA":
        d.size = marime
    ob = bpy.data.objects.new(nume, d)
    ob.location = loc
    ob.constraints.new("TRACK_TO").target = tinta
    scena.collection.objects.link(ob)


lumina("cheie", "AREA", mana + Vector((-0.6, -0.6, 0.5)), (1.0, 0.85, 0.7), 60, 0.6)
lumina("contur", "AREA", mana + Vector((0.5, 0.6, 0.3)), (0.6, 0.75, 1.0), 80, 0.4)

lume = bpy.data.worlds.new("lume")
lume.use_nodes = True
lume.node_tree.nodes["Background"].inputs["Color"].default_value = (0.005, 0.005, 0.008, 1)
scena.world = lume

# ---------------------------------------------------------------- randare
scena.render.engine = "CYCLES"
pref = bpy.context.preferences.addons["cycles"].preferences
pref.compute_device_type = "OPTIX"
pref.get_devices()
for dev in pref.devices:
    dev.use = dev.type == "OPTIX"
scena.cycles.device = "GPU"
scena.cycles.samples = 32 if TEST else 96
scena.cycles.use_denoising = True
scena.render.resolution_x, scena.render.resolution_y = (960, 540) if TEST else (1920, 1080)
scena.view_settings.view_transform = "AgX"
scena.view_settings.look = "AgX - Medium High Contrast"

if DOAR_BLEND:
    scena.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(AICI, "pumn.blend"))
elif TEST:
    for f in (START, START + DURATA // 2, FINAL):
        scena.frame_set(f)
        scena.render.filepath = os.path.join(AICI, f"test_{f:03d}.png")
        bpy.ops.render.render(write_still=True)
else:
    scena.render.filepath = os.path.join(AICI, "cadre", "f_")
    bpy.ops.render.render(animation=True)
    os.system(f"ffmpeg -y -loglevel error -framerate 24 -i '{AICI}/cadre/f_%04d.png' "
              f"-c:v libx264 -pix_fmt yuv420p -crf 18 '{AICI}/pumn.mp4'")
