"""Generate AutoStudio.ipynb from the modules in autostudio/ and build_scene.py.

The notebook embeds those files as ``%%writefile`` cells, so it stays
self-contained in Colab while the repository keeps them as importable Python
modules. Run this after editing any module:

    python3 tools/build_notebook.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "AutoStudio.ipynb"

MODULE_FILES = (
    "autostudio/__init__.py",
    "autostudio/common.py",
    "autostudio/character.py",
    "autostudio/world.py",
    "autostudio/camera.py",
    "autostudio/render_setup.py",
    "autostudio/gpu_probe.py",
    "build_scene.py",
)

TITLE = r'''# AutoToon Studio — Milestone 1

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/shadownoir1844-ui/Auto-studio/blob/main/AutoStudio.ipynb)

Build a cute blue robot, place it in a colourful outdoor world and render a real
640×360 image — on free Google Colab hardware, with no API keys and no paid services.

**What this notebook does**

1. Detects the Colab hardware: CPU, RAM, GPU and free disk.
2. Writes the reusable scene modules to disk.
3. Installs the small system libraries Blender needs.
4. Verifies FFmpeg.
5. Downloads the pinned Blender 4.5 LTS Linux release and checks its SHA-256.
6. Confirms Blender runs in background mode.
7. Detects GPU rendering and falls back to CPU automatically.
8. Builds the robot, the outdoor world and the camera, then renders one test image.
9. Displays the image inside Colab.
10. Saves the editable `.blend` project and offers it as a download.

**How to run it**

Choose `Runtime ▸ Run all`. Every step prints a `[AutoToon]` progress line, and each
step stops with a clear message if something goes wrong.

A GPU runtime is a nice bonus but is not required. On a free CPU runtime expect
roughly 5 to 10 minutes, most of it spent downloading Blender.
'''

STEP_1_MD = r'''## Step 1 — Look at the hardware

Colab gives you a fresh virtual machine each session, so we start by recording what
we are working with. This also creates the project folder and defines the pinned
Blender version, its official download URL and its SHA-256 checksum, so every run
uses exactly the same build.
'''

STEP_1_CODE = r'''# Step 1 - configuration and hardware detection.
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.request
from pathlib import Path

PROJECT_DIR = Path("/content/AutoStudio")
OUTPUT_DIR = PROJECT_DIR / "output"

# Pinned official Blender LTS release, verified against blender.org's checksum file.
BLENDER_VERSION = "4.5.18"
BLENDER_SERIES = ".".join(BLENDER_VERSION.split(".")[:2])
BLENDER_ARCHIVE = f"blender-{BLENDER_VERSION}-linux-x64.tar.xz"
BLENDER_URL = f"https://download.blender.org/release/Blender{BLENDER_SERIES}/{BLENDER_ARCHIVE}"
BLENDER_SHA256 = "1109ac2261edee8d1074283ddefc6f150a7590e1d6c73ac00144ce64cc81ffad"
BLENDER_DIR = PROJECT_DIR / f"blender-{BLENDER_VERSION}-linux-x64"
BLENDER_BIN = BLENDER_DIR / "blender"

RENDER_WIDTH = 640
RENDER_HEIGHT = 360
RENDER_SEED = 7


def say(message):
    """Print a progress line that is easy to find in long Colab output."""
    print(f"[AutoToon] {message}", flush=True)


def run(command, timeout=900, check=True):
    """Run a command and return the finished process."""
    result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
    if check and result.returncode != 0:
        tail = (result.stderr or result.stdout or "").strip().splitlines()[-8:]
        raise RuntimeError("command failed: " + " ".join(command[:3]) + "\n" + "\n".join(tail))
    return result


def read_total_ram_gb():
    meminfo = Path("/proc/meminfo")
    if not meminfo.is_file():
        return None
    for line in meminfo.read_text().splitlines():
        if line.startswith("MemTotal:"):
            return int(line.split()[1]) / 1024 ** 2
    return None


def read_gpu_info():
    """Return a one-line GPU description, or None when there is no NVIDIA GPU."""
    if shutil.which("nvidia-smi"):
        try:
            result = run(
                ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                timeout=60,
                check=False,
            )
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip().splitlines()[0]
        except (OSError, subprocess.SubprocessError):
            pass
    return None


def in_colab():
    try:
        import google.colab  # noqa: F401
        return True
    except ImportError:
        return False


def describe_environment():
    PROJECT_DIR.mkdir(parents=True, exist_ok=True)
    return {
        "colab": in_colab(),
        "python": platform.python_version(),
        "platform": f"{platform.system()} {platform.release()}",
        "cpu_count": os.cpu_count(),
        "ram_gb": read_total_ram_gb(),
        "gpu": read_gpu_info(),
        "free_disk_gb": shutil.disk_usage(PROJECT_DIR).free / 1024 ** 3,
    }


ENV = describe_environment()
say(f"running in Colab: {ENV['colab']}")
say(f"Python {ENV['python']} on {ENV['platform']}")
say(f"CPU cores: {ENV['cpu_count']}  |  RAM: {ENV['ram_gb'] or 0:.1f} GB  |  free disk: {ENV['free_disk_gb']:.1f} GB")
say(f"GPU: {ENV['gpu'] or 'none detected (CPU rendering will be used)'}")
'''

STEP_2_MD = r'''## Step 2 — Put the project modules on disk

The scene code lives in small modules instead of one giant cell. They import
Blender's `bpy` module, so they only run *inside* Blender, never in the notebook
kernel. Keeping them separate is what makes future episodes cheap: the robot, the
world and the camera can be reused or restyled without rewriting this notebook.

| File | Purpose |
| --- | --- |
| `autostudio/common.py` | Material, primitive and parenting helpers |
| `autostudio/character.py` | The cute blue robot |
| `autostudio/world.py` | Ground, hills, trees, grass, flowers, clouds, sun and sky |
| `autostudio/camera.py` | Automatic camera framing |
| `autostudio/render_setup.py` | Render settings and GPU detection |
| `autostudio/gpu_probe.py` | Asks Blender which render devices exist |
| `build_scene.py` | Blender entry point: build, save `.blend`, render |

The cells below write these files into `/content/AutoStudio`, then check that each
one compiles. Run the cells in order, or just use `Runtime ▸ Run all`.
'''

STEP_2_CODE = r'''# Step 2 - create the project folders and move into them.
for sub in ("autostudio", "output"):
    (PROJECT_DIR / sub).mkdir(parents=True, exist_ok=True)

%cd $PROJECT_DIR

say(f"project folder: {Path.cwd()}")
'''

COMPILE_CODE = r'''# Fail fast if any module has a syntax error, before Blender ever loads it.
import py_compile

module_files = sorted((PROJECT_DIR / "autostudio").glob("*.py")) + [PROJECT_DIR / "build_scene.py"]
for path in module_files:
    py_compile.compile(str(path), doraise=True)
    say(f"ok: {path.name}")
say(f"{len(module_files)} module files ready")
'''

STEP_3_MD = r'''## Step 3 — System libraries

Blender's Linux build links against a handful of graphics, audio and compression
libraries. They are small and free. Re-running this step is harmless: apt skips
anything already installed.
'''

STEP_3_CODE = r'''# Step 3 - system libraries Blender links against.
APT_PACKAGES = [
    "libx11-6", "libxi6", "libxxf86vm1", "libxfixes3", "libxrender1",
    "libgl1", "libglu1-mesa", "libegl1", "libsm6", "libice6",
    "libxkbcommon0", "libgomp1", "libsndfile1", "libopenal1", "xz-utils",
]


def apt_install(packages):
    prefix = [] if os.geteuid() == 0 else ["sudo"]
    if prefix and not shutil.which("sudo"):
        raise RuntimeError("sudo is unavailable, so system packages cannot be installed")
    say("refreshing the package index")
    run(prefix + ["apt-get", "update", "-qq"], timeout=600, check=False)
    say(f"installing {len(packages)} packages (fast when they are already present)")
    return run(
        prefix + ["apt-get", "install", "-y", "--no-install-recommends", "-qq", *packages],
        timeout=1200,
        check=False,
    )


install = apt_install(APT_PACKAGES)
if install.returncode == 0:
    say("system packages ready")
else:
    say("warning: apt reported a problem, continuing so Blender can still be tested")
    print((install.stderr or install.stdout or "").strip()[-1200:])
'''

STEP_4_MD = r'''## Step 4 — FFmpeg

Milestone 1 only renders a still image, so FFmpeg is not strictly needed yet. It is
verified here because every later milestone — frame sequences, animation previews,
MP4 export — depends on it. If it is missing we say so and keep going rather than
failing the whole run.
'''

STEP_4_CODE = r'''# Step 4 - verify FFmpeg.
if shutil.which("ffmpeg"):
    version_lines = run(["ffmpeg", "-version"], timeout=60, check=False).stdout.splitlines()
    say(f"FFmpeg ready: {version_lines[0] if version_lines else 'version unknown'}")
else:
    say("warning: FFmpeg is missing. Stills still render; video export will need it.")
'''

STEP_5_MD = r'''## Step 5 — Install Blender

This downloads the official **Blender 4.5 LTS** Linux build from `download.blender.org`
and checks it against the SHA-256 published by the Blender Foundation. Nothing is
installed system-wide: Blender is unpacked into the project folder, so the step is
easy to repeat and easy to delete.

The download is roughly 360 MB and happens once per Colab session. If the folder is
already present, the step skips the download and moves on.
'''

STEP_5_CODE = r'''# Step 5 - download, verify and unpack the pinned Blender release.
def sha256_of(path, chunk_size=1024 * 1024):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(chunk_size), b""):
            digest.update(block)
    return digest.hexdigest()


def human_size(byte_count):
    if byte_count >= 1024 ** 3:
        return f"{byte_count / 1024 ** 3:.1f} GB"
    if byte_count >= 1024 ** 2:
        return f"{byte_count / 1024 ** 2:.0f} MB"
    return f"{byte_count / 1024:.0f} KB"


def download(url, destination, attempts=3):
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(url, timeout=120) as response, open(destination, "wb") as handle:
                total = int(response.headers.get("Content-Length") or 0)
                written = 0
                next_mark = 10
                while True:
                    block = response.read(1024 * 1024)
                    if not block:
                        break
                    handle.write(block)
                    written += len(block)
                    if total:
                        percent = written * 100 // total
                        if percent >= next_mark:
                            say(f"downloaded {percent}% ({human_size(written)} of {human_size(total)})")
                            next_mark += 10
            return destination
        except Exception as exc:
            say(f"download attempt {attempt} failed: {exc}")
            if attempt == attempts:
                raise
            time.sleep(3 * attempt)


def blender_ready():
    return BLENDER_BIN.is_file() and os.access(BLENDER_BIN, os.X_OK)


if blender_ready():
    say(f"Blender {BLENDER_VERSION} is already unpacked at {BLENDER_DIR}")
else:
    archive = PROJECT_DIR / BLENDER_ARCHIVE
    if archive.is_file() and sha256_of(archive) == BLENDER_SHA256:
        say("reusing the archive downloaded earlier")
    else:
        say(f"downloading Blender {BLENDER_VERSION} LTS (about 360 MB, one time)")
        download(BLENDER_URL, archive)
        actual = sha256_of(archive)
        if actual != BLENDER_SHA256:
            archive.unlink(missing_ok=True)
            raise RuntimeError(f"checksum mismatch: expected {BLENDER_SHA256}, got {actual}")
        say("checksum verified")
    say("unpacking Blender")
    with tarfile.open(archive, "r:xz") as tar:
        try:
            tar.extractall(PROJECT_DIR, filter="data")
        except TypeError:
            tar.extractall(PROJECT_DIR)
    archive.unlink(missing_ok=True)

if not blender_ready():
    raise RuntimeError(f"Blender was not found at {BLENDER_BIN}")
os.chmod(BLENDER_BIN, 0o755)

missing_libraries = [
    line.split("=>")[0].strip()
    for line in run(["ldd", str(BLENDER_BIN)], timeout=180, check=False).stdout.splitlines()
    if "not found" in line
]
if missing_libraries:
    say("warning: Blender is missing shared libraries: " + ", ".join(sorted(set(missing_libraries))))
else:
    say("all Blender shared libraries are present")
'''

STEP_6_MD = r'''## Step 6 — Verify background execution

Colab has no desktop, so Blender must run headless (`-b`). This step prints the
version and runs a tiny Python snippet inside Blender. If Python does not execute,
the notebook stops here with the Blender log rather than failing later during the
render.
'''

STEP_6_CODE = r'''# Step 6 - prove Blender runs headless and can execute Python.
version_output = run([str(BLENDER_BIN), "-b", "--factory-startup", "--version"], timeout=300)
say(version_output.stdout.splitlines()[0])

smoke = run(
    [
        str(BLENDER_BIN), "-b", "--factory-startup", "--python-exit-code", "1", "--python-expr",
        "import bpy, sys; print('AUTOTOON_SMOKE:' + bpy.app.version_string + ':' + sys.version.split()[0])",
    ],
    timeout=600,
)
marker = [line for line in smoke.stdout.splitlines() if line.startswith("AUTOTOON_SMOKE:")]
if not marker:
    raise RuntimeError("Blender started but did not run Python:\n" + smoke.stdout[-1500:])
say(f"background execution confirmed -> {marker[0].split(':', 1)[1]}")
'''

STEP_7_MD = r'''## Step 7 — GPU detection with automatic CPU fallback

Blender's Cycles renderer can use a GPU through OptiX, CUDA, HIP, oneAPI or Metal.
The probe script asks Blender which devices it can actually see, and the decision
helper below turns that answer into a render plan:

- **GPU available** → Cycles on the GPU with 96 samples.
- **No GPU** → Cycles on the CPU with 32 samples and denoising, which still looks good.

Either way the notebook keeps going, so a CPU runtime never blocks the lesson.
'''

STEP_7_CODE = r'''# Step 7 - ask Blender which render devices it can use, then choose a plan.
def parse_probe_output(stdout):
    for line in stdout.splitlines():
        if line.startswith("AUTOTOON_GPU_JSON:"):
            return json.loads(line.split(":", 1)[1])
    return None


def choose_render_settings(gpu_info, prefer_gpu=True):
    """Turn a device report into engine, device and sample count."""
    if prefer_gpu and gpu_info.get("gpu_available"):
        return {
            "engine": "CYCLES",
            "device": "GPU",
            "samples": 96,
            "reason": f"GPU rendering via {gpu_info.get('device_type')}",
        }
    return {
        "engine": "CYCLES",
        "device": "CPU",
        "samples": 32,
        "reason": "CPU rendering (no usable GPU device found)",
    }


try:
    probe = run(
        [
            str(BLENDER_BIN), "-b", "--factory-startup", "--python-exit-code", "1",
            "--python", str(PROJECT_DIR / "autostudio" / "gpu_probe.py"),
        ],
        timeout=600,
    )
    GPU_INFO = parse_probe_output(probe.stdout) or {"gpu_available": False, "device_type": None, "devices": []}
except Exception as exc:
    say(f"GPU probe failed ({exc}); assuming CPU only")
    GPU_INFO = {"gpu_available": False, "device_type": None, "devices": []}

DECISION = choose_render_settings(GPU_INFO)
say(f"Blender {GPU_INFO.get('blender_version', BLENDER_VERSION)} sees: {GPU_INFO.get('devices') or 'no GPU devices'}")
say(f"render plan: {DECISION['engine']} on {DECISION['device']} at {DECISION['samples']} samples - {DECISION['reason']}")
'''

STEP_8_MD = r'''## Step 8 — Build the scene and render

Everything comes together here. `build_scene.py` clears the default scene, builds the
robot and the world from the modules above, frames the camera automatically, saves
the `.blend` project and renders one 640×360 image.

The robot is deliberately built from rounded primitives — spheres, bevelled
cylinders, softened limbs — so it reads as friendly at low resolution. It has a blue
body, big expressive eyes with highlights and brows, a small smile, pink cheeks,
white hands and a glowing yellow antenna. All of it is parented to a single empty
called `AutoToon_Robot_Root`, ready to animate in the next milestone.

On a CPU runtime the render usually takes between thirty seconds and two minutes.
'''

STEP_8_CODE = r'''# Step 8 - build the scene, save the .blend and render the test image.
command = [
    str(BLENDER_BIN), "-b", "--factory-startup", "--python-exit-code", "1",
    "--python", str(PROJECT_DIR / "build_scene.py"), "--",
    "--out-dir", str(OUTPUT_DIR),
    "--engine", DECISION["engine"],
    "--device", DECISION["device"],
    "--samples", str(DECISION["samples"]),
    "--width", str(RENDER_WIDTH),
    "--height", str(RENDER_HEIGHT),
    "--seed", str(RENDER_SEED),
]
say("building the robot, the world and the camera, then rendering")
started = time.time()
result = subprocess.run(command, capture_output=True, text=True, timeout=3600)
elapsed = time.time() - started

for line in result.stdout.splitlines():
    if line.startswith("AUTOTOON") or "Error" in line or "Traceback" in line:
        print(line)

if result.returncode != 0:
    print(result.stdout[-3000:])
    print(result.stderr[-3000:])
    raise RuntimeError(f"Blender exited with code {result.returncode}; see the log above")

render_path = OUTPUT_DIR / "autotoon_test.png"
blend_path = OUTPUT_DIR / "AutoToon_Milestone1.blend"
if not render_path.is_file() or render_path.stat().st_size == 0:
    raise RuntimeError(f"no image was written to {render_path}")

say(f"finished in {elapsed:.1f} s")
say(f"image: {render_path.name} ({render_path.stat().st_size / 1024:.0f} KB)")
say(f"project: {blend_path.name} ({blend_path.stat().st_size / 1024 / 1024:.1f} MB)")

RENDER_INFO = json.loads((OUTPUT_DIR / "render_info.json").read_text())
print(json.dumps(RENDER_INFO, indent=2))
'''

STEP_9_MD = r'''## Step 9 — Look at the render

The image is shown inline and its pixel size is checked, so you can confirm the
render really is 640×360 and not a placeholder.
'''

STEP_9_CODE = r'''# Step 9 - display the render inside Colab.
from IPython.display import Image, display

render_path = OUTPUT_DIR / "autotoon_test.png"
display(Image(filename=str(render_path)))

try:
    from PIL import Image as PILImage

    with PILImage.open(render_path) as image:
        width, height = image.size
    say(f"image size: {width}x{height}")
    if (width, height) != (RENDER_WIDTH, RENDER_HEIGHT):
        say(f"warning: expected {RENDER_WIDTH}x{RENDER_HEIGHT}")
except ImportError:
    say("Pillow is unavailable, skipping the size check")
'''

STEP_10_MD = r'''## Step 10 — Download the editable project

`AutoToon_Milestone1.blend` contains the whole scene: the robot with its materials,
the world, the lights and the camera. Open it in Blender on any computer and every
object is still editable. No Google Drive access is used; the file is downloaded
straight to your browser.
'''

STEP_10_CODE = r'''# Step 10 - offer the .blend file as a download.
blend_path = OUTPUT_DIR / "AutoToon_Milestone1.blend"
say(f"project file: {blend_path}")

try:
    from google.colab import files

    files.download(str(blend_path))
except ImportError:
    say("not running in Colab, so nothing to download - the file is on disk at the path above")
except Exception as exc:
    say(f"automatic download failed ({exc}); use the file browser on the left to fetch {blend_path.name}")
'''

CLOSING = r'''## If something goes wrong

| Symptom | What to try |
| --- | --- |
| `checksum mismatch` | The download was truncated. Re-run Step 5; the bad archive is deleted automatically. |
| `missing shared libraries` | Re-run Step 3, then Step 6 to confirm Blender starts. |
| GPU probe fails | Harmless: the notebook falls back to CPU rendering. |
| `apt-get` permission error | Make sure the runtime is a normal Colab VM; Step 3 continues with a warning. |
| Session restarts mid-render | Colab disconnects idle sessions. Run all again; Blender is re-downloaded in about a minute. |
| Out of disk space | Delete `/content/AutoStudio` and run all again. |

## What comes next

Milestone 1 stops at one still image on purpose. The next milestones can build on
this without changing the notebook's structure:

- animate the robot by keyframing `AutoToon_Robot_Root`
- render a frame sequence and encode it with FFmpeg
- add more characters and sets by reusing `autostudio/character.py` and `autostudio/world.py`
'''


def _source(text: str) -> list[str]:
    return text.splitlines(keepends=True)


def _code_cell(cell_id: str, text: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "id": cell_id,
        "metadata": {},
        "outputs": [],
        "source": _source(text),
    }


def _markdown_cell(cell_id: str, text: str) -> dict:
    return {"cell_type": "markdown", "id": cell_id, "metadata": {}, "source": _source(text)}


def _module_cell(cell_id: str, relative_path: str) -> dict:
    path = ROOT / relative_path
    if not path.is_file():
        raise FileNotFoundError(f"module file missing: {relative_path}")
    body = path.read_text(encoding="utf-8")
    header = f"%%writefile {relative_path}\n"
    return _code_cell(cell_id, header + body)


def build() -> dict:
    cells = [
        _markdown_cell("intro", TITLE),
        _markdown_cell("step1-md", STEP_1_MD),
        _code_cell("step1-code", STEP_1_CODE),
        _markdown_cell("step2-md", STEP_2_MD),
        _code_cell("step2-code", STEP_2_CODE),
    ]
    for index, relative_path in enumerate(MODULE_FILES):
        cells.append(_module_cell(f"module-{index:02d}", relative_path))
    cells += [
        _code_cell("compile-check", COMPILE_CODE),
        _markdown_cell("step3-md", STEP_3_MD),
        _code_cell("step3-code", STEP_3_CODE),
        _markdown_cell("step4-md", STEP_4_MD),
        _code_cell("step4-code", STEP_4_CODE),
        _markdown_cell("step5-md", STEP_5_MD),
        _code_cell("step5-code", STEP_5_CODE),
        _markdown_cell("step6-md", STEP_6_MD),
        _code_cell("step6-code", STEP_6_CODE),
        _markdown_cell("step7-md", STEP_7_MD),
        _code_cell("step7-code", STEP_7_CODE),
        _markdown_cell("step8-md", STEP_8_MD),
        _code_cell("step8-code", STEP_8_CODE),
        _markdown_cell("step9-md", STEP_9_MD),
        _code_cell("step9-code", STEP_9_CODE),
        _markdown_cell("step10-md", STEP_10_MD),
        _code_cell("step10-code", STEP_10_CODE),
        _markdown_cell("closing", CLOSING),
    ]

    return {
        "cells": cells,
        "metadata": {
            "colab": {
                "name": "AutoStudio.ipynb",
                "provenance": [],
                "toc_visible": True,
                "accelerator": "GPU",
            },
            "kernelspec": {"display_name": "Python 3", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def main() -> None:
    notebook = build()
    NOTEBOOK.write_text(json.dumps(notebook, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    code_cells = sum(1 for cell in notebook["cells"] if cell["cell_type"] == "code")
    print(f"wrote {NOTEBOOK} with {len(notebook['cells'])} cells ({code_cells} code)")


if __name__ == "__main__":
    main()
