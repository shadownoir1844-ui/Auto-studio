"""Neutral dark studio: gradient backdrop, floor and a cinematic three-point rig."""

from __future__ import annotations

import math

import bpy
from mathutils import Vector

from autostudio.common import add_plane, set_socket


def _gradient_world(scene) -> None:
    world = bpy.data.worlds.get("Kael_World") or bpy.data.worlds.new("Kael_World")
    scene.world = world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links
    nodes.clear()

    output = nodes.new("ShaderNodeOutputWorld")
    background = nodes.new("ShaderNodeBackground")
    ramp = nodes.new("ShaderNodeValToRGB")
    separate = nodes.new("ShaderNodeSeparateXYZ")
    coords = nodes.new("ShaderNodeTexCoord")

    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (0.010, 0.012, 0.016, 1.0)
    ramp.color_ramp.elements[1].position = 0.85
    ramp.color_ramp.elements[1].color = (0.070, 0.078, 0.095, 1.0)
    set_socket(background, "Strength", 0.55)

    links.new(coords.outputs["Generated"], separate.inputs["Vector"])
    links.new(separate.outputs["Z"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], background.inputs["Color"])
    links.new(background.outputs["Background"], output.inputs["Surface"])


def _add_light(name, spec, palette, target, collection):
    color_key = spec["color"]
    color = tuple(palette[color_key])
    azimuth, elevation = (math.radians(value) for value in spec["offset_deg"])
    distance = target[2] * 1.55

    position = Vector((
        math.sin(azimuth) * math.cos(elevation) * distance,
        -math.cos(azimuth) * math.cos(elevation) * distance,
        target[2] + math.sin(elevation) * distance,
    ))
    light_data = bpy.data.lights.new(f"Kael_Light_{name}", type="AREA")
    light_data.energy = float(spec["energy_w"])
    light_data.size = float(spec["size_m"])
    light_data.color = color
    light_data.shape = "SQUARE"

    light = bpy.data.objects.new(f"Kael_Light_{name}", light_data)
    light.location = position
    direction = Vector(target) - position
    light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    collection.objects.link(light)
    return light


def build_studio(metrics: dict, profile: dict, collection, scene) -> dict:
    """Create the backdrop, floor and lights; returns the light rig for reporting."""
    palette = profile["materials"]["palette"]
    backdrop_material = bpy.data.materials.get("Kael_backdrop")
    floor = add_plane(
        "Kael_Floor", size=metrics["height"] * 6.0, location=(0.0, 0.0, 0.0),
        material=backdrop_material, collection=collection,
    )
    wall = add_plane(
        "Kael_Backdrop", size=metrics["height"] * 5.0,
        location=(0.0, metrics["height"] * 1.15, metrics["height"] * 0.9),
        material=backdrop_material, collection=collection,
    )
    wall.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    _gradient_world(scene)

    target = (0.0, 0.0, metrics["height"] * 0.55)
    lighting = profile["materials"]["lighting"]
    lights = {}
    for name in ("key", "fill", "rim", "bounce"):
        if name in lighting:
            lights[name] = _add_light(name, lighting[name], palette, target, collection)
    return {"lights": lights, "floor": floor, "wall": wall, "target": target}
