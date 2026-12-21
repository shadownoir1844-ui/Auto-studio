"""Lightweight left shoulder armour: a stand-off plate with a machined rim."""

from __future__ import annotations

import math

from autostudio.common import add_sphere

from . import fit
from .primitives import add_torus


def build_armor(metrics: dict, materials: dict, collection) -> list:
    m = metrics
    shoulder_x = m["shoulder_width"] / 2.0
    plate_centre = (shoulder_x * 0.92, 0.0, m["shoulder"] + m["head_height"] * 0.055)
    radius = m["shoulder_width"] * 0.19

    plate = add_sphere(
        "Kael_Pauldron_L", plate_centre, radius,
        scale=(1.15, 1.0, 0.72),
        rotation=(0.0, math.radians(-16.0), 0.0),
        material=materials["armor"], collection=collection, segments=32, rings=16,
    )
    rim = add_torus(
        "Kael_Pauldron_Rim_L", (plate_centre[0], plate_centre[1], plate_centre[2] - radius * 0.30),
        major_radius=radius * 0.92, minor_radius=radius * 0.07,
        rotation=(0.0, math.radians(-16.0), 0.0),
        material=materials["mech_steel"], collection=collection,
    )
    strap = add_sphere(
        "Kael_Pauldron_Strap_L", (shoulder_x * 0.55, 0.0, m["shoulder"] + 0.01),
        radius * 0.55, scale=(1.0, 0.55, 0.30),
        material=materials["jacket_panel"], collection=collection,
    )

    for obj in (plate, rim):
        fit.smooth_by_angle(obj, 40.0)
    return [plate, rim, strap]
