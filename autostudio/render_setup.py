"""Render engine configuration and GPU detection for AutoToon Studio."""

from __future__ import annotations

import os

import bpy

GPU_DEVICE_TYPES = ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL")


def _cycles_preferences():
    addon = bpy.context.preferences.addons.get("cycles")
    if addon is None:
        try:
            bpy.ops.preferences.addon_enable(module="cycles")
        except Exception:
            return None
        addon = bpy.context.preferences.addons.get("cycles")
    return addon.preferences if addon is not None else None


def _devices_for(device_type: str) -> list:
    preferences = _cycles_preferences()
    if preferences is None:
        return []
    try:
        preferences.compute_device_type = device_type
        preferences.get_devices()
    except (AttributeError, TypeError, RuntimeError):
        return []
    return [device for device in preferences.devices if device.type != "CPU"]


def probe() -> dict:
    """Report whether a usable GPU render device exists and which API it needs."""
    result = {"gpu_available": False, "device_type": None, "devices": [], "cpu_cores": os.cpu_count()}
    for device_type in GPU_DEVICE_TYPES:
        devices = _devices_for(device_type)
        if devices:
            result["gpu_available"] = True
            result["device_type"] = device_type
            result["devices"] = [device.name for device in devices]
            break
    return result


def enable_gpu() -> bool:
    """Turn on every non-CPU Cycles device. Returns False when no GPU is present."""
    info = probe()
    if not info["gpu_available"]:
        return False
    preferences = _cycles_preferences()
    if preferences is None:
        return False
    for device in preferences.devices:
        device.use = device.type != "CPU"
    bpy.context.scene.cycles.device = "GPU"
    return True


def configure_render(
    scene: bpy.types.Scene,
    engine: str = "CYCLES",
    device: str = "CPU",
    samples: int = 32,
    width: int = 640,
    height: int = 360,
    denoise: bool = True,
) -> dict:
    """Apply deterministic render settings so every run matches."""
    scene.render.engine = engine
    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.use_persistent_data = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"

    if engine == "CYCLES":
        scene.cycles.device = device
        scene.cycles.samples = samples
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.02
        scene.cycles.max_bounces = 6
        scene.cycles.use_denoising = denoise
        if denoise:
            try:
                scene.cycles.denoiser = "OPENIMAGEDENOISE"
            except (AttributeError, TypeError):
                pass

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Punchy"
    except (AttributeError, TypeError):
        pass

    return {
        "engine": engine,
        "device": device,
        "samples": samples,
        "resolution": f"{width}x{height}",
        "denoise": denoise,
    }
