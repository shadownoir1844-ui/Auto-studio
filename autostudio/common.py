"""Shared helpers for building AutoToon Studio scenes with Blender's Python API."""

from __future__ import annotations

import math

import bpy
from mathutils import Vector

BEVEL_SEGMENTS = 3


def clear_scene() -> None:
    """Delete every object and unused datablock so repeated runs start clean."""
    if bpy.context.object is not None and bpy.context.object.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablocks in (
        bpy.data.meshes,
        bpy.data.curves,
        bpy.data.materials,
        bpy.data.lights,
        bpy.data.cameras,
        bpy.data.worlds,
    ):
        for block in list(datablocks):
            if block.users == 0:
                datablocks.remove(block)


def get_collection(name: str, parent=None) -> bpy.types.Collection:
    """Return the named collection, creating and linking it on first use."""
    collection = bpy.data.collections.get(name)
    if collection is None:
        collection = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(collection)
    return collection


def move_to_collection(obj: bpy.types.Object, collection: bpy.types.Collection) -> None:
    for owner in list(obj.users_collection):
        owner.objects.unlink(obj)
    collection.objects.link(obj)


def set_socket(node: bpy.types.Node, name: str, value) -> bool:
    """Set a shader input by name, tolerating sockets that a version renamed."""
    socket = node.inputs.get(name)
    if socket is None:
        return False
    socket.default_value = value
    return True


def make_material(
    name: str,
    color: tuple[float, float, float],
    roughness: float = 0.45,
    metallic: float = 0.0,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    """Create a Principled BSDF material, optionally with emission."""
    material = bpy.data.materials.get(name)
    if material is None:
        material = bpy.data.materials.new(name)
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = next(
            (node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED"), None
        )
    if bsdf is None:
        raise RuntimeError(f"material {name!r} has no Principled BSDF node")
    rgba = (*color, 1.0)
    set_socket(bsdf, "Base Color", rgba)
    set_socket(bsdf, "Roughness", roughness)
    set_socket(bsdf, "Metallic", metallic)
    if emission_strength > 0.0:
        if not set_socket(bsdf, "Emission Color", rgba):
            set_socket(bsdf, "Emission", rgba)
        set_socket(bsdf, "Emission Strength", emission_strength)
    material.diffuse_color = rgba
    return material


def shade_smooth(obj: bpy.types.Object) -> None:
    for polygon in obj.data.polygons:
        polygon.use_smooth = True


def add_bevel(obj: bpy.types.Object, width: float, segments: int = BEVEL_SEGMENTS) -> bpy.types.Modifier:
    """Round the hard edges of a mesh. Left unapplied so the .blend stays editable."""
    modifier = obj.modifiers.new("AutoToon_Bevel", "BEVEL")
    modifier.width = width
    modifier.segments = segments
    modifier.limit_method = "ANGLE"
    modifier.angle_limit = math.radians(40.0)
    return modifier


def _finish(
    obj: bpy.types.Object,
    name: str,
    material,
    collection,
    scale,
    rotation,
    smooth: bool,
) -> bpy.types.Object:
    obj.name = name
    obj.data.name = f"{name}_Mesh"
    if scale is not None:
        obj.scale = scale
    if rotation is not None:
        obj.rotation_euler = rotation
    if material is not None:
        obj.data.materials.append(material)
    if smooth:
        shade_smooth(obj)
    if collection is not None:
        move_to_collection(obj, collection)
    return obj


def add_sphere(
    name: str,
    location,
    radius: float,
    scale=None,
    rotation=None,
    material=None,
    collection=None,
    segments: int = 32,
    rings: int = 16,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments, ring_count=rings, radius=radius, location=location
    )
    return _finish(bpy.context.active_object, name, material, collection, scale, rotation, True)


def add_ico_sphere(
    name: str,
    location,
    radius: float,
    subdivisions: int = 2,
    scale=None,
    rotation=None,
    material=None,
    collection=None,
    smooth: bool = True,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_ico_sphere_add(
        subdivisions=subdivisions, radius=radius, location=location
    )
    return _finish(bpy.context.active_object, name, material, collection, scale, rotation, smooth)


def add_cylinder(
    name: str,
    location,
    radius: float,
    depth: float,
    vertices: int = 24,
    scale=None,
    rotation=None,
    material=None,
    collection=None,
    bevel: float = 0.0,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=depth, location=location
    )
    obj = _finish(bpy.context.active_object, name, material, collection, scale, rotation, True)
    if bevel > 0.0:
        add_bevel(obj, bevel, segments=4)
    return obj


def add_cone(
    name: str,
    location,
    radius: float,
    depth: float,
    vertices: int = 6,
    rotation=None,
    material=None,
    collection=None,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cone_add(
        vertices=vertices, radius1=radius, radius2=0.0, depth=depth, location=location
    )
    return _finish(bpy.context.active_object, name, material, collection, None, rotation, False)


def add_plane(
    name: str,
    location,
    size: float,
    material=None,
    collection=None,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_plane_add(size=size, location=location)
    return _finish(bpy.context.active_object, name, material, collection, None, None, False)


def add_segment(
    name: str,
    start,
    end,
    radius: float,
    material=None,
    collection=None,
    bevel_ratio: float = 0.35,
) -> bpy.types.Object:
    """Add a rounded cylinder spanning two points, used for limbs."""
    start_v, end_v = Vector(start), Vector(end)
    direction = end_v - start_v
    obj = add_cylinder(
        name,
        location=(start_v + end_v) / 2.0,
        radius=radius,
        depth=direction.length,
        rotation=direction.to_track_quat("Z", "Y").to_euler(),
        material=material,
        collection=collection,
    )
    add_bevel(obj, radius * bevel_ratio, segments=4)
    return obj


def add_empty(name: str, location=(0.0, 0.0, 0.0), collection=None) -> bpy.types.Object:
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.3
    obj.location = location
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


def parent_to(child: bpy.types.Object, parent: bpy.types.Object) -> None:
    """Parent without moving the child in world space."""
    child.parent = parent
    child.matrix_parent_inverse = parent.matrix_basis.inverted()


def world_bounds(objects) -> tuple[Vector, Vector]:
    """Axis-aligned world-space bounds of the given mesh objects."""
    points = [
        obj.matrix_world @ Vector(corner)
        for obj in objects
        if obj.type == "MESH"
        for corner in obj.bound_box
    ]
    if not points:
        return Vector((0.0, 0.0, 0.0)), Vector((0.0, 0.0, 0.0))
    minimum = Vector((min(p[i] for p in points) for i in range(3)))
    maximum = Vector((max(p[i] for p in points) for i in range(3)))
    return minimum, maximum
