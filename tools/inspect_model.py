"""Inspect an imported character .blend and render diagnostic previews.

Runs inside Blender, never in the Colab kernel:

    blender -b --python tools/inspect_model.py -- \
        --blend /content/drive/MyDrive/character kael/kael.blend \
        --out-dir /content/AutoStudio/output/inspection

The script answers four questions with evidence, not guesses:

* Is the head and hair separable from the body?
* Is clothing a separate object?
* Is there a rig that can actually deform the mesh?
* Are there facial shape keys?

It also lists every object, material and texture, then renders a neutral studio
front view, a portrait and a three-quarter view so the answers can be checked by
eye. The machine-readable report is written next to the renders.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:
    from autostudio import render_setup
except Exception:  # noqa: BLE001 - the inspector still works without the helper
    render_setup = None

ROLE_KEYWORDS = {
    "head": ("head", "face", "skull"),
    "hair": ("hair", "beard", "brow", "lash", "fringe", "ponytail"),
    "eyes": ("eye", "iris", "pupil", "cornea", "sclera"),
    "clothes": ("cloth", "shirt", "pant", "trouser", "dress", "jacket", "coat", "armor",
                "armour", "boot", "shoe", "glove", "belt", "skirt", "robe", "cape", "hood"),
    "body": ("body", "skin", "torso", "base", "human", "figure", "character", "mesh"),
}

FACIAL_KEYWORDS = ("blink", "eye", "smile", "mouth", "jaw", "brow", "cheek", "lip",
                   "viseme", "phoneme", "frown", "grin", "angry", "sad", "surprise",
                   "kiss", "pucker", "nose", "tongue", "teeth", "laugh", "squint")

VIEWS = (
    {"key": "front", "label": "Full body, front", "file": "01_front_full_body.png",
     "width": 720, "height": 1080, "azimuth": 0.0, "elevation": 4.0, "portrait": False},
    {"key": "portrait", "label": "Portrait close-up", "file": "02_portrait.png",
     "width": 900, "height": 900, "azimuth": 0.0, "elevation": 2.0, "portrait": True},
    {"key": "three_quarter", "label": "Three-quarter view", "file": "03_three_quarter.png",
     "width": 900, "height": 1080, "azimuth": 38.0, "elevation": 12.0, "portrait": False},
)


def log(message: str) -> None:
    print(f"[Inspector] {message}", flush=True)


def parse_args() -> argparse.Namespace:
    # Blender keeps the "--" separator in sys.argv; a direct python call does not.
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    parser = argparse.ArgumentParser(description="Inspect a character .blend")
    parser.add_argument("--blend", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--json", default="")
    parser.add_argument("--no-render", action="store_true")
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--allow-gpu", action="store_true", default=True)
    return parser.parse_args(argv)


def role_of(name: str) -> str:
    """Classify an object by name. Order matters: hair and eyes beat the body match."""
    lowered = name.lower()
    for role in ("hair", "eyes", "head", "clothes"):
        if any(token in lowered for token in ROLE_KEYWORDS[role]):
            return role
    if any(token in lowered for token in ROLE_KEYWORDS["body"]):
        return "body"
    return "other"


def active_scene():
    """The scene with the most meshes, which is what a downloaded asset actually uses."""
    scene = bpy.context.scene
    if scene is not None and any(obj.type == "MESH" for obj in scene.objects):
        return scene
    best, best_count = scene, -1
    for candidate in bpy.data.scenes:
        count = sum(1 for obj in candidate.objects if obj.type == "MESH")
        if count > best_count:
            best, best_count = candidate, count
    return best


def object_record(obj) -> dict:
    record = {
        "name": obj.name,
        "type": obj.type,
        "parent": obj.parent.name if obj.parent else None,
        "children": sorted(child.name for child in obj.children),
        "collections": sorted(collection.name for collection in obj.users_collection),
        "location": [round(value, 4) for value in obj.location],
        "dimensions": [round(value, 4) for value in obj.dimensions],
        "hide_viewport": bool(obj.hide_viewport),
        "hide_render": bool(obj.hide_render),
    }
    if obj.type == "MESH":
        record.update({
            "vertices": len(obj.data.vertices),
            "polygons": len(obj.data.polygons),
            "materials": [slot.material.name for slot in obj.material_slots if slot.material],
            "modifiers": [
                {"type": modifier.type,
                 "object": getattr(getattr(modifier, "object", None), "name", None)}
                for modifier in obj.modifiers
            ],
            "vertex_groups": len(obj.vertex_groups),
            "vertex_group_names": [group.name for group in obj.vertex_groups][:200],
            "role": role_of(obj.name),
        })
        keys = obj.data.shape_keys
        record["shape_keys"] = (
            [block.name for block in keys.key_blocks] if keys is not None else []
        )
    if obj.type == "ARMATURE":
        record["bones"] = len(obj.data.bones)
        record["bone_names"] = [bone.name for bone in obj.data.bones][:80]
    return record


def analyse_separation(objects: list[dict]) -> dict:
    """Decide separability from which distinct objects carry which role."""
    meshes = [record for record in objects if record["type"] == "MESH"]
    by_role: dict[str, list[str]] = {role: [] for role in ROLE_KEYWORDS}
    for record in meshes:
        by_role.setdefault(record["role"], []).append(record["name"])

    head = by_role.get("head", [])
    hair = by_role.get("hair", [])
    eyes = by_role.get("eyes", [])
    clothes = by_role.get("clothes", [])
    body = by_role.get("body", [])

    head_names = set(head)
    body_names = set(body)
    # A head object only counts as separable when it is not the same object as the body.
    head_distinct = bool(head_names - body_names)
    hair_distinct = bool(set(hair) - body_names)
    eyes_distinct = bool(set(eyes) - body_names)

    return {
        "mesh_objects": len(meshes),
        "head_objects": head,
        "hair_objects": hair,
        "eye_objects": eyes,
        "clothes_objects": clothes,
        "body_objects": body,
        "unclassified": by_role.get("other", []),
        "head_separable": head_distinct and (hair_distinct or eyes_distinct or len(meshes) > 1),
        "hair_separable": hair_distinct,
        "eyes_separable": eyes_distinct,
        "clothing_separate": bool(set(clothes) - body_names),
        "evidence": (
            "separability is judged by distinct object names; a single merged mesh "
            "cannot be separated without editing"
        ),
    }


def analyse_rig(objects: list[dict]) -> dict:
    armatures = [record for record in objects if record["type"] == "ARMATURE"]
    bone_names: set[str] = set()
    for armature in armatures:
        bone_names.update(armature.get("bone_names", []))

    skinned = []
    groups_total = 0
    matched_total = 0
    for record in objects:
        if record["type"] != "MESH":
            continue
        has_armature_modifier = any(mod["type"] == "ARMATURE" for mod in record["modifiers"])
        parented_to_bone_owner = record["parent"] in {arm["name"] for arm in armatures}
        if has_armature_modifier or parented_to_bone_owner:
            skinned.append(record["name"])
        groups_total += record.get("vertex_groups", 0)

    # Count how many vertex groups line up with real bone names across all meshes.
    for record in objects:
        if record["type"] == "MESH" and bone_names:
            matched_total += sum(
                1 for group in record.get("vertex_group_names", []) if group in bone_names
            )

    actions = [action.name for action in bpy.data.actions]
    animated = bool(actions) or any(
        getattr(obj, "animation_data", None) is not None
        and getattr(obj.animation_data, "action", None) is not None
        for obj in bpy.data.objects
    )

    bones = sum(armature.get("bones", 0) for armature in armatures)
    return {
        "armatures": [armature["name"] for armature in armatures],
        "bone_count": bones,
        "bone_names": sorted(bone_names)[:80],
        "skinned_meshes": skinned,
        "vertex_groups_total": groups_total,
        "vertex_groups_matching_bones": matched_total,
        "actions": actions[:20],
        "has_animation": animated,
        "has_rig": bool(armatures) and bool(skinned) and bones > 0,
        "evidence": (
            "a rig counts only when an armature exists, has bones, and at least one mesh "
            "is bound to it by an armature modifier or parenting"
        ),
    }


def analyse_shape_keys(objects: list[dict]) -> dict:
    meshes_with_keys = {}
    facial_hits: dict[str, list[str]] = {}
    for record in objects:
        keys = record.get("shape_keys") or []
        if not keys:
            continue
        meshes_with_keys[record["name"]] = keys
        hits = [key for key in keys if any(token in key.lower() for token in FACIAL_KEYWORDS)]
        if hits:
            facial_hits[record["name"]] = hits

    total = sum(len(keys) for keys in meshes_with_keys.values())
    return {
        "meshes_with_shape_keys": meshes_with_keys,
        "shape_key_count": total,
        "facial_keys": facial_hits,
        "has_shape_keys": bool(meshes_with_keys),
        "has_facial_shape_keys": bool(facial_hits),
        "evidence": (
            "facial keys are matched by name against blink, eye, smile, mouth, jaw, brow, "
            "lip and viseme vocabulary"
        ),
    }


def analyse_materials() -> dict:
    images = []
    for image in bpy.data.images:
        if image.name in {"Render Result", "Viewer Node"}:
            continue
        packed = bool(getattr(image, "packed_file", None))
        filepath = ""
        try:
            filepath = bpy.path.abspath(image.filepath) if image.filepath else ""
        except (AttributeError, TypeError, ValueError):
            filepath = image.filepath or ""
        exists = Path(filepath).is_file() if filepath else False
        images.append({
            "name": image.name,
            "packed": packed,
            "filepath": filepath,
            "exists_on_disk": exists,
            "size": list(image.size),
        })

    materials = []
    for material in bpy.data.materials:
        node_types = []
        if material.use_nodes and material.node_tree is not None:
            node_types = sorted({node.type for node in material.node_tree.nodes})
        materials.append({
            "name": material.name,
            "use_nodes": bool(material.use_nodes),
            "node_types": node_types,
            "has_image_texture": "TEX_IMAGE" in node_types,
        })

    missing = [image for image in images if not image["packed"] and not image["exists_on_disk"]]
    return {
        "images": images,
        "image_count": len(images),
        "packed_images": [image["name"] for image in images if image["packed"]],
        "missing_images": [image["name"] for image in images if not image["packed"] and not image["exists_on_disk"]],
        "materials": materials,
        "material_count": len(materials),
        "textures_embedded": (not missing) if images else None,
        "evidence": (
            "a texture counts as embedded only when it is packed or its file is on disk"
        ),
    }


def world_bounds(objects) -> tuple[Vector, Vector] | None:
    points = []
    for obj in objects:
        if obj.type != "MESH":
            continue
        for corner in obj.bound_box:
            points.append(obj.matrix_world @ Vector(corner))
    if not points:
        return None
    low = Vector((min(point.x for point in points),
                  min(point.y for point in points),
                  min(point.z for point in points)))
    high = Vector((max(point.x for point in points),
                   max(point.y for point in points),
                   max(point.z for point in points)))
    return low, high


def _studio_material(name: str, color, roughness: float = 0.85):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    shader = nodes.get("Principled BSDF")
    if shader is not None:
        shader.inputs["Base Color"].default_value = (*color, 1.0)
        shader.inputs["Roughness"].default_value = roughness
    return material


def build_studio(scene, low: Vector, high: Vector) -> dict:
    """Neutral grey cyclorama and three-point lighting scaled to the model."""
    size = max((high - low).length, 0.5)
    centre = (low + high) / 2.0

    collection = bpy.data.collections.get("InspectorStudio")
    if collection is None:
        collection = bpy.data.collections.new("InspectorStudio")
        scene.collection.children.link(collection)

    world = scene.world or bpy.data.worlds.new("InspectorWorld")
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    if background is not None:
        background.inputs["Color"].default_value = (0.05, 0.05, 0.055, 1.0)
        background.inputs["Strength"].default_value = 1.0

    floor_mesh = bpy.data.meshes.new("InspectorFloor")
    half = size * 2.0
    floor_mesh.from_pydata(
        [(-half, -half, 0.0), (half, -half, 0.0), (half, half, 0.0), (-half, half, 0.0)],
        [],
        [(0, 1, 2, 3)],
    )
    floor_mesh.update()
    floor = bpy.data.objects.new("InspectorFloor", floor_mesh)
    floor.data.materials.append(_studio_material("InspectorFloor", (0.35, 0.35, 0.37)))
    floor.location = (centre.x, centre.y, low.z)
    collection.objects.link(floor)

    def add_area(name, location, energy, size_m):
        light_data = bpy.data.lights.new(name, type="AREA")
        light_data.energy = energy
        light_data.size = size_m
        light = bpy.data.objects.new(name, light_data)
        light.location = location
        direction = centre - Vector(location)
        light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        collection.objects.link(light)
        return light

    distance = size * 1.6
    power = 900.0 * size * size
    add_area("InspectorKey", (centre.x - distance * 0.7, centre.y - distance, centre.z + size * 0.8),
             power, size * 0.8)
    add_area("InspectorFill", (centre.x + distance, centre.y - distance * 0.6, centre.z + size * 0.2),
             power * 0.35, size)
    add_area("InspectorRim", (centre.x + distance * 0.4, centre.y + distance, centre.z + size),
             power * 0.8, size * 0.6)

    camera_data = bpy.data.cameras.new("InspectorCamera")
    camera_data.lens = 50.0
    camera = bpy.data.objects.new("InspectorCamera", camera_data)
    collection.objects.link(camera)
    scene.camera = camera

    log(f"studio built for a {size:.2f} m model at {tuple(round(v, 2) for v in centre)}")
    return {"camera": camera, "collection": collection, "size": size, "centre": centre}


def _distance_for(camera, half_height: float, half_width: float, res_x: int, res_y: int) -> float:
    sensor = camera.data.sensor_width
    lens = camera.data.lens
    # Blender fits the sensor to the larger image dimension.
    if res_y >= res_x:
        vertical = 2.0 * math.atan(sensor / (2.0 * lens))
        horizontal = 2.0 * math.atan((sensor * res_x / res_y) / (2.0 * lens))
    else:
        horizontal = 2.0 * math.atan(sensor / (2.0 * lens))
        vertical = 2.0 * math.atan((sensor * res_y / res_x) / (2.0 * lens))
    distance_v = half_height / math.tan(vertical / 2.0)
    distance_h = half_width / math.tan(horizontal / 2.0)
    return max(distance_v, distance_h) * 1.12


def place_camera(camera, centre: Vector, target: Vector, half_height: float,
                 half_width: float, azimuth: float, elevation: float,
                 res_x: int, res_y: int) -> None:
    distance = _distance_for(camera, half_height, half_width, res_x, res_y)
    azimuth_rad = math.radians(azimuth)
    elevation_rad = math.radians(elevation)
    offset = Vector((
        math.sin(azimuth_rad) * math.cos(elevation_rad),
        -math.cos(azimuth_rad) * math.cos(elevation_rad),
        math.sin(elevation_rad),
    )) * distance
    camera.location = centre + offset
    direction = target - camera.location
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def render_views(scene, studio, low: Vector, high: Vector, out_dir: Path,
                 samples: int, allow_gpu: bool) -> tuple[list[dict], str]:
    device = "CPU"
    if allow_gpu and render_setup is not None:
        try:
            device = "GPU" if render_setup.enable_gpu() else "CPU"
        except Exception as error:  # noqa: BLE001 - CPU always works
            log(f"GPU enable failed ({error}), using CPU")
            device = "CPU"

    head_high = high.z
    body_height = high.z - low.z
    portrait_half = max(body_height * 0.13, 0.05)
    portrait_centre = Vector(((low.x + high.x) / 2.0, (low.y + high.y) / 2.0,
                              head_high - portrait_half))

    renders = []
    for view in VIEWS:
        width, height = view["width"], view["height"]
        if render_setup is not None:
            render_setup.configure_render(
                scene, engine="CYCLES", device=device, samples=samples,
                width=width, height=height,
            )
        else:
            scene.render.engine = "CYCLES"
            scene.render.resolution_x = width
            scene.render.resolution_y = height
            scene.cycles.samples = samples
            scene.cycles.device = device

        if view["portrait"]:
            centre = portrait_centre
            half_height = portrait_half * 1.25
            half_width = portrait_half * 1.05
        else:
            centre = (low + high) / 2.0
            half_height = body_height * 0.56
            half_width = max(high.x - low.x, high.y - low.y) * 0.75

        place_camera(studio["camera"], centre, centre, half_height, half_width,
                     view["azimuth"], view["elevation"], width, height)

        target = out_dir / view["file"]
        scene.render.filepath = str(target)
        started = time.time()
        log(f"rendering {view['label']} at {width}x{height} on {device}")
        bpy.ops.render.render(write_still=True)
        renders.append({
            "key": view["key"],
            "label": view["label"],
            "path": str(target),
            "exists": target.is_file(),
            "seconds": round(time.time() - started, 1),
            "resolution": f"{width}x{height}",
            "device": device,
        })
    return renders, device


def main() -> int:
    args = parse_args()
    blend = Path(args.blend).expanduser()
    out_dir = Path(args.out_dir).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = Path(args.json) if args.json else out_dir / "inspection.json"

    if not blend.is_file():
        log(f"no .blend file at {blend}")
        return 2

    log(f"opening {blend}")
    bpy.ops.wm.open_mainfile(filepath=str(blend))

    scene = active_scene()
    if scene is None:
        log("the file has no scene")
        return 3
    scene_objects = list(scene.objects)
    log(f"scene '{scene.name}' with {len(scene_objects)} objects")

    objects = [object_record(obj) for obj in scene_objects]
    separation = analyse_separation(objects)
    rig = analyse_rig(objects)
    shape_keys = analyse_shape_keys(objects)
    materials = analyse_materials()

    meshes = [obj for obj in scene_objects if obj.type == "MESH"]
    bounds = world_bounds(meshes)
    warnings = []
    if bounds is None:
        warnings.append("the scene contains no mesh objects")
        low = high = Vector((0.0, 0.0, 0.0))
    else:
        low, high = bounds

    renders, device = [], "CPU"
    if bounds is not None and not args.no_render:
        studio = build_studio(scene, low, high)
        renders, device = render_views(scene, studio, low, high, out_dir,
                                       args.samples, args.allow_gpu)

    summary = {
        "head_hair_separable": bool(separation["head_separable"]),
        "clothing_separate": bool(separation["clothing_separate"]),
        "existing_rig": bool(rig["has_rig"]),
        "facial_shape_keys": bool(shape_keys["has_facial_shape_keys"]),
    }
    if not materials["textures_embedded"] and materials["image_count"]:
        warnings.append(
            f"{len(materials['missing_images'])} texture file(s) are neither packed nor on disk"
        )

    report = {
        "blend": str(blend),
        "blend_size_mb": round(blend.stat().st_size / 1024 ** 2, 2),
        "scene": scene.name,
        "blender_version": ".".join(str(part) for part in bpy.app.version),
        "counts": {
            "objects": len(objects),
            "meshes": len(meshes),
            "armatures": len(rig["armatures"]),
            "materials": materials["material_count"],
            "images": materials["image_count"],
        },
        "bounds": {"low": [round(value, 4) for value in low],
                   "high": [round(value, 4) for value in high],
                   "height": round(high.z - low.z, 4)},
        "objects": objects,
        "separation": separation,
        "rig": rig,
        "shape_keys": shape_keys,
        "materials": materials,
        "renders": renders,
        "render_device": device,
        "summary": summary,
        "warnings": warnings,
    }
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    def yes_no(value: bool) -> str:
        return "YES" if value else "NO"

    log("summary")
    log(f"  head and hair separable: {yes_no(summary['head_hair_separable'])}")
    log(f"  clothing separate:       {yes_no(summary['clothing_separate'])}")
    log(f"  existing animation rig:  {yes_no(summary['existing_rig'])}")
    log(f"  facial shape keys:       {yes_no(summary['facial_shape_keys'])}")
    log(f"  textures embedded:       {yes_no(bool(materials['textures_embedded']))}")
    for warning in warnings:
        log(f"  warning: {warning}")
    log(f"report written to {json_path}")

    print("INSPECTOR_JSON:" + json.dumps({"path": str(json_path), "summary": summary}), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
