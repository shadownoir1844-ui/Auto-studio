"""Extra primitives used by the character layers."""

from __future__ import annotations

import bmesh
import bpy
from mathutils import Vector

from autostudio.common import move_to_collection, shade_smooth


def _finish(obj, name, material, collection, smooth=True):
    obj.name = name
    obj.data.name = f"{name}_Mesh"
    if material is not None:
        obj.data.materials.append(material)
    if smooth:
        shade_smooth(obj)
    if collection is not None:
        move_to_collection(obj, collection)
    return obj


def add_torus(name, location, major_radius, minor_radius, rotation=None, material=None,
              collection=None, major_segments=32, minor_segments=12):
    bpy.ops.mesh.primitive_torus_add(
        location=location, major_radius=major_radius, minor_radius=minor_radius,
        major_segments=major_segments, minor_segments=minor_segments,
    )
    obj = bpy.context.active_object
    if rotation is not None:
        obj.rotation_euler = rotation
    return _finish(obj, name, material, collection)


def add_box(name, location, size=(0.1, 0.1, 0.1), rotation=None, material=None, collection=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.scale = size
    if rotation is not None:
        obj.rotation_euler = rotation
    return _finish(obj, name, material, collection, smooth=False)


def add_triangle_prism(name, location, size=0.05, depth=0.008, rotation=None, material=None,
                       collection=None):
    """The recurring ARC insignia: an equilateral triangular prism."""
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm = bmesh.new()
    half = size / 2.0
    front = [
        bm.verts.new((-half, 0.0, -half * 0.577)),
        bm.verts.new((half, 0.0, -half * 0.577)),
        bm.verts.new((0.0, 0.0, half * 1.155)),
    ]
    back = [bm.verts.new((v.co.x, depth, v.co.z)) for v in front]
    bm.faces.new(front)
    bm.faces.new(tuple(reversed(back)))
    for index in range(3):
        nxt = (index + 1) % 3
        bm.faces.new((front[index], front[nxt], back[nxt], back[index]))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    (collection or bpy.context.scene.collection).objects.link(obj)
    obj.location = Vector(location)
    if rotation is not None:
        obj.rotation_euler = rotation
    return _finish(obj, name, material, collection, smooth=False)
