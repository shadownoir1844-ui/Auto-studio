"""Layered clothing: undershirt, asymmetrical hooded jacket, trousers and boots.

Every garment is a shell that is shrinkwrapped onto the body and then thickened,
so it sits on the figure instead of floating around it.
"""

from __future__ import annotations

from autostudio.common import add_cylinder, add_sphere

from .primitives import add_torus

from . import fit


def _shell(name, body, centre, radius, scale, material, collection, offset=0.012, thickness=0.010):
    obj = add_sphere(name, centre, radius, scale=scale, material=material, collection=collection,
                     segments=32, rings=20)
    fit.shrinkwrap(obj, body, offset=offset)
    fit.solidify(obj, thickness=thickness)
    fit.smooth_by_angle(obj, 55.0)
    return obj


def build_clothing(metrics: dict, materials: dict, collection, body) -> list:
    m = metrics
    parts = []
    torso_z = (m["hip"] + m["shoulder"]) / 2.0
    torso_half = (m["shoulder"] - m["hip"]) / 2.0

    parts.append(
        _shell("Kael_Undershirt", body, (0.0, 0.0, torso_z),
               torso_half * 1.02, (1.02, 0.86, 1.0), materials["jacket_panel"], collection,
               offset=0.008, thickness=0.008)
    )

    # Jacket body, deliberately asymmetric: the left panel hangs longer.
    jacket = _shell("Kael_Jacket", body, (0.0, 0.0, torso_z + torso_half * 0.05),
                    torso_half * 1.06, (1.08, 0.92, 1.02), materials["jacket"], collection,
                    offset=0.022, thickness=0.014)
    parts.append(jacket)
    left_panel = _shell(
        "Kael_Jacket_LeftPanel", body,
        (m["shoulder_width"] * 0.22, -m["chest_depth"] * 0.30, torso_z - torso_half * 0.45),
        torso_half * 0.62, (0.75, 0.55, 1.25), materials["jacket"], collection,
        offset=0.026, thickness=0.012,
    )
    parts.append(left_panel)

    # Collar and hood resting behind the neck.
    collar = add_torus(
        "Kael_Jacket_Collar",
        (0.0, 0.0, m["shoulder"] + 0.012),
        major_radius=m["neck_radius"] * 1.55, minor_radius=m["neck_radius"] * 0.42,
        material=materials["jacket_panel"], collection=collection,
    )
    parts.append(collar)
    hood = add_sphere(
        "Kael_Jacket_Hood", (0.0, m["chest_depth"] * 0.55, m["shoulder"] - 0.02),
        m["neck_radius"] * 2.1, scale=(1.25, 0.85, 0.95),
        material=materials["jacket"], collection=collection,
    )
    fit.solidify(hood, 0.014)
    fit.smooth_by_angle(hood, 60.0)
    parts.append(hood)

    # Trousers: one shell per leg, shrinkwrapped to the body.
    for side in (1.0, -1.0):
        suffix = "L" if side > 0 else "R"
        x = side * m["hip_width"] * 0.26
        for index, (z, radius) in enumerate(
            ((m["hip"] - 0.02, m["thigh_radius"] * 1.12), (m["knee"], m["shin_radius"] * 1.35),
             (m["ankle"] + 0.05, m["shin_radius"] * 1.10))
        ):
            leg = add_cylinder(
                f"Kael_Trouser_{suffix}_{index}", (x, 0.0, z),
                radius=radius, depth=(m["hip"] - m["ankle"]) / 3.2,
                material=materials["trousers"], collection=collection, bevel=radius * 0.18,
            )
            fit.shrinkwrap(leg, body, offset=0.010)
            parts.append(leg)

    # Tactical boots: chunky, with a separate sole and ankle cuff.
    for side in (1.0, -1.0):
        suffix = "L" if side > 0 else "R"
        x = side * m["hip_width"] * 0.23
        boot = add_sphere(
            f"Kael_Boot_{suffix}", (x, -0.035, m["ankle"] * 0.52),
            m["shin_radius"] * 1.30, scale=(1.0, 1.85, 1.15),
            material=materials["boots"], collection=collection,
        )
        sole = add_cylinder(
            f"Kael_BootSole_{suffix}", (x, -0.045, m["ankle"] * 0.14),
            radius=m["shin_radius"] * 1.35, depth=m["ankle"] * 0.26,
            scale=(1.0, 1.9, 1.0), material=materials["boots"], collection=collection,
            bevel=0.006,
        )
        cuff = add_cylinder(
            f"Kael_BootCuff_{suffix}", (x, 0.0, m["ankle"] * 1.55),
            radius=m["shin_radius"] * 1.18, depth=m["ankle"] * 0.55,
            material=materials["boots"], collection=collection, bevel=0.006,
        )
        for obj in (boot, sole, cuff):
            fit.smooth_by_angle(obj, 45.0)
        parts.extend([boot, sole, cuff])

    return parts
