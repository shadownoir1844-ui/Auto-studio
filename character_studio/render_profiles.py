"""Render quality profiles and honest GPU verification for Cycles."""

from __future__ import annotations

import bpy

PROFILES = {
    "draft": {"samples": 24, "bounces": 4, "long_edge": 768, "denoise": True},
    "standard": {"samples": 64, "bounces": 6, "long_edge": 1152, "denoise": True},
    "high": {"samples": 128, "bounces": 8, "long_edge": 1536, "denoise": True},
}


def profile_names() -> list[str]:
    return list(PROFILES)


def configure_render(scene, profile_name: str, aspect: tuple[int, int], device: str = "CPU",
                     exposure: float = 0.0, view_transform: str = "AgX", look: str = "AgX - Punchy") -> dict:
    """Configure Cycles for a portrait render and return the applied settings."""
    if profile_name not in PROFILES:
        raise KeyError(f"unknown quality profile {profile_name!r}; expected {profile_names()}")
    settings = PROFILES[profile_name]
    aspect_w, aspect_h = aspect
    if aspect_h <= 0 or aspect_w <= 0:
        raise ValueError("aspect must be positive")
    width = int(round(settings["long_edge"] * aspect_w / max(aspect_w, aspect_h)))
    height = int(round(settings["long_edge"] * aspect_h / max(aspect_w, aspect_h)))

    scene.render.engine = "CYCLES"
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    cycles = scene.cycles
    cycles.samples = settings["samples"]
    cycles.preview_samples = min(16, settings["samples"])
    cycles.use_denoising = settings["denoise"]
    cycles.max_bounces = settings["bounces"]
    cycles.diffuse_bounces = min(3, settings["bounces"])
    cycles.glossy_bounces = min(3, settings["bounces"])
    cycles.transmission_bounces = min(2, settings["bounces"])
    cycles.transparent_max_bounces = min(4, settings["bounces"])
    cycles.device = "GPU" if device.upper() == "GPU" else "CPU"
    cycles.use_adaptive_sampling = True
    cycles.adaptive_threshold = 0.02 if profile_name == "draft" else 0.01

    view_settings = scene.view_settings
    view_settings.view_transform = view_transform
    try:
        view_settings.look = look
    except TypeError:
        view_settings.look = "None"
    view_settings.exposure = exposure

    return {
        "profile": profile_name,
        "resolution": f"{width}x{height}",
        "samples": settings["samples"],
        "device": cycles.device,
        "denoise": settings["denoise"],
        "exposure": exposure,
        "view_transform": view_transform,
        "look": view_settings.look,
    }


def verify_gpu_in_use(scene) -> dict:
    """Confirm Cycles will render on a GPU, not merely that one was detected.

    Detection alone is not proof: Cycles silently renders on the CPU when the
    compute backend is unset or every device is disabled. This checks the three
    conditions that actually matter.
    """
    cycles = scene.cycles
    details = {
        "scene_device": cycles.device,
        "compute_type": None,
        "enabled_devices": [],
        "cpu_enabled": None,
    }
    try:
        preferences = bpy.context.preferences.addons["cycles"].preferences
        details["compute_type"] = preferences.compute_device_type
        for device in preferences.get_devices_for_type(preferences.compute_device_type):
            if device.type != "CPU" and device.use:
                details["enabled_devices"].append(f"{device.type}:{device.name}")
        details["cpu_enabled"] = any(
            device.type == "CPU" and device.use
            for device in preferences.get_devices_for_type(preferences.compute_device_type)
        )
    except Exception as exc:  # noqa: BLE001 - reporting, not control flow
        details["error"] = str(exc)

    details["gpu_active"] = bool(
        cycles.device == "GPU" and details["enabled_devices"] and details["compute_type"]
    )
    return details
