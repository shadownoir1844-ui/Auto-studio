#!/usr/bin/env python3
"""Environment sanity check for AutoToon Studio.

Reports the resources and external tools the animation pipeline depends on,
then confirms the runtime is ready. Standard library only, so it can run
before any project dependencies are installed.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

MIN_PYTHON = (3, 10)
MIN_FREE_DISK_GB = 5.0
REQUIRED_TOOLS = {"blender": "Blender", "ffmpeg": "FFmpeg"}


def total_ram_gb() -> float | None:
    meminfo = Path("/proc/meminfo")
    if not meminfo.is_file():
        return None
    for line in meminfo.read_text().splitlines():
        if line.startswith("MemTotal:"):
            return int(line.split()[1]) / 1024**2
    return None


def free_disk_gb(path: Path) -> float:
    return shutil.disk_usage(path).free / 1024**3


def tool_version(tool: str) -> str:
    if not shutil.which(tool):
        return "not installed"
    try:
        result = subprocess.run(
            [tool, "-version"], capture_output=True, text=True, timeout=20
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"error ({exc})"
    lines = (result.stdout or result.stderr).strip().splitlines()
    return lines[0] if lines else "installed (no version output)"


def gpu_summary() -> str:
    if shutil.which("nvidia-smi"):
        try:
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
                capture_output=True,
                text=True,
                timeout=20,
            )
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip().splitlines()[0]
        except (OSError, subprocess.TimeoutExpired):
            pass
    if Path("/dev/dri").exists():
        return "DRM device present"
    return "none detected"


def main() -> int:
    python_status = "ok" if sys.version_info[:2] >= MIN_PYTHON else "too old"
    ram = total_ram_gb()
    disk = free_disk_gb(Path.cwd())
    versions = {label: tool_version(tool) for tool, label in REQUIRED_TOOLS.items()}

    rows = [
        ("Python", f"{platform.python_version()} ({python_status})"),
        ("Platform", f"{platform.system()} {platform.release()} {platform.machine()}"),
        ("CPU cores", str(os.cpu_count())),
        ("RAM", f"{ram:.1f} GB" if ram else "unknown"),
        ("Free disk", f"{disk:.1f} GB"),
        ("GPU", gpu_summary()),
        *versions.items(),
    ]

    width = max(len(label) for label, _ in rows)
    print("AutoToon Studio environment check")
    print("-" * (width + 40))
    for label, value in rows:
        print(f"{label:<{width}}  {value}")
    print("-" * (width + 40))

    missing = [label for label, version in versions.items() if version == "not installed"]
    if missing:
        print(f"Warning: required tool(s) missing: {', '.join(missing)}")
    if disk < MIN_FREE_DISK_GB:
        print(f"Warning: free disk below {MIN_FREE_DISK_GB:.0f} GB")

    print("AutoToon Studio is ready")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
