"""Blender entry point: build the AutoToon scene, save the .blend and render a still.

Run with:
    blender -b --factory-startup --python build_scene.py -- --out-dir output
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback

import bpy

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from autostudio import camera, character, common, render_setup, world  # noqa: E402


def log(message: str) -> None:
    print(f"AUTOTOON: {message}", flush=True)


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Build and render the AutoToon Studio test scene.")
    parser.add_argument("--out-dir", default=os.path.join(PROJECT_ROOT, "output"))
    parser.add_argument(
        "--engine",
        default="CYCLES",
        choices=("CYCLES", "BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"),
    )
    parser.add_argument("--device", default="CPU", choices=("CPU", "GPU"))
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--height", type=int, default=360)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--character-height", type=float, default=character.DEFAULT_HEIGHT)
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()
    out_dir = os.path.abspath(args.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    blend_path = os.path.join(out_dir, "AutoToon_Milestone1.blend")
    render_path = os.path.join(out_dir, "autotoon_test.png")
    info_path = os.path.join(out_dir, "render_info.json")
    started = time.time()

    log("clearing the default Blender scene")
    common.clear_scene()

    log("building the AutoToon robot")
    robot = character.build_character(height=args.character_height)

    log("building the outdoor world")
    scenery = world.build_world(seed=args.seed)

    log("positioning the camera automatically")
    shot = camera.setup_camera(robot)

    device = args.device
    if device == "GPU":
        if render_setup.enable_gpu():
            log("GPU rendering enabled")
        else:
            device = "CPU"
            log("no GPU render device found - falling back to CPU")

    settings = render_setup.configure_render(
        bpy.context.scene,
        engine=args.engine,
        device=device,
        samples=args.samples,
        width=args.width,
        height=args.height,
    )
    log(f"render settings: {settings}")

    bpy.context.scene.render.filepath = render_path
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    log(f"saved editable project to {blend_path}")

    log("rendering the test image (this can take a minute or two)")
    bpy.ops.render.render(write_still=True)
    if not os.path.isfile(render_path):
        raise RuntimeError(f"render finished without writing {render_path}")
    log(f"rendered {render_path}")

    info = {
        "engine": settings["engine"],
        "device": settings["device"],
        "samples": settings["samples"],
        "resolution": settings["resolution"],
        "character_height": round(robot["height"], 3),
        "character_parts": len(robot["parts"]),
        "camera_distance": round(shot["distance"], 3),
        "trees": scenery["tree_count"],
        "blend": blend_path,
        "render": render_path,
        "seconds": round(time.time() - started, 1),
    }
    with open(info_path, "w", encoding="utf-8") as handle:
        json.dump(info, handle, indent=2)
    log("AUTOTOON_RENDER_INFO:" + json.dumps(info))
    log("done")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        print("AUTOTOON: FAILED", flush=True)
        raise SystemExit(1)
