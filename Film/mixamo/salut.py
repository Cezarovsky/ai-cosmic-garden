"""Salut cu mâna — prima animație din cod pe un personaj Mixamo.

În Blender: tab-ul Scripting → Open → salut.py → Run Script (sau Alt+P),
apoi Space în fereastra 3D ca să pornească animația.

Ideea: fiecare os are o rotație; la anumite cadre o fixăm cu „keyframe”,
iar Blender umple singur mișcarea dintre ele.
"""
import math

import bpy

FPS = 24
schelet = bpy.data.objects["Armature"]
oase = schelet.pose.bones


def poza(cadru, **rotatii):
    """Fixează la `cadru` rotațiile date, în grade: os=(x, y, z)."""
    for nume, (x, y, z) in rotatii.items():
        os_ = oase["mixamorig:" + nume]
        os_.rotation_mode = "XYZ"
        os_.rotation_euler = (math.radians(x), math.radians(y), math.radians(z))
        os_.keyframe_insert("rotation_euler", frame=cadru)


# axa X pe brațe: + coboară, − ridică. Axa Z pe antebraț: îndoaie spre cap.
REPAUS = dict(LeftArm=(70, 0, 0), RightArm=(70, 0, 0),
              LeftForeArm=(0, 0, -10), RightForeArm=(0, 0, 10),
              Head=(0, 0, 0))

poza(1, **REPAUS)
poza(12, **REPAUS)
# ridică mâna dreaptă și înclină capul spre ea
poza(30, RightArm=(-50, 0, 0), RightForeArm=(0, 0, 35), Head=(0, 0, 8))
# trei fluturări din antebraț
for i, cadru in enumerate(range(38, 86, 8)):
    poza(cadru, RightForeArm=(0, 0, 15 if i % 2 == 0 else 55))
poza(92, RightArm=(-50, 0, 0), RightForeArm=(0, 0, 35), Head=(0, 0, 8))
# coboară mâna, revine în repaus
poza(115, **REPAUS)

scena = bpy.context.scene
scena.render.fps = FPS
scena.frame_start, scena.frame_end = 1, 120
scena.frame_set(1)
