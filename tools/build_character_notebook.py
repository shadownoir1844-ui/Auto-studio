"""Generate CharacterStudio.ipynb from the character_studio modules.

The notebook embeds the real module files, so the notebook and the repository
cannot drift. Run: python3 tools/build_character_notebook.py
"""

from __future__ import annotations

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
NOTEBOOK = PROJECT_ROOT / "CharacterStudio.ipynb"

PY_MODULES = [
    "autostudio/__init__.py",
    "autostudio/common.py",
    "autostudio/render_setup.py",
    "character_studio/__init__.py",
    "character_studio/profile.py",
    "character_studio/measure.py",
    "character_studio/assets.py",
    "character_studio/materials.py",
    "character_studio/primitives.py",
    "character_studio/fit.py",
    "character_studio/base_body.py",
    "character_studio/face.py",
    "character_studio/eyes.py",
    "character_studio/hair.py",
    "character_studio/clothing.py",
    "character_studio/armor.py",
    "character_studio/mech_arm.py",
    "character_studio/accessories.py",
    "character_studio/studio.py",
    "character_studio/camera.py",
    "character_studio/render_profiles.py",
    "character_studio/mpfb_runtime.py",
    "character_studio/mpfb_check.py",
    "build_character.py",
]

JSON_ASSETS = [
    "assets/characters/kael/character.json",
    "assets/characters/kael/materials.json",
    "assets/characters/kael/identity.json",
]

BLENDER_URL = "https://download.blender.org/release/Blender4.5/blender-4.5.18-linux-x64.tar.xz"
BLENDER_SHA256 = "1109ac2261edee8d1074283ddefc6f150a7590e1d6c73ac00144ce64cc81ffad"
BLENDER_DIRNAME = "blender-4.5.18-linux-x64"


def _source(cell_type: str, cell_id: str, text: str) -> dict:
    lines = text.strip("\n").splitlines(keepends=True)
    cell = {
        "cell_type": cell_type,
        "id": cell_id,
        "metadata": {},
        "source": lines,
    }
    if cell_type == "code":
        cell["execution_count"] = None
        cell["outputs"] = []
    return cell


def md(cell_id: str, text: str) -> dict:
    return _source("markdown", cell_id, text)


def code(cell_id: str, text: str) -> dict:
    return _source("code", cell_id, text)


def writefile(cell_id: str, relative: str) -> dict:
    path = PROJECT_ROOT / relative
    if not path.is_file():
        raise FileNotFoundError(f"missing source file: {relative}")
    body = path.read_text(encoding="utf-8")
    cell = code(cell_id, "")
    cell["source"] = (f"%%writefile {relative}\n{body}").splitlines(keepends=True)
    return cell


