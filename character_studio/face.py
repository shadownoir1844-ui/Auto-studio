"""Facial features: brows, lids and lips placed from the head landmarks."""

from __future__ import annotations

import math

from autostudio.common import add_sphere

from . import fit


def build_face(metrics: dict, materials: dict, collection, head_width: float | None = None) -> list:
    """Add the expressive details that read at portrait distance."""
    m = metrics
    head_w = (head_width if head_width is not None else m["head_width"]) / 2.0
    head_d = m["head_depth"] / 2.0
    face_y = -head_d * 0.97
    eye_z = m["eye"]
    parts = []

    # Brows: slightly angled, giving the neutral-serious expression.
    for side in (1.0, -1.0):
        brow = add_sphere(
            f"Kael_Brow_{'L' if side > 0 else 'R'}",
            (side * head_w * 0.42, face_y * 0.98, eye_z + m["head_height"] * 0.075),
            m["head_height"] * 0.042,
            scale=(2.1, 0.55, 0.42),
            rotation=(0.0, math.radians(9.0 * side), 0.0),
            material=materials["hair_black"],
            collection=collection,
        )
        parts.append(brow)

    # Upper lids: thin caps that cut the eye into a sharper, older shape.
    for side in (1.0, -1.0):
        lid = add_sphere(
            f"Kael_Lid_{'L' if side > 0 else 'R'}",
            (side * head_w * 0.40, face_y * 0.93, eye_z + m["head_height"] * 0.030),
            m["head_height"] * 0.055,
            scale=(1.55, 0.55, 0.55),
            material=materials["skin"],
            collection=collection,
        )
        parts.append(lid)

    # Lips: two shallow bands, deliberately desaturated.
    for index, (offset, scale) in enumerate(((0.0, (1.0, 0.5, 0.34)), (-0.012, (0.86, 0.45, 0.26)))):
        lip = add_sphere(
            f"Kael_Lip_{index}",
            (0.0, face_y * 0.99, m["chin"] + m["head_height"] * (0.20 - offset)),
            m["head_height"] * 0.050,
            scale=scale,
            material=materials["skin_lips"],
            collection=collection,
        )
        parts.append(lip)

    for obj in parts:
        fit.smooth_by_angle(obj)
    return parts
