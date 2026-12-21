"""The AutoToon mascot: a cute blue robot assembled from rounded primitives.

``build_character`` returns a dictionary describing the finished rig so the
camera module and future animation episodes can reuse it.
"""

from __future__ import annotations

import math

import bpy
from mathutils import Vector

from .common import (
    add_empty,
    add_cylinder,
    add_segment,
    add_sphere,
    get_collection,
    make_material,
    parent_to,
    world_bounds,
)

DEFAULT_HEIGHT = 2.0

PALETTE = {
    "body": (0.13, 0.42, 0.92),
    "body_dark": (0.06, 0.22, 0.60),
    "panel": (0.86, 0.93, 1.00),
    "white": (0.96, 0.97, 1.00),
    "eye": (0.02, 0.03, 0.06),
    "blush": (1.00, 0.50, 0.58),
    "yellow": (1.00, 0.79, 0.12),
    "joint": (0.52, 0.60, 0.72),
}


def _build_materials() -> dict[str, bpy.types.Material]:
    return {
        "body": make_material("AutoToon_Body", PALETTE["body"], roughness=0.32, metallic=0.15),
        "body_dark": make_material(
            "AutoToon_BodyDark", PALETTE["body_dark"], roughness=0.30, metallic=0.25
        ),
        "panel": make_material("AutoToon_Panel", PALETTE["panel"], roughness=0.22, metallic=0.05),
        "white": make_material("AutoToon_White", PALETTE["white"], roughness=0.28, metallic=0.05),
        "eye": make_material("AutoToon_Eye", PALETTE["eye"], roughness=0.10),
        "blush": make_material("AutoToon_Blush", PALETTE["blush"], roughness=0.60),
        "yellow": make_material(
            "AutoToon_AntennaGlow", PALETTE["yellow"], roughness=0.25, emission_strength=2.5
        ),
        "joint": make_material("AutoToon_Joint", PALETTE["joint"], roughness=0.28, metallic=0.70),
    }