def build_cells() -> list[dict]:
    cells: list[dict] = []

    cells.append(md("intro", f"""
# NULL//ARC — Character Studio
### Milestone 2A · Kael Varyn (`kael_varyn_001`)

Builds the permanent protagonist of **NULL//ARC** and renders cinematic previews of him.

This notebook is self-contained: it writes the character modules, installs Blender and
the CC0 human base mesh assets, builds the character, then renders.

**Run all** is safe on a free Colab runtime. The first run downloads about 0.7 GB
(Blender 377 MB + CC0 character assets 281 MB + MPFB 46 MB) and takes a few minutes.

| Step | What happens |
| --- | --- |
| 1 | Detect CPU, RAM, disk and GPU |
| 2 | Create the project tree |
| 3 | Install system libraries |
| 4 | Verify FFmpeg |
| 5 | Install pinned Blender {BLENDER_DIRNAME} (checksum verified) |
| 6 | Install MPFB and the CC0 human assets, then verify them inside Blender |
| 7 | Choose GPU or CPU rendering, for real |
| 8 | Build Kael and render a draft preview |
| 9 | Show the preview |
| 10 | Optional higher quality views |
| 11 | Optional turnaround |
| 12 | Download the editable project |

Nothing here uses a paid service, an API key or an account.
"""))

    cells.append(md("step1-md", "## 1. Detect the hardware\n\nEverything below is sized from these numbers."))
    cells.append(code("step1-code", """
import os
import platform
import shutil
import subprocess

def _mem_gib():
    with open("/proc/meminfo", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("MemTotal:"):
                return round(int(line.split()[1]) / 1024 / 1024, 1)
    return 0.0

def _gpu():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total",
                              "--format=csv,noheader"], capture_output=True, text=True, timeout=20)
        if out.returncode == 0 and out.stdout.strip():
            return [line.strip() for line in out.stdout.strip().splitlines()]
    except Exception:
        pass
    return []

try:
    import google.colab  # noqa: F401
    IN_COLAB = True
except Exception:
    IN_COLAB = False

HARDWARE = {
    "in_colab": IN_COLAB,
    "python": platform.python_version(),
    "cpu_cores": os.cpu_count() or 1,
    "ram_gib": _mem_gib(),
    "disk_free_gib": round(shutil.disk_usage("/content" if IN_COLAB else ".").free / 1e9, 1),
    "gpus": _gpu(),
}
for key, value in HARDWARE.items():
    print(f"[CharacterStudio] {key}: {value}")
if not HARDWARE["gpus"]:
    print("[CharacterStudio] no GPU visible - the build will render on the CPU")
"""))

    cells.append(md("step2-md", """
## 2. Create the project tree

The modules below are written into `/content/AutoStudio`, which is also where Blender
and the assets are installed. Nothing is installed system-wide.
"""))
    cells.append(code("step2-code", """
from pathlib import Path
import sys

PROJECT_ROOT = Path("/content/AutoStudio") if Path("/content").is_dir() else Path.cwd()
OUT_DIR = PROJECT_ROOT / "output" / "kael"
DOWNLOADS = PROJECT_ROOT / "downloads"
for path in (PROJECT_ROOT / "character_studio", PROJECT_ROOT / "autostudio",
             PROJECT_ROOT / "assets" / "characters" / "kael", OUT_DIR, DOWNLOADS):
    path.mkdir(parents=True, exist_ok=True)
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
os.chdir(PROJECT_ROOT)
print(f"[CharacterStudio] project root: {PROJECT_ROOT}")
"""))

    for index, relative in enumerate(PY_MODULES):
        cells.append(writefile(f"module-{index}", relative))
    for index, relative in enumerate(JSON_ASSETS):
        cells.append(writefile(f"asset-{index}", relative))

    verify_cell = code("step2-verify", """
import py_compile
MODULES_WRITTEN = []
failures = []
for relative in MODULES_WRITTEN:
    try:
        py_compile.compile(str(PROJECT_ROOT / relative), doraise=True)
    except py_compile.PyCompileError as error:
        failures.append(f"{relative}: {error}")
print(f"[CharacterStudio] compiled {len(MODULES_WRITTEN)} modules, failures: {len(failures)}")
for failure in failures:
    print("  ", failure)
assert not failures, "fix the module errors above before continuing"
""")
    verify_cell["source"] = "".join(verify_cell["source"]).replace(
        "MODULES_WRITTEN = []", f"MODULES_WRITTEN = {PY_MODULES + JSON_ASSETS!r}"
    ).splitlines(keepends=True)
    cells.append(verify_cell)

    cells.append(md("step3-md", """
## 3. System libraries

Blender's Linux build needs a handful of shared libraries that a bare Colab image does
not ship. `apt-get` is idempotent, so re-running this cell is cheap.
"""))
    cells.append(code("step3-code", """
PACKAGES = [
    "libxi6", "libxxf86vm1", "libxfixes3", "libxrender1", "libgl1", "libglu1-mesa",
    "libsm6", "libice6", "libxkbcommon0", "libgomp1", "libegl1", "libxrandr2",
    "libxinerama1", "libxcursor1", "libfontconfig1", "libfreetype6", "ffmpeg",
]
import subprocess
print("[CharacterStudio] installing system libraries (this takes about a minute)")
result = subprocess.run(["apt-get", "install", "-y", "-qq", *PACKAGES],
                        capture_output=True, text=True)
if result.returncode != 0:
    subprocess.run(["apt-get", "update", "-qq"], capture_output=True, text=True)
    result = subprocess.run(["apt-get", "install", "-y", "-qq", *PACKAGES],
                            capture_output=True, text=True)
print("[CharacterStudio] apt exit code:", result.returncode)
if result.returncode != 0:
    print((result.stderr or result.stdout)[-1500:])
"""))

    cells.append(md("step4-md", """
## 4. Verify FFmpeg

Milestone 2A renders stills, so FFmpeg is not required yet. It is verified now because
Milestone 3 encodes the preview renders into a shot.
"""))
    cells.append(code("step4-code", """
import shutil, subprocess
ffmpeg = shutil.which("ffmpeg")
if ffmpeg:
    version = subprocess.run([ffmpeg, "-version"], capture_output=True, text=True).stdout.splitlines()[0]
    print(f"[CharacterStudio] FFmpeg ready: {version}")
    FFMPEG_OK = True
else:
    print("[CharacterStudio] warning: FFmpeg missing; stills still render, video export will not")
    FFMPEG_OK = False
"""))

    cells.append(md("step5-md", f"""
## 5. Install Blender

Same pinned release and checksum as Milestone 1: **{BLENDER_DIRNAME}**. The archive is
verified before it is unpacked, and the binary is checked with `ldd` for missing
libraries.
"""))
    cells.append(code("step5-code", f"""
import hashlib, subprocess, tarfile, urllib.request

BLENDER_URL = "{BLENDER_URL}"
BLENDER_SHA256 = "{BLENDER_SHA256}"
BLENDER_DIR = PROJECT_ROOT / "{BLENDER_DIRNAME}"
BLENDER = BLENDER_DIR / "blender"
ARCHIVE = DOWNLOADS / "{BLENDER_DIRNAME}.tar.xz"

def sha256_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

if not BLENDER.is_file():
    if not ARCHIVE.is_file():
        print("[CharacterStudio] downloading Blender (377 MB)")
        urllib.request.urlretrieve(BLENDER_URL, ARCHIVE)
    print("[CharacterStudio] verifying the checksum")
    actual = sha256_of(ARCHIVE)
    assert actual == BLENDER_SHA256, f"checksum mismatch: {{actual}}"
    print("[CharacterStudio] checksum OK, unpacking")
    with tarfile.open(ARCHIVE) as tar:
        tar.extractall(PROJECT_ROOT)
    BLENDER.chmod(0o755)
else:
    print("[CharacterStudio] Blender already installed")

version = subprocess.run([str(BLENDER), "--version"], capture_output=True, text=True).stdout.splitlines()
print("[CharacterStudio] " + (version[0] if version else "no version output"))
missing = subprocess.run(["ldd", str(BLENDER)], capture_output=True, text=True).stdout
missing = [line.strip() for line in missing.splitlines() if "not found" in line]
print(f"[CharacterStudio] missing shared libraries: {{len(missing)}}")
for line in missing:
    print("  ", line)
"""))

    cells.append(md("step6-md", """
## 6. Get and install MPFB and the CC0 human assets

Four things happen here, and each one is verified before the next:

1. **Download** with a real user agent across two official sources, SHA-256 checked.
   The first Colab run died on `HTTP Error 403` because extensions.blender.org refuses the
   default `Python-urllib` user agent. The downloader now sends a browser user agent and
   falls back to the official media URL.
2. **Install** the extension into Blender's user repository. The configuration folder is
   created if it is missing, Blender's own `install-file` command is tried first, and if it
   does not leave a working extension on disk the verified archive is extracted directly so
   `blender_manifest.toml` sits at the root of the extension folder. Full stdout and stderr
   are printed either way.
3. **Activate and verify** MPFB inside Blender background mode, resolving the real module
   name rather than assuming one.
4. **Install the CC0 asset pack** through MPFB's own asset service.

If both sources fail, the notebook asks you to upload the zip by hand. If Drive is mounted,
verified archives are cached so later sessions skip the download entirely.
"""))
    cells.append(code("step6-code", """
USE_DRIVE_CACHE = False      # set True after mounting Drive to reuse verified archives
ALLOW_MANUAL_UPLOAD = True   # ask for an upload if every source fails

from character_studio import assets

if USE_DRIVE_CACHE:
    from google.colab import drive
    drive.mount("/content/drive")
    print(f"[CharacterStudio] Drive cache available: {assets.drive_cache_available()} at {assets.DRIVE_CACHE}")

MPFB_ZIP = DOWNLOADS / assets.MPFB["filename"]
CC0_ZIP = DOWNLOADS / assets.SYSTEM_ASSETS["filename"]

print(f"[CharacterStudio] MPFB {assets.MPFB['version']} - code {assets.MPFB['license_code']}, "
      f"assets {assets.MPFB['license_assets']}")
mpfb_source = assets.ensure_asset(assets.MPFB, MPFB_ZIP, allow_upload=ALLOW_MANUAL_UPLOAD)
print(f"[CharacterStudio] MPFB archive verified from: {mpfb_source['source']}")

print(f"[CharacterStudio] MakeHuman system assets - licence {assets.SYSTEM_ASSETS['license_assets']}")
cc0_source = assets.ensure_asset(assets.SYSTEM_ASSETS, CC0_ZIP, allow_upload=ALLOW_MANUAL_UPLOAD)
print(f"[CharacterStudio] asset pack verified from: {cc0_source['source']}")
"""))

    cells.append(code("step6-install", """
import json, subprocess

from character_studio import assets as asset_tools

print("[CharacterStudio] installing the verified MPFB archive")
install = asset_tools.install_extension(BLENDER, MPFB_ZIP)
print(f"[CharacterStudio] install method:   {install['method']}")
print(f"[CharacterStudio] extension folder: {install['path']}")
for attempt in install.get("attempts", []):
    print(f"[CharacterStudio] rejected attempt: {attempt}")

installed_dir = asset_tools.installed_extension_dir()
assert installed_dir is not None, (
    "MPFB is still not on disk after installation. Download "
    f"{assets.MPFB['filename']} from {assets.MPFB['manual_page']} and upload it in step 6."
)
print(f"[CharacterStudio] confirmed on disk: {installed_dir}")

print("[CharacterStudio] activating MPFB and installing the CC0 asset pack inside Blender")
check = subprocess.run(
    [str(BLENDER), "-b", "--python", str(PROJECT_ROOT / "character_studio" / "mpfb_check.py"),
     "--", "--install-assets", str(CC0_ZIP)],
    capture_output=True, text=True, timeout=3600,
)
MPFB_STATUS = {}
for line in check.stdout.splitlines():
    if line.startswith("MPFB_STATUS:"):
        MPFB_STATUS = json.loads(line.split("MPFB_STATUS:", 1)[1])
    elif line.startswith(("MPFB", "  ")):
        print(line)
print(f"[CharacterStudio] mpfb_check exit code: {check.returncode}")
if not MPFB_STATUS:
    print(check.stdout[-2000:])
    print(check.stderr[-2000:])
"""))

    cells.append(code("step6-status", """
def yes_no(value):
    return "YES" if value else "NO"

print("[CharacterStudio] installation status")
print(f"  Blender installed:           {yes_no(BLENDER.is_file())}")
print(f"  MPFB installed:              {yes_no(MPFB_STATUS.get('installed_on_disk'))}")
print(f"  MPFB activated:              {yes_no(MPFB_STATUS.get('activated'))}")
print(f"  MakeHuman assets available:  {yes_no(MPFB_STATUS.get('system_assets'))}")
print(f"  MPFB version:                {MPFB_STATUS.get('version') or 'unknown'}")
print(f"  MPFB path:                   {MPFB_STATUS.get('installed_path') or 'not found'}")
if MPFB_STATUS.get("error"):
    print(f"  error: {MPFB_STATUS['error']}")

MPFB_READY = all([
    MPFB_STATUS.get("installed_on_disk"),
    MPFB_STATUS.get("activated"),
    MPFB_STATUS.get("system_assets"),
])
if not MPFB_READY:
    print()
    print("  Character generation will stop rather than render a substitute.")
    print(f"  Manual fix: download {assets.MPFB['filename']} from {assets.MPFB['manual_page']}")
    print("  then re-run this step and upload the file when prompted.")
"""))

    cells.append(md("step7-md", """
## 7. Choose the render device

Detection is not the same as use: Cycles will quietly render on the CPU if the compute
backend is unset. `build_character.py` enables the backend and then reports whether a GPU
was really active, and that report is printed after the render.
"""))
    cells.append(code("step7-code", """
import json, subprocess

probe_script = PROJECT_ROOT / "autostudio" / "gpu_probe.py"
result = subprocess.run([str(BLENDER), "-b", "--factory-startup", "--python", str(probe_script)],
                        capture_output=True, text=True, timeout=300)
probe = {}
for line in result.stdout.splitlines():
    if line.startswith("AUTOTOON_GPU:"):
        probe = json.loads(line.split("AUTOTOON_GPU:", 1)[1])

gpu_available = bool(probe.get("gpu_available"))
DECISION = {
    "device": "GPU" if gpu_available else "CPU",
    "reason": f"GPU via {probe.get('device_type')}" if gpu_available else "no usable GPU device found",
}
print(f"[CharacterStudio] render decision: {DECISION['device']} - {DECISION['reason']}")
"""))

    cells.append(md("step8-md", """
## 8. Build Kael and render the first preview

The substitute body is **off**. If MPFB cannot generate a real human, this cell stops with
an error and prints the manual fix, because a low-quality stand-in would hide the failure
and waste your time. Set `ALLOW_FALLBACK = True` only if you deliberately want to debug the
pipeline without MPFB.
"""))
    cells.append(code("step8-code", """
import json, subprocess, time

ALLOW_FALLBACK = False   # a substitute character hides real failures

if not MPFB_READY and not ALLOW_FALLBACK:
    raise RuntimeError("MPFB is not usable, so the build will not run. Fix step 6 first.")

BASE_COMMAND = [
    str(BLENDER), "-b", "--python-exit-code", "1",
    "--python", str(PROJECT_ROOT / "build_character.py"), "--",
    "--provider", "mpfb",
    "--pack-archive", str(CC0_ZIP),
    "--device", DECISION["device"],
]
if ALLOW_FALLBACK:
    BASE_COMMAND.append("--allow-fallback")

started = time.time()
process = subprocess.Popen(
    BASE_COMMAND + ["--out-dir", str(OUT_DIR), "--view", "three_quarter", "--quality", "draft"],
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
)
for line in process.stdout:
    if line.startswith(("KAEL:", "AUTOTOON:")):
        print(line.rstrip())
process.wait()
print(f"[CharacterStudio] build finished in {time.time() - started:.1f} s, exit {process.returncode}")

if process.returncode != 0:
    print()
    print("[CharacterStudio] the build stopped on purpose; no substitute character was rendered")
    print(f"[CharacterStudio] download {assets.MPFB['filename']} from {assets.MPFB['manual_page']}")
    print("[CharacterStudio] then re-run step 6 and upload it when prompted")
    raise RuntimeError(f"character build failed with exit code {process.returncode}")

RENDER_INFO = json.loads((OUT_DIR / "render_info.json").read_text())
STATUS = RENDER_INFO["status"]
print("[CharacterStudio] generation status")
print(f"  Blender installed:           {yes_no(STATUS['blender_installed'])}")
print(f"  MPFB installed:              {yes_no(STATUS['mpfb_installed'])}")
print(f"  MPFB activated:              {yes_no(STATUS['mpfb_activated'])}")
print(f"  MakeHuman assets available:  {yes_no(STATUS['mpfb_assets'])}")
print(f"  Real MPFB human generated:   {yes_no(STATUS['real_mpfb_human'])}")
print(f"  Procedural fallback used:    {yes_no(STATUS['procedural_fallback'])}")
print(f"  GPU rendering active:        {yes_no(STATUS['gpu_active'])}")
print(json.dumps({key: RENDER_INFO[key] for key in
                  ("provider", "polygons", "part_objects", "vertex_groups", "armature", "device_used")},
                 indent=2))
"""))

    cells.append(md("step9-md", "## 9. Look at the preview"))
    cells.append(code("step9-code", """
from IPython.display import Image, display
from PIL import Image as PILImage

path = OUT_DIR / "previews" / "kael_three_quarter.png"
assert path.is_file(), f"no render at {path}"
with PILImage.open(path) as image:
    size = image.size
print(f"[CharacterStudio] {path.name}: {size[0]}x{size[1]}, {path.stat().st_size / 1024:.0f} KB")
display(Image(filename=str(path)))
"""))

    cells.append(md("step10-md", """
## 10. Optional: higher quality views

Set `RENDER_EXTRA_VIEWS = True` for the cinematic set: full body front, three-quarter
portrait, side profile and back view at standard quality. This is the slow cell.
"""))
    cells.append(code("step10-code", """
RENDER_EXTRA_VIEWS = False

if RENDER_EXTRA_VIEWS:
    for view in ("front", "three_quarter", "side", "back"):
        command = BASE_COMMAND + [
            "--out-dir", str(OUT_DIR), "--view", view, "--quality", "standard",
            "--no-blend-save",
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        print(f"[CharacterStudio] {view}: exit {result.returncode}")
        if result.returncode != 0:
            print(result.stdout[-1500:])
    from IPython.display import display as _display
    for view in ("front", "three_quarter", "side", "back"):
        candidate = OUT_DIR / "previews" / f"kael_{view}.png"
        if candidate.is_file():
            _display(Image(filename=str(candidate)))
else:
    print("[CharacterStudio] skipped - set RENDER_EXTRA_VIEWS = True to render the cinematic set")
"""))

    cells.append(md("step11-md", """
## 11. Optional: turnaround mode

Renders all four views at draft quality for model review. This is a still turnaround,
not an animation: the animation system is Milestone 3.
"""))
    cells.append(code("step11-code", """
RENDER_TURNAROUND = False

if RENDER_TURNAROUND:
    command = BASE_COMMAND + [
        "--out-dir", str(OUT_DIR / "turnaround"), "--turnaround", "--quality", "draft",
        "--no-blend-save",
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    print(f"[CharacterStudio] turnaround exit {result.returncode}")
    for view in ("front", "three_quarter", "side", "back"):
        candidate = OUT_DIR / "turnaround" / "previews" / f"kael_{view}.png"
        if candidate.is_file():
            display(Image(filename=str(candidate)))
else:
    print("[CharacterStudio] skipped - set RENDER_TURNAROUND = True")
"""))

    cells.append(md("step12-md", """
## 12. Download the editable project

`KaelVaryn_Character.blend` contains the character, the materials, the studio lighting
and the camera rig, ready to open in Blender for sculpting, retopology or animation.
"""))
    cells.append(code("step12-code", """
blend = OUT_DIR / "KaelVaryn_Character.blend"
print(f"[CharacterStudio] project: {blend} ({blend.stat().st_size / 1e6:.1f} MB)")
if HARDWARE["in_colab"]:
    from google.colab import files
    files.download(str(blend))
else:
    print("[CharacterStudio] not running in Colab - the file is on disk at the path above")
"""))

    cells.append(md("limitations", """
## Known limitations

* **Character quality is unverified outside Colab.** The modules were validated with a
  stub `bpy`; only a real Blender run shows whether the face, hair and hardware read well.
* **The fallback body is not production quality.** If MPFB fails, Step 8 prints a warning.
  Do not judge the art direction from the fallback.
* **No animation.** The rig exists and the mesh is weighted, but nothing is keyframed.
* **No facial rig yet.** Brows, lids and lips are geometry; shape keys come later.
* **Single character.** The asset structure supports more characters, but only Kael is defined.
* **Blender and assets are re-downloaded per session** (about 0.7 GB). A Drive cache is a
  later optimisation.
"""))

    return cells


def build_notebook() -> dict:
    cells = build_cells()
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "name": "python3"},
            "language_info": {"name": "python"},
            "colab": {"provenance": [], "toc_visible": True},
            "accelerator": "GPU",
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def main() -> int:
    notebook = build_notebook()
    NOTEBOOK.write_text(json.dumps(notebook, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    code_cells = sum(1 for cell in notebook["cells"] if cell["cell_type"] == "code")
    print(f"wrote {NOTEBOOK} with {len(notebook['cells'])} cells ({code_cells} code)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
