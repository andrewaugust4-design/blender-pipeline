"""Shared helpers for building, rendering and exporting Blender scenes from code.

Works in two ways:
  * inside Blender:      blender -b -P build.py -- <args>
  * as a Python module:  python build.py <args>   (needs `pip install bpy`)
"""
from __future__ import annotations

import math
import os
from pathlib import Path

import bpy
from mathutils import Vector


# ---------------------------------------------------------------- scene setup
def reset_scene() -> None:
    """Start from a completely empty scene (no default cube, light or camera)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")


def new_collection(name: str) -> bpy.types.Collection:
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def link(obj: bpy.types.Object, col: bpy.types.Collection) -> bpy.types.Object:
    for c in obj.users_collection:
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


# ------------------------------------------------------------------ materials
def srgb(color):
    """Convert a colour picked in a normal colour picker (sRGB) to Blender's linear space."""
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in color)


def material(name: str, color, roughness: float = 0.6, metallic: float = 0.0,
             emission: float = 0.0, image: str | None = None,
             alpha_from_image: bool = False) -> bpy.types.Material:
    """Principled material. `color` is an (r, g, b) tuple in 0-1 sRGB, like a colour picker.

    Pass `image` to use a texture (e.g. a sticker PNG) instead of a flat colour.
    """
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    color = srgb(color)
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission > 0:
        bsdf.inputs["Emission Color"].default_value = (*color, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    if image:
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(Path(image).resolve()), check_existing=True)
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha_from_image:
            mat.node_tree.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
            try:
                mat.surface_render_method = "DITHERED"
            except AttributeError:
                pass
    return mat


def assign(obj: bpy.types.Object, mat: bpy.types.Material) -> bpy.types.Object:
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return obj


def shade_flat(obj):
    for p in obj.data.polygons:
        p.use_smooth = False
    return obj


def shade_smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def bevel(obj, width=0.02, segments=2):
    m = obj.modifiers.new("Bevel", "BEVEL")
    m.width = width
    m.segments = segments
    m.limit_method = "ANGLE"
    return obj


def apply_modifiers(obj):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    for m in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    obj.select_set(False)
    return obj


# ----------------------------------------------------------------- primitives
def _active():
    return bpy.context.view_layer.objects.active


def cube(name, size=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = _active()
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    return o


def cylinder(name, radius=0.5, depth=1, loc=(0, 0, 0), verts=12, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, vertices=verts,
                                        location=loc, rotation=rot)
    o = _active()
    o.name = name
    return o


def cone(name, r1=0.5, r2=0.0, depth=1, loc=(0, 0, 0), verts=8):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=depth,
                                    vertices=verts, location=loc)
    o = _active()
    o.name = name
    return o


def ico(name, radius=0.5, loc=(0, 0, 0), subdiv=1):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=radius, subdivisions=subdiv, location=loc)
    o = _active()
    o.name = name
    return o


def plane(name, size=1.0, loc=(0, 0, 0), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc, rotation=rot)
    o = _active()
    o.name = name
    return o


def join(objs, name):
    """Merge several mesh objects into one (one draw call in a game engine)."""
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = _active()
    o.name = name
    o.data.name = name
    return o


