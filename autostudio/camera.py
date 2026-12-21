"""Automatic camera placement for AutoToon Studio shots."""

from __future__ import annotations

import math

import bpy
from mathutils import Vector

from .common import get_collection

SENSOR_WIDTH_MM = 36.0


def setup_camera(
    character: dict,
    scene: bpy.types.Scene | None = None,
    azimuth_deg: float = 32.0,
    elevation_deg: float = 13.0,
    margin: float = 1.16,
    lens_mm: float = 50.0,
    collection_name: str = "AutoToon_Camera",
) -> dict:
    """Frame the character from a three-quarter front view sized to the resolution."""
    scene = scene or bpy.context.scene
    low, high = character["bounds_min"], character["bounds_max"]
    subject_height = max(high.z - low.z, 0.001)
    subject_width = max(high.x - low.x, high.y - low.y, 0.001)

    aspect = scene.render.resolution_y / scene.render.resolution_x
    sensor_height_mm = SENSOR_WIDTH_MM * aspect
    vertical_fov = 2.0 * math.atan(sensor_height_mm / (2.0 * lens_mm))
    horizontal_fov = 2.0 * math.atan(SENSOR_WIDTH_MM / (2.0 * lens_mm))

    distance = max(
        (subject_height / 2.0) / math.tan(vertical_fov / 2.0),
        (subject_width / 2.0) / math.tan(horizontal_fov / 2.0),
    ) * margin

    target = Vector(
        (
            character["center"].x,
            character["center"].y,
            low.z + subject_height * 0.46,
        )
    )
    azimuth = math.radians(azimuth_deg)
    elevation = math.radians(elevation_deg)
    offset = Vector(
        (
            math.sin(azimuth) * math.cos(elevation),
            -math.cos(azimuth) * math.cos(elevation),
            math.sin(elevation),
        )
    ) * distance
    location = target + offset

    camera_data = bpy.data.cameras.new("AutoToon_Camera")
    camera_data.lens = lens_mm
    camera_data.sensor_width = SENSOR_WIDTH_MM
    camera_data.clip_start = 0.1
    camera_data.clip_end = max(200.0, distance * 12.0)
    camera = bpy.data.objects.new("AutoToon_Camera", camera_data)
    get_collection(collection_name).objects.link(camera)
    camera.location = location
    camera.rotation_euler = (target - location).to_track_quat("-Z", "Y").to_euler()

    scene.camera = camera
    return {
        "camera": camera,
        "location": location,
        "target": target,
        "distance": distance,
        "lens_mm": lens_mm,
    }
