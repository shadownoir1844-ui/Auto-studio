"""Human base mesh providers.

The production path is MPFB2, which builds a real anatomical human from CC0 base mesh
data and adds a standard rig. A procedural loft body exists only as an explicit opt-in
substitute: it is never used silently, because a substitute character that ignores the
art direction is worse than a clear failure.
"""

from __future__ import annotations

import importlib
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

from autostudio.common import get_collection, move_to_collection, shade_smooth, world_bounds


PROVIDER_MPFB = "mpfb"
PROVIDER_PROCEDURAL = "procedural"
SEGMENTS = 16


class CharacterBuildError(RuntimeError):
    """Raised when the real human cannot be generated and the fallback is disabled."""


def build_body(provider: str = PROVIDER_MPFB, metrics: dict | None = None, collection=None,
               pack_archive=None, allow_fallback: bool = False, log=print) -> dict:
    """Build the body. The procedural substitute is only used when explicitly allowed."""
    if provider not in (PROVIDER_MPFB, PROVIDER_PROCEDURAL):
        raise ValueError(f"unknown provider {provider!r}; use {PROVIDER_MPFB!r} or {PROVIDER_PROCEDURAL!r}")

    if provider == PROVIDER_PROCEDURAL:
        log("  using the procedural body because it was requested explicitly")
        body = _procedural_body(metrics, collection, log)
        body["warnings"] = ["procedural body requested explicitly, not the production path"]
        return body

    try:
        body = _mpfb_body(metrics, collection, pack_archive, log)
    except Exception as exc:  # noqa: BLE001 - either re-raised or explicitly downgraded
        if not allow_fallback:
            raise CharacterBuildError(
                "MPFB could not generate the human, so character generation stopped.\n"
                f"  reason: {exc}\n"
                "  The procedural substitute is disabled by default because it does not meet the "
                "art direction. Re-run with --allow-fallback only to debug the pipeline."
            ) from exc
        log(f"  WARNING: MPFB failed ({exc})")
        log("  --allow-fallback was passed, so the procedural substitute is used")
        body = _procedural_body(metrics, collection, log)
        body["warnings"] = [f"MPFB failed and the fallback was explicitly allowed: {exc}"]
        return body

    body["warnings"] = []
    return body


# --------------------------------------------------------------------------- MPFB


def _diagnose(report: dict) -> str:
    if not report.get("installed_on_disk"):
        return (
            "MPFB is not installed in Blender's user extension repository. "
            "Run the installation step again, or upload the MPFB zip when prompted."
        )
    if not report.get("activated"):
        return (
            f"MPFB is on disk at {report.get('installed_path')} but Blender could not activate it. "
            f"Enable it with: bpy.ops.preferences.addon_enable(module='{report.get('module')}')"
        )
    return (
        f"MPFB is installed at {report.get('installed_path')} but does not import: "
        f"{report.get('error')}"
    )


def _mpfb_body(metrics: dict, collection, pack_archive, log) -> dict:
    from . import mpfb_runtime

    report = mpfb_runtime.status(log=log)
    if not report["importable"]:
        raise CharacterBuildError(_diagnose(report))
    log(f"  MPFB {report['version']} importable from {report['package']}")

    services = mpfb_runtime.services()
    asset_service = services.AssetService
    if not asset_service.system_assets_pack_is_installed():
        if pack_archive is None or not Path(pack_archive).is_file():
            raise CharacterBuildError(
                "the MakeHuman system assets are not installed and no pack archive was supplied"
            )
        log("  installing the CC0 system assets (one time)")
        installed = mpfb_runtime.install_system_assets(Path(pack_archive), log=log)
        if not installed["installed"]:
            raise CharacterBuildError(
                f"the asset pack was extracted but MPFB still reports no system assets: {installed}"
            )

    macro = services.TargetService.get_default_macro_info_dict()
    macro["gender"] = 1.0
    macro["age"] = 0.35
    for race in ("african", "asian", "caucasian"):
        macro["race"][race] = 1.0 / 3.0

    log("  generating the MPFB base mesh")
    human = services.HumanService.create_human(scale=0.1, macro_detail_dict=macro)
    if human is None:
        raise CharacterBuildError("MPFB create_human returned no mesh")

    human.name = "Kael_Body"
    move_to_collection(human, collection)

    low, high = world_bounds([human])
    current = high.z - low.z
    if current <= 0.01:
        raise CharacterBuildError(f"MPFB mesh has no usable height ({current})")
    factor = metrics["height"] / current
    human.scale = (factor, factor, factor)
    bpy.context.view_layer.update()
    low, _high = world_bounds([human])
    human.location.z -= low.z

    armature = _add_standard_rig(human, log)
    return {
        "object": human,
        "armature": armature,
        "provider": PROVIDER_MPFB,
        "metrics": metrics,
        "vertex_groups": len(human.vertex_groups),
        "mpfb_version": report["version"],
    }