# ------------------------------------------------------- bounds and placement
def bounds(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == "MESH" for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def set_origin_to_base(obj):
    """Origin at bottom-centre, so the asset sits on the ground in a game engine."""
    lo, hi = bounds([obj])
    base = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    bpy.context.scene.cursor.location = base
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    obj.location = (0, 0, 0)
    bpy.context.scene.cursor.location = (0, 0, 0)
    return obj


# ------------------------------------------------------- staging (not exported)
STAGE = "_stage"


def stage_studio(objs, bg=(0.92, 0.92, 0.94), floor_color=None, floor=True, angle_deg=35.0, elevation_deg=25.0,
                 margin=1.25):
    """Add camera, three-point lighting and a floor around `objs`.

    Everything lands in a `_stage` collection, which `export_glb` leaves out.
    """
    col = new_collection(STAGE)
    lo, hi = bounds(objs)
    centre = (lo + hi) / 2
    size = max((hi - lo).length, 0.01)

    world = bpy.context.scene.world
    world.use_nodes = True
    bgnode = world.node_tree.nodes.get("Background")
    bgnode.inputs["Color"].default_value = (*srgb(bg), 1)
    bgnode.inputs["Strength"].default_value = 0.35

    if floor:
        f = plane("Floor", size=size * 20, loc=(centre.x, centre.y, lo.z))
        assign(f, material("FloorMat", floor_color or bg, roughness=0.9))
        link(f, col)

    def light(name, kind, energy, loc, size_=1.0):
        data = bpy.data.lights.new(name, kind)
        data.energy = energy
        if kind == "AREA":
            data.size = size_ * size
        o = bpy.data.objects.new(name, data)
        o.location = loc
        col.objects.link(o)
        d = centre - Vector(loc)
        o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        return o

    s = size
    light("Key", "AREA", 160 * s * s, centre + Vector((s * 1.5, -s * 1.5, s * 2)), 0.8)
    light("Fill", "AREA", 45 * s * s, centre + Vector((-s * 2, -s * 1, s * 1)), 1.2)
    light("Rim", "AREA", 110 * s * s, centre + Vector((0, s * 2, s * 1.5)), 0.6)

    cam_data = bpy.data.cameras.new("Camera")
    cam_data.lens = 50
    cam = bpy.data.objects.new("Camera", cam_data)
    col.objects.link(cam)
    a, e = math.radians(angle_deg), math.radians(elevation_deg)
    fov = 2 * math.atan(18 / cam_data.lens)          # 36 mm sensor width
    dist = (size * margin / 2) / math.tan(fov / 2)
    cam.location = centre + Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e),
                                    math.sin(e))) * dist
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    return cam


# --------------------------------------------------------------- render/export
def configure_render(engine="cycles", res=768, samples=48, transparent=False):
    sc = bpy.context.scene
    if engine == "eevee":
        sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in \
            [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] \
            else "BLENDER_EEVEE"
    else:
        sc.render.engine = "CYCLES"
        sc.cycles.device = "CPU"
        sc.cycles.samples = samples
        sc.cycles.use_denoising = True
        sc.cycles.max_bounces = 6
        sc.render.threads_mode = "AUTO"
        # Use the Mac/PC GPU when there is one; silently stay on CPU otherwise.
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            for kind in ("METAL", "OPTIX", "CUDA", "HIP"):
                try:
                    prefs.compute_device_type = kind
                    prefs.get_devices()
                    if any(d.type == kind for d in prefs.devices):
                        for d in prefs.devices:
                            d.use = True
                        sc.cycles.device = "GPU"
                        break
                except TypeError:
                    continue
        except Exception:
            pass
    sc.render.resolution_x = res
    sc.render.resolution_y = res
    sc.render.film_transparent = transparent
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass


def render(path: str) -> str:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    bpy.context.scene.render.filepath = str(Path(path).resolve())
    bpy.ops.render.render(write_still=True)
    return path


def export_glb(path: str, objs) -> str:
    """Export only the asset objects (never the stage) as a binary glTF."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(Path(path).resolve()), export_format="GLB",
                              use_selection=True, export_apply=True, export_yup=True)
    bpy.ops.object.select_all(action="DESELECT")
    return path


def save_blend(path: str) -> str:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(path).resolve()), compress=True)
    return path


def stats(objs) -> dict:
    """Numbers the check step uses: triangle count, size in metres, materials."""
    tris = 0
    mats = set()
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.type != "MESH":
            continue
        me = o.evaluated_get(dg).to_mesh()
        me.calc_loop_triangles()
        tris += len(me.loop_triangles)
        mats.update(m.name for m in o.data.materials if m)
        o.evaluated_get(dg).to_mesh_clear()
    lo, hi = bounds(objs)
    dims = hi - lo
    return {"triangles": tris, "size_m": [round(v, 3) for v in dims],
            "materials": sorted(mats), "objects": len(objs)}
