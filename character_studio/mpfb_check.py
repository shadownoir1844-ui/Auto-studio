"""Verify MPFB inside Blender background mode.

Run with Blender:

    blender -b --python character_studio/mpfb_check.py -- [--install-assets PACK.zip]

Prints one machine-readable line, `MPFB_STATUS:{json}`, and exits non-zero when MPFB is
not usable, so the notebook can stop instead of rendering a substitute character.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from character_studio import mpfb_runtime  # noqa: E402


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Verify MPFB inside Blender")
    parser.add_argument("--install-assets", default="")
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()
    report = mpfb_runtime.status()

    if args.install_assets:
        archive = Path(args.install_assets)
        if not archive.is_file():
            report["asset_install_error"] = f"no asset pack at {archive}"
        elif not report["importable"]:
            report["asset_install_error"] = "MPFB is not importable, cannot install assets"
        else:
            try:
                report["asset_install"] = mpfb_runtime.install_system_assets(archive)
                report["system_assets"] = bool(report["asset_install"]["installed"])
            except Exception as exc:  # noqa: BLE001 - reported as a status field
                report["asset_install_error"] = f"{type(exc).__name__}: {exc}"

    ok = report["importable"] and report["system_assets"]
    report["ok"] = ok
    if report.get("error"):
        print(f"MPFB_ERROR: {report['error']}", file=sys.stderr)
    print("MPFB_STATUS:" + json.dumps(report))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
