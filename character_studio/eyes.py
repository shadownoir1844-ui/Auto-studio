"""Detailed eyes: sclera, iris, pupil and a specular catchlight."""

from __future__ import annotations

import math

from autostudio.common import add_sphere

from . import fit


def build_eyes(metrics: dict, materials: dict, collection) -> list:
    """Build both eyes from concentric shells so the iris reads at close range."""
    m = metrics
    head_w = m["head_width"] / 2.0
    head_d = m["head_depth"] / 2.0
    eye_z = m["eye"]
    radius = m["head_height"] * 0.072
    parts = []

    for side in (1.0, -1.0):
        suffix = "L" if side > 0 else "R"
        x = side * head_w * 0.40
        y = -head_d * 0.86

        sclera = add_sphere(
            f"Kael_Eye_{suffix}", (x, y, eye_z), radius,
            scale=(1.0, 0.72, 0.94), material=materials["sclera"], collection=collection,
            segments=32, rings=20,
        )
        iris = add_sphere(
            f"Kael_Iris_{suffix}", (x, y - radius * 0.52, eye_z), radius * 0.52,
            scale=(1.0, 0.38, 1.0), material=materials["iris"], collection=collection,
        )
        pupil = add_sphere(
            f"Kael_Pupil_{suffix}", (x, y - radius * 0.66, eye_z), radius * 0.24,
            scale=(1.0, 0.30, 1.0), material=materials["pupil"], collection=collection,
        )
        catchlight = add_sphere(
            f"Kael_Catchlight_{suffix}",
            (x - side * radius * 0.22, y - radius * 0.70, eye_z + radius * 0.26),
            radius * 0.11,
            material=materials["eye_highlight"],
            collection=collection,
            segments=16,
            rings=8,
        )
        # A thin lid line keeps the eye from looking like a pasted sphere.
        lash = add_sphere(
            f"Kael_LashLine_{suffix}",
            (x, y - radius * 0.18, eye_z + radius * 0.52),
            radius * 0.62,
            scale=(1.15, 0.42, 0.16),
            rotation=(0.0, math.radians(-6.0 * side), 0.0),
            material=materials["pupil"],
            collection=collection,
        )
        parts.extend([sclera, iris, pupil, catchlight, lash])

    for obj in parts:
        fit.smooth_by_angle(obj, 60.0)
    return parts
