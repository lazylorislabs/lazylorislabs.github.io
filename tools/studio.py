"""Renders one object per Blender tool in the same light, cut out with its shadow on a transparent ground.

    blender -b --factory-startup --python tools/studio.py -- SUBJECT OUT.png [--samples 256] [--scale 100] [--dark 1] [--models FOLDER]

Each subject is built with the extension it stands for. The stage (floor, lights, camera) is sized from
the subject's centre, radius and floor height, so every picture has the same light. With --dark 1 the dark
objects are light, for the dark page.
"""

import importlib.util
import math
import pathlib
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

PLUGINS = pathlib.Path(__file__).resolve().parents[3]
ARGV = sys.argv[sys.argv.index("--") + 1:]


def option(name, default):
    return type(default)(ARGV[ARGV.index(name) + 1]) if name in ARGV else default


DARK = option("--dark", 0)


def extension(folder, *args):
    """Load an extension through its own test loader."""
    root = PLUGINS / folder / "extension"
    sys.path[:0] = [str(root / "tests"), str(root / "tools")]
    import _load
    return _load.load(*args)


def package(folder, name):
    root = PLUGINS / folder / "extension"
    spec = importlib.util.spec_from_file_location(name, root / "__init__.py", submodule_search_locations=[str(root)])
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    mod.register()
    return mod


