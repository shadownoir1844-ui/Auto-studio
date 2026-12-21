"""Anthropometric landmarks derived from height and head units.

Pure Python on purpose: every placement in the character is computed from these
numbers, so the same character is produced on every run and every machine.
"""

from __future__ import annotations

# Ratios follow standard anthropometry for a lean 17-year-old, expressed against
# total height H. They are the single source of truth for body proportions.
RATIOS = {
    "chin": 0.867,
    "eye": 0.933,
    "shoulder": 0.818,
    "chest": 0.720,
    "waist": 0.620,
    "hip": 0.520,
    "knee": 0.285,
    "ankle": 0.045,
    "shoulder_width": 0.245,
    "hip_width": 0.190,
    "chest_depth": 0.135,
    "waist_depth": 0.112,
    "neck_radius": 0.052,
    "upper_arm": 0.186,
    "forearm": 0.146,
    "hand": 0.108,
    "thigh_radius": 0.058,
    "shin_radius": 0.040,
    "arm_radius": 0.030,
}


def derive_metrics(height_m: float, head_units: float = 7.5) -> dict:
    """Return landmark heights and widths in metres for the given figure."""
    height = float(height_m)
    if not 1.0 <= height <= 2.5:
        raise ValueError(f"height out of range: {height}")
    head_height = height / float(head_units)

    def z(key: str) -> float:
        return round(height * RATIOS[key], 5)

    return {
        "height": height,
        "head_units": float(head_units),
        "head_height": round(head_height, 5),
        "head_width": round(head_height * 0.72, 5),
        "head_depth": round(head_height * 0.88, 5),
        "head_top": round(height, 5),
        "chin": z("chin"),
        "eye": z("eye"),
        "shoulder": z("shoulder"),
        "chest": z("chest"),
        "waist": z("waist"),
        "hip": z("hip"),
        "knee": z("knee"),
        "ankle": z("ankle"),
        "shoulder_width": round(height * RATIOS["shoulder_width"], 5),
        "hip_width": round(height * RATIOS["hip_width"], 5),
        "chest_depth": round(height * RATIOS["chest_depth"], 5),
        "waist_depth": round(height * RATIOS["waist_depth"], 5),
        "neck_radius": round(height * RATIOS["neck_radius"], 5),
        "upper_arm_length": round(height * RATIOS["upper_arm"], 5),
        "forearm_length": round(height * RATIOS["forearm"], 5),
        "hand_length": round(height * RATIOS["hand"], 5),
        "thigh_radius": round(height * RATIOS["thigh_radius"], 5),
        "shin_radius": round(height * RATIOS["shin_radius"], 5),
        "arm_radius": round(height * RATIOS["arm_radius"], 5),
        "elbow": round(z("shoulder") - height * RATIOS["upper_arm"], 5),
        "wrist": round(z("shoulder") - height * (RATIOS["upper_arm"] + RATIOS["forearm"]), 5),
    }


def shoulder_points(metrics: dict) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Left and right acromion points, left being +X."""
    half = metrics["shoulder_width"] / 2.0
    z = metrics["shoulder"]
    return (half, 0.0, z), (-half, 0.0, z)


def elbow_points(metrics: dict) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    half = metrics["shoulder_width"] / 2.0 + metrics["arm_radius"]
    z = metrics["elbow"]
    return (half, 0.0, z), (-half, 0.0, z)


def wrist_points(metrics: dict) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    half = metrics["shoulder_width"] / 2.0 + metrics["arm_radius"] * 1.4
    z = metrics["wrist"]
    return (half, 0.0, z), (-half, 0.0, z)


def hip_points(metrics: dict) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    half = metrics["hip_width"] * 0.28
    z = metrics["hip"]
    return (half, 0.0, z), (-half, 0.0, z)