def _add_standard_rig(human, log):
    bpy.ops.object.select_all(action="DESELECT")
    human.select_set(True)
    bpy.context.view_layer.objects.active = human
    try:
        bpy.ops.mpfb.add_standard_rig()
    except Exception as exc:  # noqa: BLE001 - an unrigged protagonist is not deliverable
        raise CharacterBuildError(
            f"MPFB built the mesh but the standard rig failed: {exc}. "
            "An unrigged character cannot be animated, so the build stopped."
        ) from exc
    armature = next((obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"), None)
    if armature is None:
        raise CharacterBuildError("MPFB reported a successful rig but no armature exists")
    log(f"  rigged with {len(armature.data.bones)} bones")
    return armature


# --------------------------------------------------------------------- procedural


def _ring(bm, center, rx, ry, segments=SEGMENTS, y_shift=0.0):
    return [
        bm.verts.new(
            (
                center[0] + math.cos(2.0 * math.pi * i / segments) * rx,
                center[1] + math.sin(2.0 * math.pi * i / segments) * ry + y_shift,
                center[2],
            )
        )
        for i in range(segments)
    ]


def _loft(bm, sections):
    """Bridge a list of (centre, radius_x, radius_y) rings into one surface."""
    rings = [_ring(bm, centre, rx, ry) for centre, rx, ry in sections]
    for lower, upper in zip(rings, rings[1:]):
        for i in range(len(lower)):
            j = (i + 1) % len(lower)
            bm.faces.new((lower[i], lower[j], upper[j], upper[i]))
    bm.faces.new(tuple(reversed(rings[0])))
    bm.faces.new(tuple(rings[-1]))
    return rings


def _limb(start, end, radius_start, radius_end, steps=5):
    sections = []
    for i in range(steps):
        t = i / (steps - 1)
        centre = tuple(start[k] + (end[k] - start[k]) * t for k in range(3))
        radius = radius_start + (radius_end - radius_start) * t
        sections.append((centre, radius, radius))
    return sections


def _procedural_body(metrics: dict, collection, log) -> dict:
    m = metrics
    hw = m["hip_width"] / 2.0
    sw = m["shoulder_width"] / 2.0
    bm = bmesh.new()

    log("  lofting the torso, neck and head")
    torso = [
        ((0.0, 0.0, m["hip"] - 0.06), hw * 0.88, m["waist_depth"] * 0.62),
        ((0.0, 0.0, m["hip"]), hw, m["waist_depth"] * 0.70),
        ((0.0, 0.0, m["waist"]), hw * 0.82, m["waist_depth"] * 0.55),
        ((0.0, 0.0, m["chest"]), sw * 0.86, m["chest_depth"] * 0.55),
        ((0.0, 0.0, m["shoulder"] - 0.02), sw * 0.96, m["chest_depth"] * 0.52),
        ((0.0, 0.0, m["shoulder"] + 0.03), sw * 0.78, m["chest_depth"] * 0.44),
    ]
    neck = [
        ((0.0, 0.0, m["shoulder"] + 0.02), m["neck_radius"] * 1.25, m["neck_radius"] * 1.15),
        ((0.0, 0.0, m["chin"] - 0.005), m["neck_radius"], m["neck_radius"] * 0.95),
    ]
    head_h = m["head_height"]
    head_w = m["head_width"] / 2.0
    head_d = m["head_depth"] / 2.0
    head = [
        ((0.0, -0.004, m["chin"]), head_w * 0.30, head_d * 0.36),
        ((0.0, -0.006, m["chin"] + head_h * 0.16), head_w * 0.66, head_d * 0.72),
        ((0.0, -0.002, m["chin"] + head_h * 0.36), head_w * 0.90, head_d * 0.94),
        ((0.0, 0.0, m["chin"] + head_h * 0.58), head_w, head_d),
        ((0.0, 0.006, m["chin"] + head_h * 0.80), head_w * 0.88, head_d * 0.90),
        ((0.0, 0.010, m["head_top"]), head_w * 0.46, head_d * 0.50),
    ]
    _loft(bm, torso)
    _loft(bm, neck)
    _loft(bm, head)

    log("  lofting arms and legs")
    for side in (1.0, -1.0):
        shoulder = (side * (sw * 0.92), 0.0, m["shoulder"])
        elbow = (side * (sw + m["arm_radius"]), 0.0, m["elbow"])
        wrist = (side * (sw + m["arm_radius"] * 1.4), 0.0, m["wrist"])
        _loft(bm, _limb(shoulder, elbow, m["arm_radius"] * 1.35, m["arm_radius"]))
        _loft(bm, _limb(elbow, wrist, m["arm_radius"] * 1.05, m["arm_radius"] * 0.80))
        hip = (side * m["hip_width"] * 0.26, 0.0, m["hip"] - 0.02)
        knee = (side * m["hip_width"] * 0.24, 0.0, m["knee"])
        ankle = (side * m["hip_width"] * 0.23, 0.0, m["ankle"])
        _loft(bm, _limb(hip, knee, m["thigh_radius"], m["shin_radius"] * 1.15))
        _loft(bm, _limb(knee, ankle, m["shin_radius"] * 1.05, m["shin_radius"] * 0.72))
        foot = [
            ((side * m["hip_width"] * 0.23, 0.02, m["ankle"]), m["shin_radius"] * 0.75, m["shin_radius"] * 0.9),
            ((side * m["hip_width"] * 0.23, -0.06, m["ankle"] * 0.55), m["shin_radius"] * 0.85, m["shin_radius"] * 1.1),
            ((side * m["hip_width"] * 0.23, -0.13, m["ankle"] * 0.35), m["shin_radius"] * 0.70, m["shin_radius"] * 0.8),
        ]
        _loft(bm, foot)

    log("  adding nose and ears")
    nose_y = -head_d * 0.98
    nose = [
        ((0.0, nose_y, m["eye"] - head_h * 0.10), head_w * 0.10, head_d * 0.10),
        ((0.0, nose_y - head_h * 0.045, m["eye"] - head_h * 0.155), head_w * 0.13, head_d * 0.09),
    ]
    _loft(bm, nose)
    for side in (1.0, -1.0):
        ear = [
            ((side * head_w * 0.94, 0.01, m["eye"] - head_h * 0.02), head_h * 0.030, head_h * 0.012),
            ((side * head_w * 1.06, 0.01, m["eye"] - head_h * 0.02), head_h * 0.045, head_h * 0.020),
        ]
        _loft(bm, ear)

    mesh = bpy.data.meshes.new("Kael_Body_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.name = "Kael_Body_Mesh"

    body = bpy.data.objects.new("Kael_Body", mesh)
    collection.objects.link(body)
    shade_smooth(body)
    subdivision = body.modifiers.new("Kael_Smooth", "SUBSURF")
    subdivision.levels = 1
    subdivision.render_levels = 1

    armature = _procedural_rig(m, collection, body, log)
    return {
        "object": body,
        "armature": armature,
        "provider": PROVIDER_PROCEDURAL,
        "metrics": m,
        "vertex_groups": len(body.vertex_groups),
    }


def _procedural_rig(m: dict, collection, body, log):
    """Standard humanoid armature, then automatic weights."""
    armature_data = bpy.data.armatures.new("kael_rig")
    armature = bpy.data.objects.new("kael_rig", armature_data)
    collection.objects.link(armature)
    bpy.context.view_layer.objects.active = armature
    bpy.ops.object.mode_set(mode="EDIT")

    sw = m["shoulder_width"] / 2.0
    bones = {
        "root": ((0.0, 0.0, 0.0), (0.0, 0.0, 0.10), None),
        "hips": ((0.0, 0.0, m["hip"]), (0.0, 0.0, m["waist"]), "root"),
        "spine": ((0.0, 0.0, m["waist"]), (0.0, 0.0, m["chest"]), "hips"),
        "chest": ((0.0, 0.0, m["chest"]), (0.0, 0.0, m["shoulder"]), "spine"),
        "neck": ((0.0, 0.0, m["shoulder"]), (0.0, 0.0, m["chin"]), "chest"),
        "head": ((0.0, 0.0, m["chin"]), (0.0, 0.0, m["head_top"]), "neck"),
    }
    for side, suffix in ((1.0, "L"), (-1.0, "R")):
        bones[f"shoulder.{suffix}"] = (
            (side * sw * 0.18, 0.0, m["shoulder"] - 0.01),
            (side * sw, 0.0, m["shoulder"]),
            "chest",
        )
        bones[f"upper_arm.{suffix}"] = (
            (side * sw, 0.0, m["shoulder"]),
            (side * (sw + m["arm_radius"]), 0.0, m["elbow"]),
            f"shoulder.{suffix}",
        )
        bones[f"forearm.{suffix}"] = (
            (side * (sw + m["arm_radius"]), 0.0, m["elbow"]),
            (side * (sw + m["arm_radius"] * 1.4), 0.0, m["wrist"]),
            f"upper_arm.{suffix}",
        )
        bones[f"hand.{suffix}"] = (
            (side * (sw + m["arm_radius"] * 1.4), 0.0, m["wrist"]),
            (side * (sw + m["arm_radius"] * 1.4), -0.02, m["wrist"] - m["hand_length"] * 0.8),
            f"forearm.{suffix}",
        )
        bones[f"thigh.{suffix}"] = (
            (side * m["hip_width"] * 0.26, 0.0, m["hip"]),
            (side * m["hip_width"] * 0.24, 0.0, m["knee"]),
            "hips",
        )
        bones[f"shin.{suffix}"] = (
            (side * m["hip_width"] * 0.24, 0.0, m["knee"]),
            (side * m["hip_width"] * 0.23, 0.0, m["ankle"]),
            f"thigh.{suffix}",
        )
        bones[f"foot.{suffix}"] = (
            (side * m["hip_width"] * 0.23, 0.0, m["ankle"]),
            (side * m["hip_width"] * 0.23, -0.14, m["ankle"] * 0.3),
            f"shin.{suffix}",
        )

    created = {}
    for name, (head, tail, parent) in bones.items():
        edit_bone = armature_data.edit_bones.new(name)
        edit_bone.head = Vector(head)
        edit_bone.tail = Vector(tail)
        if parent is not None:
            edit_bone.parent = created[parent]
        created[name] = edit_bone
    bpy.ops.object.mode_set(mode="OBJECT")

    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    armature.select_set(True)
    bpy.context.view_layer.objects.active = armature
    try:
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
        log(f"  rigged with {len(armature_data.bones)} bones and automatic weights")
    except Exception as exc:  # noqa: BLE001 - keep the mesh usable without weights
        log(f"  warning: automatic weights failed ({exc}); parenting without weights")
        body.parent = armature
    return armature
