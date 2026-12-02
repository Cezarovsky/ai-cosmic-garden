"""Blender render benchmark: same scene, same settings on any machine.

Run it on each machine and compare the times:
  - In Blender: Scripting tab -> Open this file -> Run Script (results in the system console / Info)
  - Headless:   blender -b -P blender_bench.py

It builds its own scene "Bench" and deletes it at the end; your scene is left alone.
"""
import bpy, time, math, platform, random

RES = (1920, 1080)
SAMPLES = 512
EEVEE_FRAMES = 1

def build_scene():
    sc = bpy.data.scenes.new("Bench")
    rnd = random.Random(42)
    def mat(name, **kw):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        for k, v in kw.items():
            b.inputs[k].default_value = v
        return m
    mats = [
        mat("B_Glass", **{"Base Color": (0.9, 0.95, 1, 1), "Transmission Weight": 1.0, "Roughness": 0.02, "IOR": 1.45}),
        mat("B_Gold", **{"Base Color": (1.0, 0.75, 0.3, 1), "Metallic": 1.0, "Roughness": 0.15}),
        mat("B_Red", **{"Base Color": (0.8, 0.05, 0.05, 1), "Roughness": 0.4, "Coat Weight": 1.0}),
        mat("B_SSS", **{"Base Color": (0.9, 0.7, 0.6, 1), "Subsurface Weight": 1.0, "Subsurface Scale": 0.2}),
        mat("B_Rough", **{"Base Color": (0.2, 0.4, 0.8, 1), "Roughness": 0.8}),
    ]
    ground = mat("B_Ground", **{"Base Color": (0.6, 0.6, 0.6, 1), "Roughness": 0.3})

    def add(obj):
        sc.collection.objects.link(obj)
        return obj

    # Ground
    me = bpy.data.meshes.new("B_GroundMesh")
    s = 30
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(ground)
    add(bpy.data.objects.new("B_Ground", me))

    # Spheres (one shared UV sphere mesh per material)
    import bmesh
    sph = {}
    for m in mats:
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=1.0)
        for f in bm.faces:
            f.smooth = True
        mm = bpy.data.meshes.new("B_Sph_" + m.name)
        bm.to_mesh(mm); bm.free()
        mm.materials.append(m)
        sph[m.name] = mm
    for i in range(-4, 5):
        for j in range(-4, 5):
            m = rnd.choice(mats)
            r = rnd.uniform(0.35, 0.8)
            o = add(bpy.data.objects.new(f"B_S{i}_{j}", sph[m.name]))
            o.location = (i * 2.0 + rnd.uniform(-0.3, 0.3), j * 2.0 + rnd.uniform(-0.3, 0.3), r)
            o.scale = (r, r, r)

    # Lights
    ld = bpy.data.lights.new("B_Area", "AREA"); ld.energy = 3000; ld.size = 4
    l = add(bpy.data.objects.new("B_Area", ld)); l.location = (6, -6, 9)
    l.rotation_euler = (math.radians(45), 0, math.radians(45))
    pd = bpy.data.lights.new("B_Point", "POINT"); pd.energy = 800
    p = add(bpy.data.objects.new("B_Point", pd)); p.location = (-5, 4, 3)

    # World
    w = bpy.data.worlds.new("B_World"); w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.35, 0.45, 0.6, 1); bg.inputs["Strength"].default_value = 0.6
    sc.world = w

    # Camera
    cd = bpy.data.cameras.new("B_Cam"); cd.lens = 35
    c = add(bpy.data.objects.new("B_Cam", cd)); c.location = (13, -13, 9)
    c.rotation_euler = (math.radians(62), 0, math.radians(45))
    sc.camera = c

    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.render.resolution_percentage = 100
    sc.render.filepath = bpy.app.tempdir + "bench_"
    return sc

def set_engine(sc, ident):
    sc.render.engine = ident

def pick_gpu():
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "METAL", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = t
        except TypeError:
            continue
        prefs.get_devices()
        devs = [d for d in prefs.devices if d.type == t]
        if devs:
            for d in prefs.devices:
                d.use = d.type == t
            return t, ", ".join(d.name for d in devs)
    return None, None

def render_cycles(sc, device, samples, res_pct=100):
    set_engine(sc, "CYCLES")
    sc.cycles.device = device
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = False
    sc.cycles.seed = 0
    sc.render.resolution_percentage = res_pct
    t = time.perf_counter()
    bpy.ops.render.render(scene=sc.name)
    return time.perf_counter() - t

def render_eevee(sc):
    ids = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    eng = next((e for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE") if e in ids), None)
    try:
        sc.render.engine = eng
    except TypeError:
        return None
    sc.render.resolution_percentage = 100
    sc.eevee.taa_render_samples = 64
    bpy.ops.render.render(scene=sc.name)  # warm-up (shader compile)
    t = time.perf_counter()
    bpy.ops.render.render(scene=sc.name)
    return time.perf_counter() - t

def cleanup(sc):
    for o in list(sc.collection.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.scenes.remove(sc)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras, bpy.data.worlds):
        for d in list(coll):
            if d.name.startswith("B_") and d.users == 0:
                coll.remove(d)

def main(run_cpu=True):
    res = {"machine": f"{platform.system()} {platform.machine()} {platform.processor()}",
           "blender": bpy.app.version_string, "res": f"{RES[0]}x{RES[1]}", "samples": SAMPLES}
    sc = build_scene()
    try:
        api, gpu = pick_gpu()
        res["gpu"] = f"{gpu} ({api})" if gpu else "none"
        if gpu:
            render_cycles(sc, "GPU", 16, 25)  # warm-up: kernel load / BVH
            res["cycles_gpu_s"] = round(render_cycles(sc, "GPU", SAMPLES), 2)
        if run_cpu:
            # CPU at quarter samples, scaled x4 to estimate full time
            res["cycles_cpu_s_est"] = round(render_cycles(sc, "CPU", SAMPLES // 4) * 4, 2)
        res["eevee_s"] = round(render_eevee(sc) or -1, 2)
    finally:
        cleanup(sc)
    print("=== BENCH RESULT ===")
    for k, v in res.items():
        print(f"{k}: {v}")
    return res

if __name__ == "__main__":
    main()
