"""Deschide scena direct prin cameră, cu randare live în fereastră."""
import bpy


def pregateste():
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            spatiu = area.spaces.active
            spatiu.shading.type = "RENDERED"
            spatiu.region_3d.view_perspective = "CAMERA"
            spatiu.overlay.show_overlays = False
            with bpy.context.temp_override(area=area, region=area.regions[-1]):
                bpy.ops.view3d.view_center_camera()
    return None


bpy.app.timers.register(pregateste, first_interval=1.0)
