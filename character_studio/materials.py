"""Cinematic materials built from assets/characters/kael/materials.json."""

from __future__ import annotations

import bpy

from autostudio.common import set_socket


def _color(profile: dict, key) -> tuple[float, float, float]:
    """Resolve a palette name, or accept an explicit linear RGB triple."""
    if isinstance(key, (list, tuple)):
        if len(key) != 3:
            raise ValueError(f"expected an RGB triple, got {key!r}")
        return tuple(float(channel) for channel in key)
    palette = profile["materials"]["palette"]
    if key not in palette:
        raise KeyError(f"unknown palette entry {key!r}")
    return tuple(palette[key])


def _principled(spec: dict):
    """Return (material, bsdf node) with every optional input applied defensively."""
    material, bsdf = _new_principled(spec["name"])
    color = spec["color"]
    set_socket(bsdf, "Base Color", (*color, 1.0))
    set_socket(bsdf, "Roughness", float(spec.get("roughness", 0.5)))
    set_socket(bsdf, "Metallic", float(spec.get("metallic", 0.0)))
    set_socket(bsdf, "Anisotropic", float(spec.get("anisotropy", 0.0)))
    if "sheen" in spec:
        set_socket(bsdf, "Sheen Weight", float(spec["sheen"]))
    if "subsurface" in spec:
        set_socket(bsdf, "Subsurface Weight", float(spec["subsurface"]))
        radius = spec.get("subsurface_color", spec["color"])
        set_socket(bsdf, "Subsurface Radius", tuple(radius))
    if spec.get("emission_strength"):
        set_socket(bsdf, "Emission Color", (*color, 1.0))
        set_socket(bsdf, "Emission Strength", float(spec["emission_strength"]))
    material.diffuse_color = (*color, 1.0)
    return material, bsdf


def _new_principled(name: str):
    material = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = next((node for node in nodes if node.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        raise RuntimeError(f"material {name!r} has no Principled BSDF node")
    return material, bsdf


def _emission(name: str, color: tuple[float, float, float], strength: float) -> bpy.types.Material:
    material = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    links = material.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    emission = nodes.new("ShaderNodeEmission")
    set_socket(emission, "Color", (*color, 1.0))
    set_socket(emission, "Strength", strength)
    links.new(emission.outputs["Emission"], output.inputs["Surface"])
    material.diffuse_color = (*color, 1.0)
    return material


def build_materials(profile: dict) -> dict[str, bpy.types.Material]:
    """Create every material named in the character's material definition."""
    specs = profile["materials"]["materials"]
    built: dict[str, bpy.types.Material] = {}
    for key, spec in specs.items():
        name = f"Kael_{key}"
        shader = spec.get("shader", "principled")
        color = _color(profile, spec["color"])
        if shader == "emission":
            built[key] = _emission(name, color, float(spec.get("strength", 1.0)))
        else:
            resolved = {key: value for key, value in spec.items() if key != "color"}
            if "subsurface_color" in resolved:
                resolved["subsurface_color"] = _color(profile, resolved["subsurface_color"])
            material, _ = _principled({"name": name, "color": color, **resolved})
            built[key] = material
    return built