def material(name, value, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (value, value, value, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m


def only_material(ob, mat):
    ob.data.materials.clear()
    ob.data.materials.append(mat)


# Subjects return dict(centre, radius, floor, size=(w, h), elev=degrees, fill=share of the frame width)

def fur():
    sys.path.insert(0, str(PLUGINS / "fuzzify/extension/tools"))
    import make_demo as demo
    fz = demo.load()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    w = [np.array(v) / np.linalg.norm(v) for v in ((-0.35, -0.85, 0.35), (0.6, 0.6, -0.5))]
    ball = demo.sphere(fz, "Ball", 0.0, w, bald=False)
    bpy.ops.fuzzify.add_fur()
    hair = fz.scene.fur_objects(ball)[0]
    mod = fz.scene.fur_modifier(hair)
    for key, val in {"Length": 0.24, "Density": 5200.0, "Lift": math.radians(20), "Tip Lift": math.radians(3),
                     "Radius": 0.0018, "Clump": 0.35, "Clump Distance": 0.03, "Noise": 0.35,
                     "Noise Distance": 0.012, "Viewport Amount": 1.0}.items():
        fz.nodes.set_input(mod, key, val)
    demo.fur_colour(hair, (0.14 if DARK else 0.012,) * 3)
    demo.skin(ball, (0.12 if DARK else 0.03,) * 3)
    return dict(centre=(0, 0, 1.0), radius=1.12, floor=-0.08, size=(2000, 1600), elev=8, fill=0.5)


def magnets():
    """The same row of flat bars twice: without a magnet, and with one lifting the middle."""
    import bmesh

    extension("magnets")
    from magnets import core, nodes
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ctx = bpy.context
    coll = core.magnet_collection(ctx.scene)
    tone = material("Bars", 0.22 if DARK else 0.03, 0.35)
    count, length, pitch, depth, thick = 13, 3.4, 0.262, 0.17, 0.09
    bm = bmesh.new()
    for row in range(count):
        verts = bmesh.ops.create_grid(bm, x_segments=120, y_segments=4, size=0.5)["verts"]
        for v in verts:
            v.co = Vector((v.co.x * length, v.co.y * depth + (row - (count - 1) / 2) * pitch, 0))
    mesh = bpy.data.meshes.new("Bars")
    for face in bm.faces:
        face.smooth = True
    bm.to_mesh(mesh)
    bm.free()
    bars = []
    for x in (-1.95, 1.95):
        ob = bpy.data.objects.new("Bars", mesh.copy())
        ctx.scene.collection.objects.link(ob)
        ob.location.x = x
        only_material(ob, tone)
        bars.append(ob)
    lift = core.create_magnet(ctx, "Directional", location=(1.95, 0, 0), strength=1.15, radius=1.55)
    assert core.magnet_modifier(lift)
    core.set_input(core.add_effect(bars[1], nodes.KIND_DEFORM, coll), "Amount", 1.0)
    for ob in bars:
        wall = ob.modifiers.new("Wall", "SOLIDIFY")
        wall.thickness, wall.offset = thick, 0
        edge = ob.modifiers.new("Edge", "BEVEL")
        edge.width, edge.segments, edge.limit_method = 0.02, 3, "ANGLE"
        edge.harden_normals = True
    return dict(centre=(0, 0, 0.4), radius=4.1, light=3.0, floor=-thick / 2, size=(3000, 1700), elev=24, fill=0.82)


def morph():
    extension("morphing")
    from morph import core
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    clay = material("Clay", 0.62, 0.45)
    bpy.ops.mesh.primitive_cube_add(size=1.8)
    cube = bpy.context.active_object
    bev = cube.modifiers.new("Bevel", "BEVEL")
    bev.width, bev.segments = 0.12, 6
    cube.data.materials.append(clay)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.4, rotation=(math.radians(90), 0, 0),
                                     major_segments=96, minor_segments=32)
    ring = bpy.context.active_object
    ring.data.materials.append(clay)
    bpy.ops.object.shade_smooth()
    carrier, _ = core.bake(cube, ring, "VOLUME", points=12000, resolution=160)
    core.set_input(core.morph_modifier(carrier), "Smooth", 6)
    for i, f in enumerate((0.0, 0.45, 0.68, 0.82, 1.0)):
        ob = carrier if i == 0 else carrier.copy()
        if i:
            sc.collection.objects.link(ob)
        core.set_input(core.morph_modifier(ob), "Factor", f)
        bpy.context.view_layer.update()
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        low = min((v.co.z for v in ev.data.vertices), default=-1)
        ob.location = ((i - 2) * 3.0, 0, -low)
    return dict(centre=(0, 0, 0.95), radius=7.1, floor=0.0, size=(2400, 1200), elev=7, fill=0.82)


def gyroid():
    """A block filled with the lattice, cut to a ball; cutting the mesh keeps the rims clean, the voxel grid would fray them."""
    extension("procedural-generators")
    from procedural_generators import core, nodes
    bpy.ops.wm.read_factory_settings(use_empty=True)
    place = dict(location=(0, 0, 1.1), rotation=(0.3, 0.2, 0.5))
    bpy.ops.mesh.primitive_cube_add(size=2.5, **place)
    block = bpy.context.active_object
    porcelain = material("Porcelain", 0.8, 0.35)
    core.add_modifier(block, nodes.KIND_TPMS, {"Mode": "Fill", "Cell": "Gyroid", "Structure": "Sheet",
                                               "Cell Size": (0.62, 0.62, 0.62), "Density": 0.2, "Resolution": 64,
                                               "Material": porcelain})
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.1, segments=512, ring_count=256, **place)
    ball = bpy.context.active_object
    ball.hide_render = True
    only_material(ball, porcelain)
    cut = block.modifiers.new("Ball", "BOOLEAN")
    cut.operation, cut.object, cut.solver = "INTERSECT", ball, "MANIFOLD"
    mesh = bpy.data.meshes.new_from_object(block.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    block.modifiers.clear()
    block.data = mesh
    mesh.shade_smooth()
    mesh.set_sharp_from_angle(angle=math.radians(35))
    print("gyroid", len(mesh.polygons), "faces")
    return dict(centre=(0, 0, 1.1), radius=1.1, floor=0.0, size=(2000, 1600), elev=8, fill=0.5)


def growth():
    so = package("self-organizing", "self_organizing")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    frames = 120
    sc.frame_start, sc.frame_end = 1, frames
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=0.5)
    dom = bpy.context.object
    ob = so.create_sim(bpy.context, dom, so.KIND_GROW_MESH)
    dom.hide_render = True
    sim = ob.so_sim
    sim.frame_start, sim.frame_end = 1, frames
    sim.steps_per_frame, sim.grow_rate, sim.grow_max_nodes, sim.seed = 3, 0.01, 15000, 4
    for o in bpy.context.selected_objects:
        o.select_set(False)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.self_organizing.bake("EXEC_DEFAULT")
    sc.frame_set(frames)
    sub = ob.modifiers.new("Subdivision", "SUBSURF")
    sub.levels = sub.render_levels = 2
    clay = material("Clay", 0.7, 0.55)
    for m in list(ob.data.materials) or [None]:
        only_material(ob, clay)
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    co = np.array([ob.matrix_world @ v.co for v in ev.data.vertices])
    c = (co.min(0) + co.max(0)) / 2
    for p in ob.data.polygons:
        p.use_smooth = True
    return dict(centre=tuple(c), radius=float(np.linalg.norm(co - c, axis=1).max()), floor=float(co[:, 2].min()),
                size=(2000, 1600), elev=10, fill=0.5)


