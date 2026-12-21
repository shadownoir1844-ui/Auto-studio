"""Accessories: the ARC insignia, jacket inscriptions and a utility belt."""

from __future__ import annotations

import math

from autostudio.common import add_cylinder

from .primitives import add_box, add_torus, add_triangle_prism


def build_accessories(metrics: dict, materials: dict, collection) -> list:
    m = metrics
    parts = []

    # Chest insignia, on the left panel where the jacket opens.
    chest = add_triangle_prism(
        "Kael_Insignia_Chest",
        (m["shoulder_width"] * 0.26, -m["chest_depth"] * 0.46, m["chest"] + 0.02),
        size=m["head_height"] * 0.16, depth=0.006,
        material=materials["insignia"], collection=collection,
    )
    parts.append(chest)

    # Geometric inscriptions across the right jacket shoulder.
    for index in range(4):
        glyph = add_box(
            f"Kael_Inscription_{index}",
            (-m["shoulder_width"] * (0.20 + 0.055 * index), -m["chest_depth"] * 0.42,
             m["shoulder"] - m["head_height"] * (0.05 + 0.045 * index)),
            size=(m["head_height"] * 0.11, 0.005, m["head_height"] * 0.012),
            rotation=(0.0, 0.0, math.radians(-12.0)),
            material=materials["inscription"], collection=collection,
        )
        parts.append(glyph)

    # Utility belt with a machined buckle.
    belt = add_torus(
        "Kael_Belt", (0.0, 0.0, m["waist"] - 0.02),
        major_radius=m["hip_width"] * 0.42, minor_radius=m["hip_width"] * 0.045,
        rotation=(math.radians(90.0), 0.0, 0.0),
        material=materials["jacket_panel"], collection=collection,
        major_segments=32, minor_segments=8,
    )
    parts.append(belt)
    buckle = add_box(
        "Kael_Belt_Buckle", (0.0, -m["waist_depth"] * 0.55, m["waist"] - 0.02),
        size=(m["hip_width"] * 0.14, 0.012, m["hip_width"] * 0.09),
        material=materials["mech_steel"], collection=collection,
    )
    parts.append(buckle)

    # A small canister on the belt, useful in later episodes.
    canister = add_cylinder(
        "Kael_Belt_Canister", (m["hip_width"] * 0.34, m["waist_depth"] * 0.42, m["waist"] - 0.03),
        radius=m["hip_width"] * 0.055, depth=m["hip_width"] * 0.14,
        material=materials["armor"], collection=collection, bevel=0.004, vertices=20,
    )
    parts.append(canister)
    return parts
