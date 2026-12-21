"""Camera framing for the preview views, with no clipped feet, hair or hardware."""

from __future__ import annotations

import math

import bpy
from mathutils import Vector

from autostudio.common import world_bounds

from . import profile as profile_module

LENS_MM = 85.0
SENSOR_HEIGHT_MM = 24.0
MARGIN = 1.14


def _vertical_fov(lens: float, sensor: float) -> float:
    return 2.0 * math.atan(sensor / (2.0 * lens))


def build_camera(metrics: dict, profile: dict, view: str, objects, collection, scene):
    """Place the camera for one named view and return it with framing details."""
    view_cfg = profile_module.view_settings(profile, view)
    aspect_w, aspect_h = view_cfg["aspect"]
    portrait = view_cfg["framing"] == "portrait"

    bounds_low, bounds_high = world_bounds(objects)
    if portrait:
        z_low = metrics["chin"] - metrics["head_height"] * 0.25
        z_high = metrics["head_top"] + metrics["head_height"] * 0.16
    else:
        z_low, z_high = bounds_low.z, bounds_high.z

    frame_height = max(z_high - z_low, 0.1) * MARGIN
    frame_width = frame_height * (aspect_w / aspect_h)
    if portrait:
        object_width = metrics["head_width"] * 1.7 * MARGIN
    else:
        object_width = max(bounds_high.x - bounds_low.x, bounds_high.y - bounds_low.y, 0.1) * MARGIN
    if object_width > frame_width:
        frame_height = object_width * (aspect_h / aspect_w)
        frame_width = object_width

    vfov = _vertical_fov(LENS_MM, SENSOR_HEIGHT_MM)
    distance = (frame_height / 2.0) / math.tan(vfov / 2.0)

    azimuth = math.radians(view_cfg["azimuth_deg"])
    elevation = math.radians(view_cfg["elevation_deg"])
    target = Vector((0.0, 0.0, (z_low + z_high) / 2.0))
    position = Vector((
        math.sin(azimuth) * math.cos(elevation) * distance,
        -math.cos(azimuth) * math.cos(elevation) * distance,
        target.z + math.sin(elevation) * distance,
    ))

    camera_data = bpy.data.cameras.new(f"Kael_Camera_{view}")
    camera_data.lens = LENS_MM
    camera_data.sensor_fit = "VERTICAL"
    camera_data.sensor_height = SENSOR_HEIGHT_MM
    camera = bpy.data.objects.new(f"Kael_Camera_{view}", camera_data)
    camera.location = position
    camera.rotation_euler = (target - position).to_track_quat("-Z", "Y").to_euler()
    collection.objects.link(camera)
    scene.camera = camera

    return {
        "camera": camera,
        "view": view,
        "distance_m": round(distance, 3),
        "frame_height_m": round(frame_height, 3),
        "target_z": round(target.z, 3),
        "aspect": [aspect_w, aspect_h],
        "lens_mm": LENS_MM,
    }