def build_character(
    location=(0.0, 0.0, 0.0),
    height: float = DEFAULT_HEIGHT,
    collection_name: str = "AutoToon_Robot",
) -> dict:
    """Build the mascot and return references other modules can reuse."""
    factor = height / DEFAULT_HEIGHT
    collection = get_collection(collection_name)
    materials = _build_materials()
    parts: list[bpy.types.Object] = []

    def at(x: float, y: float, z: float) -> Vector:
        return Vector(
            (location[0] + x * factor, location[1] + y * factor, location[2] + z * factor)
        )

    def keep(obj: bpy.types.Object) -> bpy.types.Object:
        parts.append(obj)
        return obj

    # Torso, hips and chest panel.
    keep(
        add_sphere(
            "Robot_Torso",
            at(0.0, 0.0, 0.95),
            0.50 * factor,
            scale=(1.05, 0.92, 1.18),
            material=materials["body"],
            collection=collection,
        )
    )
    keep(
        add_sphere(
            "Robot_Hips",
            at(0.0, 0.0, 0.42),
            0.36 * factor,
            scale=(1.15, 0.95, 0.75),
            material=materials["body_dark"],
            collection=collection,
        )
    )
    keep(
        add_sphere(
            "Robot_ChestPanel",
            at(0.0, -0.33, 0.98),
            0.30 * factor,
            scale=(0.95, 0.45, 0.90),
            material=materials["panel"],
            collection=collection,
        )
    )
    keep(
        add_sphere(
            "Robot_ChestLight",
            at(0.0, -0.46, 1.10),
            0.07 * factor,
            material=materials["yellow"],
            collection=collection,
        )
    )

    # Neck and head.
    keep(
        add_cylinder(
            "Robot_Neck",
            at(0.0, 0.0, 1.48),
            radius=0.22 * factor,
            depth=0.14 * factor,
            material=materials["joint"],
            collection=collection,
            bevel=0.02 * factor,
        )
    )
    keep(
        add_sphere(
            "Robot_Head",
            at(0.0, 0.0, 1.98),
            0.62 * factor,
            scale=(1.0, 0.94, 0.90),
            material=materials["body"],
            collection=collection,
        )
    )
    for side in (-1.0, 1.0):
        keep(
            add_cylinder(
                "Robot_EarL" if side < 0 else "Robot_EarR",
                at(side * 0.62, 0.0, 1.98),
                radius=0.10 * factor,
                depth=0.07 * factor,
                rotation=(0.0, math.radians(90.0), 0.0),
                material=materials["joint"],
                collection=collection,
                bevel=0.015 * factor,
            )
        )

    # Expressive eyes: white sclera, dark pupils, bright highlights, raised brows.
    for side in (-1.0, 1.0):
        suffix = "L" if side < 0 else "R"
        keep(
            add_sphere(
                f"Robot_EyeWhite_{suffix}",
                at(side * 0.22, -0.50, 2.02),
                0.17 * factor,
                scale=(1.0, 0.62, 1.12),
                material=materials["white"],
                collection=collection,
            )
        )
        keep(
            add_sphere(
                f"Robot_Pupil_{suffix}",
                at(side * 0.22, -0.60, 2.00),
                0.088 * factor,
                material=materials["eye"],
                collection=collection,
            )
        )
        keep(
            add_sphere(
                f"Robot_Highlight_{suffix}",
                at(side * 0.255, -0.655, 2.055),
                0.028 * factor,
                material=materials["white"],
                collection=collection,
            )
        )
        keep(
            add_sphere(
                f"Robot_Brow_{suffix}",
                at(side * 0.22, -0.50, 2.26),
                0.10 * factor,
                scale=(1.25, 0.42, 0.34),
                rotation=(0.0, math.radians(-14.0 * side), 0.0),
                material=materials["body_dark"],
                collection=collection,
            )
        )
        keep(
            add_sphere(
                f"Robot_Blush_{suffix}",
                at(side * 0.40, -0.40, 1.86),
                0.085 * factor,
                scale=(1.0, 0.50, 0.62),
                material=materials["blush"],
                collection=collection,
            )
        )

    # A small smile drawn as an arc of spheres so it reads at low resolution.
    for index in range(5):
        t = (index - 2) / 2.0
        keep(
            add_sphere(
                f"Robot_Smile_{index}",
                at(0.11 * t, -0.56, 1.80 - 0.05 * (1.0 - t * t)),
                0.032 * factor,
                material=materials["eye"],
                collection=collection,
            )
        )

    # Yellow antenna: base ring, metal rod and glowing tip.
    keep(
        add_cylinder(
            "Robot_AntennaBase",
            at(0.0, 0.0, 2.52),
            radius=0.10 * factor,
            depth=0.07 * factor,
            material=materials["joint"],
            collection=collection,
            bevel=0.015 * factor,
        )
    )
    keep(
        add_cylinder(
            "Robot_AntennaRod",
            at(0.0, 0.0, 2.70),
            radius=0.035 * factor,
            depth=0.34 * factor,
            material=materials["joint"],
            collection=collection,
        )
    )
    keep(
        add_sphere(
            "Robot_AntennaTip",
            at(0.0, 0.0, 2.90),
            0.125 * factor,
            material=materials["yellow"],
            collection=collection,
        )
    )

    # Arms with white hands, legs with rounded feet.
    for side in (-1.0, 1.0):
        suffix = "L" if side < 0 else "R"
        keep(
            add_sphere(
                f"Robot_Shoulder_{suffix}",
                at(side * 0.54, 0.0, 1.28),
                0.15 * factor,
                material=materials["joint"],
                collection=collection,
            )
        )
        keep(
            add_segment(
                f"Robot_Arm_{suffix}",
                at(side * 0.56, 0.0, 1.26),
                at(side * 0.86, -0.04, 0.88),
                radius=0.10 * factor,
                material=materials["body"],
                collection=collection,
            )
        )
        keep(
            add_sphere(
                f"Robot_Hand_{suffix}",
                at(side * 0.90, -0.06, 0.80),
                0.17 * factor,
                material=materials["white"],
                collection=collection,
            )
        )
        keep(
            add_segment(
                f"Robot_Leg_{suffix}",
                at(side * 0.22, 0.0, 0.40),
                at(side * 0.24, -0.02, 0.20),
                radius=0.115 * factor,
                material=materials["body_dark"],
                collection=collection,
            )
        )
        keep(
            add_sphere(
                f"Robot_Foot_{suffix}",
                at(side * 0.24, -0.08, 0.12),
                0.19 * factor,
                scale=(1.0, 1.30, 0.62),
                material=materials["body_dark"],
                collection=collection,
            )
        )

    root = add_empty("AutoToon_Robot_Root", location=at(0.0, 0.0, 0.0), collection=collection)
    for obj in parts:
        parent_to(obj, root)

    bpy.context.view_layer.update()
    low, high = world_bounds(parts)
    return {
        "root": root,
        "parts": parts,
        "collection": collection,
        "materials": materials,
        "bounds_min": low,
        "bounds_max": high,
        "center": (low + high) / 2.0,
        "height": high.z - low.z,
    }