LINE = ("arabian-horse:0.1:1.0:-60:2.5", "wolf:-2.15:0.1:-40:1.8", "grizzly-bear:2.4:0.4:-55:2.3",
        "crab:-0.75:-1.75:-25:1.15", "giant-forest-spider:1.35:-1.65:-30:1.7")


def animals(view="skin"):
    """Five rigged animals in mid-step. MODELS is the folder of CC0 models that auto-rigging/extension/tools/animals.py reads."""
    sys.path.insert(0, str(PLUGINS / "auto-rigging/extension/tools"))
    import animals as tool
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tool._load.load()
    bone = material("Bone", 0.75 if DARK else 0.03, 0.4)
    for spec in LINE:
        tool.animal(pathlib.Path(option("--models", "")), spec, True, view)
    if view == "bones":
        for ob in bpy.data.objects:
            if ob.parent_type == "BONE":
                only_material(ob, bone)
    bpy.context.scene.frame_set(9)
    return dict(centre=(0.05, 0, 0.95), radius=2.95, floor=0.0, size=(2400, 1200), elev=10.6, fill=0.85, bare=view == "bones")


def bones():
    return animals("bones")


def robot():
    """The same noisy walk before and after Fix All, with the path of one hand and one foot."""
    repo = PLUGINS / "motion-suite/repo"
    sys.path.insert(0, str(repo / "motion_doctor/tools"))
    import showcase
    end, start = 55 * showcase.RATE, 3 * showcase.RATE
    ctx = bpy.context
    for x, motion in zip((-2.05, 0.75), showcase.recorded()):
        old = set(bpy.data.objects)
        showcase.Robot(motion, (0.05, 0.05, 0.05)).pose(end)
        for points in showcase.paths(motion):
            showcase.trail(points[start:end + 1], (0.8,) * 3 if DARK else (0.03,) * 3, 0.011)
        figure = bpy.data.objects.new("Figure", None)
        ctx.scene.collection.objects.link(figure)
        y = float(showcase.hips(motion)[end])
        figure.matrix_world = (Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(math.radians(-68), 4, "Z")
                               @ Matrix.Translation((0, 0.45 - y, 0)))
        for ob in set(bpy.data.objects) - old - {figure}:
            if ob.parent is None:
                world = ob.matrix_world.copy()
                ob.parent = figure
                ob.matrix_basis = world
            if ob.type in {"MESH", "CURVE"}:
                only_material(ob, material("Part", sum(ob.color[:3]) / 3, 0.45))
    return dict(centre=(0, 0, 0.85), radius=2.75, light=2.0, floor=0.0, size=(2800, 1300), elev=9, fill=0.9)


