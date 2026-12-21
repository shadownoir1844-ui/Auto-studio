"""The mechanical left forearm: segmented shell, articulated fingers, cyan detail.

This is the character's signature hardware, so it is built as real geometry:
segments, joint rings, an articulated hand and restrained emissive strips.
"""

from __future__ import annotations

import math

from autostudio.common import add_cylinder, add_sphere

from . import fit
from .primitives import add_box, add_torus, add_triangle_prism


def build_mech_arm(metrics: dict, materials: dict, collection) -> list:
    m = metrics
    sw = m["shoulder_width"] / 2.0
    x = sw + m["arm_radius"] * 1.15
    elbow_z = m["elbow"]
    wrist_z = m["wrist"]
    span = elbow_z - wrist_z
    radius = m["arm_radius"] * 1.28
    parts = []

    core = add_cylinder(
        "Kael_Mech_Forearm", (x, 0.0, (elbow_z + wrist_z) / 2.0),
        radius=radius, depth=span, material=materials["mech_steel"], collection=collection,
        bevel=radius * 0.12, vertices=24,
    )
    parts.append(core)

    # Segment rings give the arm its machined, jointed read.
    for index, t in enumerate((0.08, 0.38, 0.68, 0.94)):
        ring = add_torus(
            f"Kael_Mech_Ring_{index}", (x, 0.0, wrist_z + span * t),
            major_radius=radius * 1.04, minor_radius=radius * 0.10,
            material=materials["armor"], collection=collection, major_segments=24, minor_segments=8,
        )
        parts.append(ring)

    # Elbow and wrist joints.
    for name, z, scale in (("Elbow", elbow_z, 1.12), ("Wrist", wrist_z, 0.92)):
        joint = add_sphere(
            f"Kael_Mech_{name}Joint", (x, 0.0, z), radius * scale,
            material=materials["mech_steel"], collection=collection,
        )
        parts.append(joint)

    # Cyan strips: hardware only, never on cloth.
    for index, (t, height) in enumerate(((0.22, 0.020), (0.52, 0.016), (0.80, 0.012))):
        strip = add_box(
            f"Kael_Mech_Glow_{index}", (x + radius * 0.92, -radius * 0.30, wrist_z + span * t),
            size=(radius * 0.10, radius * 0.34, span * height),
            material=materials["cyan_glow"], collection=collection,
        )
        parts.append(strip)

    # Ancient geometric inscriptions cut into the outer plate.
    for index in range(3):
        glyph = add_box(
            f"Kael_Mech_Glyph_{index}",
            (x + radius * 0.95, radius * 0.28, wrist_z + span * (0.30 + 0.18 * index)),
            size=(radius * 0.06, radius * 0.22, span * 0.035),
            material=materials["inscription"], collection=collection,
        )
        parts.append(glyph)
    insignia = add_triangle_prism(
        "Kael_Mech_Insignia", (x + radius * 1.02, -radius * 0.15, wrist_z + span * 0.62),
        size=radius * 0.62, depth=radius * 0.10,
        rotation=(math.radians(90.0), 0.0, 0.0),
        material=materials["insignia"], collection=collection,
    )
    parts.append(insignia)

    # Hand: palm plus four articulated fingers and an opposed thumb.
    palm_z = wrist_z - m["hand_length"] * 0.22
    palm = add_box(
        "Kael_Mech_Palm", (x, -m["hand_length"] * 0.10, palm_z),
        size=(radius * 1.45, m["hand_length"] * 0.34, m["hand_length"] * 0.40),
        material=materials["mech_steel"], collection=collection,
    )
    parts.append(palm)
    palm_glow = add_box(
        "Kael_Mech_PalmGlow", (x, -m["hand_length"] * 0.26, palm_z),
        size=(radius * 0.75, radius * 0.12, m["hand_length"] * 0.10),
        material=materials["cyan_glow"], collection=collection,
    )
    parts.append(palm_glow)

    finger_length = m["hand_length"] * 0.42
    for finger in range(4):
        offset = (finger - 1.5) * radius * 0.52
        for segment in range(3):
            length = finger_length * (0.42 - 0.06 * segment)
            z = palm_z - m["hand_length"] * 0.20 - sum(
                finger_length * (0.42 - 0.06 * s) for s in range(segment)
            ) - length / 2.0
            knuckle = add_box(
                f"Kael_Mech_Finger_{finger}_{segment}",
                (x + offset, -m["hand_length"] * 0.16, z),
                size=(radius * 0.30, radius * 0.42, length),
                material=materials["mech_steel"], collection=collection,
            )
            parts.append(knuckle)
            if segment < 2:
                pin = add_cylinder(
                    f"Kael_Mech_FingerPin_{finger}_{segment}",
                    (x + offset, -m["hand_length"] * 0.16, z + length / 2.0),
                    radius=radius * 0.16, depth=radius * 0.42,
                    rotation=(0.0, math.radians(90.0), 0.0),
                    material=materials["armor"], collection=collection, vertices=12,
                )
                parts.append(pin)

    thumb_base = (x + radius * 0.85, -m["hand_length"] * 0.16, palm_z - m["hand_length"] * 0.04)
    for segment in range(2):
        thumb = add_box(
            f"Kael_Mech_Thumb_{segment}",
            (thumb_base[0] + radius * 0.10 * segment, thumb_base[1],
             thumb_base[2] - m["hand_length"] * 0.16 * (segment + 0.5)),
            size=(radius * 0.34, radius * 0.40, m["hand_length"] * 0.20),
            material=materials["mech_steel"], collection=collection,
        )
        parts.append(thumb)

    for obj in parts:
        fit.smooth_by_angle(obj, 35.0)
    return parts
