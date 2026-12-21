"""Modifier helpers that make layered parts hug the body instead of floating."""

from __future__ import annotations

import bpy


def shrinkwrap(obj: bpy.types.Object, target, offset: float = 0.004) -> bpy.types.Modifier:
    """Pull a shell onto the body surface so clothing reads as worn, not attached."""
    modifier = obj.modifiers.new("Kael_Fit", "SHRINKWRAP")
    modifier.target = target
    modifier.offset = offset
    modifier.wrap_method = "NEAREST_SURFACEPOINT"
    return modifier


def solidify(obj: bpy.types.Object, thickness: float = 0.012) -> bpy.types.Modifier:
    modifier = obj.modifiers.new("Kael_Thickness", "SOLIDIFY")
    modifier.thickness = thickness
    modifier.offset = 0.0
    return modifier


def smooth_by_angle(obj: bpy.types.Object, degrees: float = 38.0) -> None:
    """Smooth shading with a sharp-edge threshold, version tolerant."""
    for polygon in obj.data.polygons:
        polygon.use_smooth = True
    try:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.shade_smooth_by_angle(angle=__import__("math").radians(degrees))
    except Exception:  # noqa: BLE001 - older builds simply stay fully smooth
        pass