def twins():
    import bmesh

    triage = extension("blender-utilities", "mesh_triage")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.8)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.28, segments=1, affect="EDGES")
    bm.normal_update()
    for direction in ((0, -1, 0), (1, 0, 0), (0, 0, 1)):
        face = max(bm.faces, key=lambda f: f.normal.dot(Vector(direction)))
        bm.faces.remove(face)
    mesh = bpy.data.meshes.new("Open facets")
    bm.to_mesh(mesh)
    bm.free()
    sc = bpy.context.scene
    damaged = bpy.data.objects.new("Damaged", mesh)
    sc.collection.objects.link(damaged)
    damaged.location.x = -1.42
    damaged.rotation_euler.z = math.radians(-29)
    ceramic = material("Stoneware", 0.46)
    only_material(damaged, ceramic)
    repaired = damaged.copy()
    repaired.data = mesh.copy()
    sc.collection.objects.link(repaired)
    repaired.location.x = 1.42
    triage.core.fix(repaired, {"holes"})
    assert triage.core.analyze(mesh).counts["holes"] > 0
    assert triage.core.analyze(repaired.data).counts["holes"] == 0
    for ob in (damaged, repaired):
        wall = ob.modifiers.new("Wall", "SOLIDIFY")
        wall.thickness = 0.055
        edge = ob.modifiers.new("Edge", "BEVEL")
        edge.width, edge.segments = 0.018, 3
        ob.modifiers.new("Face normals", "WEIGHTED_NORMAL")
    return dict(centre=(0, 0, 0), radius=2.65, floor=min(v.co.z for v in mesh.vertices),
                size=(2400, 1280), elev=18, fill=0.80)


def tiles():
    """The ball and the double frame of Tile Anything's demo scene."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    names = ["Genus2", "Genus2 | Tiles", "Sphere", "Sphere | Tiles"]
    with bpy.data.libraries.load(str(PLUGINS / "tile-anything/extension/docs/demo.blend")) as (_, scene):
        scene.objects = names
    for ob in scene.objects:
        bpy.context.scene.collection.objects.link(ob)
    return dict(centre=(0, 0, 2.1), radius=4.1, light=3.4, floor=0.0, size=(2400, 1700), elev=20, fill=0.9)


SUBJECTS = dict(tiles=tiles, fur=fur, magnets=magnets, morph=morph, gyroid=gyroid, growth=growth, animals=animals, bones=bones, robot=robot, twins=twins)


def floor(height, r):
    """Catches the shadow and stays transparent everywhere else."""
    bpy.ops.mesh.primitive_plane_add(size=80 * r, location=(0, 0, height))
    ob = bpy.context.active_object
    ob.is_shadow_catcher = True
    only_material(ob, material("Paper", 0.8, 0.95))


def area(name, at, towards, energy, size):
    light = bpy.data.objects.new(name, bpy.data.lights.new(name, "AREA"))
    light.data.energy, light.data.size = energy, size
    light.location = at
    light.rotation_euler = (Vector(towards) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(light)


def stage(s):
    sc = bpy.context.scene
    c, r = Vector(s["centre"]), s["radius"]
    lr = s.get("light", min(r, 3.0))
    if not s.get("bare"):
        floor(s["floor"], lr)
    area("Window", c + Vector((-3.0, -2.6, 5.4)) * lr, c, 760 * lr * lr, 3.4 * lr)
    area("Fill", c + Vector((5, -4.0, 2.0)) * lr, c, 130 * lr * lr, 5 * lr)
    sc.world = bpy.data.worlds.new("World")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.45
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    sc.collection.objects.link(cam)
    w, h = s["size"]
    cam.data.lens, cam.data.sensor_width, cam.data.sensor_fit = 85, 36, "HORIZONTAL"
    dist = (r / s["fill"]) * 85 / 18
    e = math.radians(s["elev"])
    aim = c + Vector((0, 0, 0.06 * r if r < 4 else 0.0))
    cam.location = aim + Vector((0, -math.cos(e), math.sin(e))) * dist
    cam.rotation_euler = (aim - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.clip_end = 1000
    sc.camera = cam
    for o in sc.objects:
        if o.type in {"EMPTY", "ARMATURE"}:
            o.hide_render = True
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = option("--scale", 100)
    sc.render.engine = "CYCLES"
    sc.render.film_transparent = True
    sc.cycles.samples = option("--samples", 256)
    sc.cycles.use_denoising = True
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    sc.cycles.device = "GPU"
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - High Contrast"
    sc.render.filepath = str(pathlib.Path(ARGV[1]).resolve())
    bpy.ops.render.render(write_still=True)


stage(SUBJECTS[ARGV[0]]())
