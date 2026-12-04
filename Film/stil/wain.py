"""Stilul filmului: toon cu pete de acuarelă + contur de cerneală (Freestyle).

Folosit de toate scenele, ca să arate la fel:
    sys.path.insert(0, "<Film>"); from stil.wain import toon, PALETA, pregateste_randarea
"""
import math

import bpy

# culori de afiș victorian (Louis Wain)
PALETA = {
    "rosu": (0.72, 0.16, 0.12),
    "crem": (0.95, 0.89, 0.74),
    "smarald": (0.12, 0.48, 0.34),
    "mustar": (0.88, 0.66, 0.16),
    "albastru": (0.16, 0.30, 0.60),
    "violet": (0.42, 0.22, 0.52),
    "portocaliu": (0.90, 0.45, 0.14),
    "roz": (0.88, 0.52, 0.56),
    "aur": (0.93, 0.74, 0.32),
    "cerneala": (0.18, 0.12, 0.09),
}
CERNEALA = PALETA["cerneala"]


def toon(nume, culoare, pete=0.10, dungi=None, luciu=0.0, emisie=None):
    """Material plat în trepte, cu variații de pigment ca acuarela.

    pete:   cât variază culoarea în pete mari (0 = uniform)
    dungi:  (culoare2, numar) — dungi radiale în jurul axei Z (pânza cortului)
    emisie: putere, pentru lumini și flăcări (ignoră umbrele)
    """
    m = bpy.data.materials.new(nume)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    iesire = N("ShaderNodeOutputMaterial")
    em = N("ShaderNodeEmission")
    L(em.outputs[0], iesire.inputs["Surface"])
    coord = N("ShaderNodeTexCoord")

    if dungi:
        xyz = N("ShaderNodeSeparateXYZ")
        L(coord.outputs["Object"], xyz.inputs[0])
        unghi = N("ShaderNodeMath")
        unghi.operation = "ARCTAN2"
        L(xyz.outputs["Y"], unghi.inputs[0])
        L(xyz.outputs["X"], unghi.inputs[1])
        ori = N("ShaderNodeMath")
        ori.operation = "MULTIPLY"
        ori.inputs[1].default_value = dungi[1] / (2 * math.pi)
        L(unghi.outputs[0], ori.inputs[0])
        fr = N("ShaderNodeMath")
        fr.operation = "FRACT"
        L(ori.outputs[0], fr.inputs[0])
        prag = N("ShaderNodeMath")
        prag.operation = "GREATER_THAN"
        prag.inputs[1].default_value = 0.5
        L(fr.outputs[0], prag.inputs[0])
        mix = N("ShaderNodeMix")
        mix.data_type = "RGBA"
        L(prag.outputs[0], mix.inputs["Factor"])
        mix.inputs[6].default_value = (*culoare, 1)
        mix.inputs[7].default_value = (*dungi[0], 1)
        baza = mix.outputs[2]
    else:
        rgb = N("ShaderNodeRGB")
        rgb.outputs[0].default_value = (*culoare, 1)
        baza = rgb.outputs[0]

    if emisie:
        L(baza, em.inputs["Color"])
        em.inputs["Strength"].default_value = emisie
        return m

    difuz = N("ShaderNodeBsdfDiffuse")
    s2r = N("ShaderNodeShaderToRGB")
    trepte = N("ShaderNodeValToRGB")
    el = trepte.color_ramp.elements
    el[0].position, el[0].color = 0.0, (0.52, 0.50, 0.55, 1)   # umbra trage spre rece
    el[1].position, el[1].color = 0.30, (0.80, 0.78, 0.78, 1)
    el.new(0.60).color = (1.0, 1.0, 1.0, 1)
    if luciu:
        el.new(0.92).color = (1 + luciu, 1 + luciu, 1 + luciu, 1)
    L(difuz.outputs[0], s2r.inputs[0])
    L(s2r.outputs["Color"], trepte.inputs[0])
    inm = N("ShaderNodeVectorMath")
    inm.operation = "MULTIPLY"
    L(trepte.outputs["Color"], inm.inputs[0])
    L(baza, inm.inputs[1])
    culoare_finala = inm.outputs[0]

    if pete:
        zgomot = N("ShaderNodeTexNoise")
        zgomot.inputs["Scale"].default_value = 1.8
        zgomot.inputs["Detail"].default_value = 3
        L(coord.outputs["Object"], zgomot.inputs["Vector"])
        interval = N("ShaderNodeMapRange")
        interval.inputs[1].default_value, interval.inputs[2].default_value = 0.3, 0.7
        interval.inputs[3].default_value, interval.inputs[4].default_value = 1 - pete, 1 + pete
        L(zgomot.outputs["Fac"], interval.inputs[0])
        scal = N("ShaderNodeVectorMath")
        scal.operation = "SCALE"
        L(culoare_finala, scal.inputs[0])
        L(interval.outputs[0], scal.inputs["Scale"])
        culoare_finala = scal.outputs[0]

    L(culoare_finala, em.inputs["Color"])
    return m


def pregateste_randarea(scena, latime=1920, inaltime=1080, grosime_linie=1.3):
    """Eevee + contur Freestyle de cerneală + culori fără filmul AgX."""
    ids = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    scena.render.engine = next(e for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if e in ids)
    scena.render.resolution_x, scena.render.resolution_y = latime, inaltime
    scena.view_settings.view_transform = "Standard"
    r = scena.render
    r.use_freestyle = True
    r.line_thickness_mode = "ABSOLUTE"
    r.line_thickness = grosime_linie
    fs = scena.view_layers[0].freestyle_settings
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("Contur")
    ls.linestyle = ls.linestyle or bpy.data.linestyles.new("Cerneala")
    ls.select_silhouette = ls.select_border = ls.select_crease = True
    ls.linestyle.color = CERNEALA
    ls.linestyle.alpha = 0.85
    # linia mai groasă la siluetă, mai subțire în interior, ca tușul
    ls.linestyle.thickness_modifiers.new("Variatie", "NOISE").amplitude = 0.8
    return ls
