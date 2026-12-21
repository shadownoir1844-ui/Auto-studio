"""Report the Cycles render devices Blender can use, as JSON on stdout."""

from __future__ import annotations

import json
import os
import sys

import bpy

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from autostudio import render_setup  # noqa: E402


def main() -> int:
    info = render_setup.probe()
    info["blender_version"] = ".".join(str(part) for part in bpy.app.version)
    print("AUTOTOON_GPU_JSON:" + json.dumps(info), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
