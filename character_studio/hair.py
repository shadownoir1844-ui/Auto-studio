"""Layered sculpted hair with the single silver temple streak."""

from __future__ import annotations

import math

from autostudio.common import add_sphere

from . import fit


def build_hair(metrics: dict, materials: dict, collection, seed: int = 20261221) -> list:
    """Build a hair cap plus layered clumps; deterministic, no random module."""
    m = metrics
    head_w = m["head_width"] / 2.0
    head_d = m["head_depth"] / 2.0
    head_h = m["head_height"]
    centre_z = m["chin"] + head_h * 0.62
    parts = []

    cap = add_sphere(
        "Kael_Hair_Cap", (0.0, 0.006, centre_z), head_h * 0.50,
        scale=(head_w / (head_h * 0.50) * 1.05, head_d / (head_h * 0.50) * 1.05, 1.06),
        material=materials["hair_black"], collection=collection, segments=32, rings=20,
    )
    parts.append(cap)

    # Layered clumps around the skull, each angled outward and downward.
    for index in range(14):
        angle = -math.pi * 0.95 + (math.pi * 1.9) * index / 13.0
        wobble = math.sin((index + seed % 7) * 1.7) * 0.5
        radius = head_w * (0.86 + 0.10 * wobble)
        x = math.sin(angle) * radius
        y = math.cos(angle) * head_d * 0.92
        length = head_h * (0.30 + 0.10 * abs(wobble))
        clump = add_sphere(
            f"Kael_Hair_Clump_{index}",
            (x, y, centre_z + head_h * (0.10 - 0.16 * abs(wobble))),
            head_h * 0.10,
            scale=(0.85, 0.85, length / (head_h * 0.10) * 0.42),
            rotation=(math.radians(24.0 * math.cos(angle)), 0.0, -angle * 0.35),
            material=materials["hair_black"],
            collection=collection,
        )
        parts.append(clump)

    # Fringe strands over the forehead, swept to the character's right.
    for index in range(5):
        t = index / 4.0
        strand = add_sphere(
            f"Kael_Hair_Fringe_{index}",
            (-head_w * (0.55 - 1.05 * t), -head_d * 0.72, m["eye"] + head_h * 0.20),
            head_h * 0.055,
            scale=(0.7, 0.7, 2.5),
            rotation=(math.radians(-18.0), math.radians(12.0), math.radians(-22.0 * t)),
            material=materials["hair_black"],
            collection=collection,
        )
        parts.append(strand)

    # The single silver streak: left temple, slightly proud of the fringe.
    streak = add_sphere(
        "Kael_Hair_SilverStreak",
        (head_w * 0.62, -head_d * 0.62, m["eye"] + head_h * 0.16),
        head_h * 0.030,
        scale=(0.55, 0.55, 4.2),
        rotation=(math.radians(-14.0), math.radians(10.0), math.radians(16.0)),
        material=materials["hair_silver"],
        collection=collection,
    )
    parts.append(streak)

    for obj in parts:
        fit.smooth_by_angle(obj, 70.0)
    return parts
