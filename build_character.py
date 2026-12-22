"""Blender entry point: build Kael Varyn and render cinematic previews.

Usage (inside Blender):

    blender -b --python build_character.py -- \
        --out-dir /content/AutoStudio/output/kael --view three_quarter \
        --quality draft --provider mpfb --pack-archive /content/AutoStudio/assets/cc0.zip

Do not pass --factory-startup: it ignores user preferences, which is where the installed
MPFB extension lives.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import bpy  # noqa: E402

from autostudio.common import clear_scene, get_collection  # noqa: E402
from autostudio.render_setup import enable_gpu  # noqa: E402
from character_studio import (  # noqa: E402
    accessories,
    armor,
    base_body,
    camera,
    clothing,
    eyes,
    face,
    hair,
    materials,
    measure,
    mech_arm,
    profile as profile_module,
    render_profiles,
    studio,
)
from character_studio.base_body import CharacterBuildError  # noqa: E402

ALL_VIEWS = ("front", "three_quarter", "side", "back")


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build and preview Kael Varyn")
    parser.add_argument("--out-dir", default=str(PROJECT_ROOT / "output" / "kael"))
    parser.add_argument("--view", default="three_quarter", choices=ALL_VIEWS)
    parser.add_argument("--quality", default="draft", choices=render_profiles.profile_names())
    parser.add_argument("--provider", default="mpfb", choices=("mpfb", "procedural"))
    parser.add_argument("--allow-fallback", action="store_true")
    parser.add_argument("--device", default="CPU", choices=("CPU", "GPU"))
    parser.add_argument("--pack-archive", default="")
    parser.add_argument("--turnaround", action="store_true")
    parser.add_argument("--no-render", action="store_true")
    parser.add_argument("--no-blend-save", action="store_true")
    return parser.parse_args(argv)


def _polygon_count(objects) -> int:
    return sum(len(obj.data.polygons) for obj in objects if obj.type == "MESH")


def build_character(profile: dict, collection, provider: str, pack_archive: str | None,
                    allow_fallback: bool = False, log=print):
    character = profile["character"]
    demographics = character["demographics"]
    metrics = measure.derive_metrics(demographics["height_m"], demographics["head_units"])
    log(f"  metrics: height {metrics['height']} m, head {metrics['head_height']} m, "
        f"shoulders {metrics['shoulder_width']} m")

    material_set = materials.build_materials(profile)
    body = base_body.build_body(provider, metrics, collection, pack_archive=pack_archive,
                                allow_fallback=allow_fallback, log=log)
    body_object = body["object"]

    layers = {
        "face": face.build_face(metrics, material_set, collection),
        "eyes": eyes.build_eyes(metrics, material_set, collection),
        "hair": hair.build_hair(metrics, material_set, collection, seed=character["seed"]),
        "clothing": clothing.build_clothing(metrics, material_set, collection, body_object),
        "armor": armor.build_armor(metrics, material_set, collection),
        "mech_arm": mech_arm.build_mech_arm(metrics, material_set, collection),
        "accessories": accessories.build_accessories(metrics, material_set, collection),
    }
    parts = [obj for objects in layers.values() for obj in objects]
    log(f"  layers: " + ", ".join(f"{name}={len(objects)}" for name, objects in layers.items()))

    mpfb_report = {}
    if body["provider"] == "mpfb":
        from character_studio import mpfb_runtime

        mpfb_report = mpfb_runtime.status()

    return {
        "metrics": metrics,
        "body": body,
        "mpfb_installed": bool(mpfb_report.get("installed_on_disk")),
        "mpfb_activated": bool(mpfb_report.get("activated")),
        "mpfb_assets": bool(mpfb_report.get("system_assets")),
        "mpfb_version": mpfb_report.get("version"),
        "body_object": body_object,
        "layers": layers,
        "parts": parts,
        "materials": material_set,
        "polygons": _polygon_count([body_object, *parts]),
    }


def main() -> int:
    args = parse_args()
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    profile = profile_module.load_character(PROJECT_ROOT)
    character = profile["character"]

    started = time.time()
    print(f"KAEL: building {character['display_name']} ({character['character_id']})")
    clear_scene()
    collection = get_collection("Kael")

    try:
        built = build_character(
            profile, collection, args.provider, args.pack_archive or None,
            allow_fallback=args.allow_fallback,
        )
    except CharacterBuildError as error:
        for line in str(error).splitlines():
            print(f"KAEL: ERROR: {line}")
        print("KAEL: character generation stopped, no substitute character was rendered")
        return 2
    metrics = built["metrics"]
    body = built["body"]

    device = args.device
    if device == "GPU" and not enable_gpu():
        print("KAEL: warning: no usable GPU backend; rendering on the CPU instead")
        device = "CPU"

    print("KAEL: creating the cinematic studio")
    studio_info = studio.build_studio(metrics, profile, collection, bpy.context.scene)
    exposure = profile["materials"]["lighting"].get("exposure", 0.0)

    blend_path = out_dir / character["outputs"]["blend"]
    if args.no_blend_save:
        print("KAEL: keeping the existing .blend (--no-blend-save)")
    else:
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        print(f"KAEL: saved the editable character project to {blend_path}")

    views = ALL_VIEWS if args.turnaround else (args.view,)
    renders = []
    for view in views:
        view_cfg = profile_module.view_settings(profile, view)
        framing = camera.build_camera(metrics, profile, view, [built["body_object"], *built["parts"]],
                                      collection, bpy.context.scene)
        settings = render_profiles.configure_render(
            bpy.context.scene, args.quality, tuple(view_cfg["aspect"]),
            device=device, exposure=exposure,
            view_transform=profile["materials"]["lighting"].get("view_transform", "AgX"),
            look=profile["materials"]["lighting"].get("look", "AgX - Punchy"),
        )
        gpu = render_profiles.verify_gpu_in_use(bpy.context.scene)

        target = out_dir / character["outputs"]["preview_dir"] / f"kael_{view}.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        bpy.context.scene.render.filepath = str(target)
        view_started = time.time()
        if args.no_render:
            print(f"KAEL: skipping render of {view} (--no-render)")
            elapsed = 0.0
        else:
            print(f"KAEL: rendering {view} ({settings['resolution']}, {settings['samples']} samples)")
            bpy.ops.render.render(write_still=True)
            elapsed = round(time.time() - view_started, 1)
        renders.append({
            "view": view,
            "path": str(target),
            "exists": target.is_file(),
            "seconds": elapsed,
            "framing": {key: framing[key] for key in ("distance_m", "frame_height_m", "target_z", "aspect")},
            "settings": settings,
            "gpu": gpu,
        })
        print(f"KAEL: {view} -> {target.name} in {elapsed} s")

    status = {
        "blender_installed": bool(bpy.app.version_string),
        "mpfb_installed": built.get("mpfb_installed", False),
        "mpfb_activated": built.get("mpfb_activated", False),
        "mpfb_assets": built.get("mpfb_assets", False),
        "real_mpfb_human": built["body"]["provider"] == "mpfb",
        "procedural_fallback": built["body"]["provider"] != "mpfb",
        "gpu_active": any(render["gpu"]["gpu_active"] for render in renders),
    }
    print("KAEL: STATUS:" + json.dumps(status))

    info = {
        "character_id": character["character_id"],
        "status": status,
        "display_name": character["display_name"],
        "provider": body["provider"],
        "warnings": body.get("warnings", []),
        "metrics": {key: metrics[key] for key in ("height", "head_height", "shoulder_width", "hip_width", "eye")},
        "parts": {name: len(objects) for name, objects in built["layers"].items()},
        "part_objects": len(built["parts"]),
        "polygons": built["polygons"],
        "vertex_groups": body.get("vertex_groups", 0),
        "armature": getattr(body.get("armature"), "name", None),
        "lights": sorted(studio_info["lights"]),
        "renders": renders,
        "blend": str(blend_path),
        "quality": args.quality,
        "device_requested": args.device,
        "device_used": device,
        "seconds_total": round(time.time() - started, 1),
    }
    (out_dir / "render_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print("KAEL: KAEL_RENDER_INFO:" + json.dumps({
        key: info[key] for key in ("provider", "polygons", "part_objects", "armature", "seconds_total")
    }))
    print("KAEL: done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
