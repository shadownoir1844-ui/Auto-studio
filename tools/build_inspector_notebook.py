"""Generate ModelInspector.ipynb from tools/inspect_model.py and autostudio/.

The notebook embeds the inspection script as a ``%%writefile`` cell so it stays
self-contained in Colab while the repository keeps a real, importable module.
Run this after editing the script:

    python3 tools/build_inspector_notebook.py
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "ModelInspector.ipynb"
PROJECT_DIR = "/content/AutoStudio"

MODULE_FILES = (
    "autostudio/__init__.py",
    "autostudio/render_setup.py",
    "tools/inspect_model.py",
)

TITLE = r'''# AutoToon Studio — Model Inspector

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/shadownoir1844-ui/Auto-studio/blob/main/ModelInspector.ipynb)

Before animating a character, find out what the `.blend` file actually contains. This
notebook opens your model in headless Blender, lists everything inside it, answers four
production questions with evidence, and renders three diagnostic images.

**What it answers**

| Question | Why it matters |
| --- | --- |
| Is the head and hair separable? | Swap hairstyles, add facial close-ups |
| Is clothing a separate object? | Change costumes without rebuilding the body |
| Is there an existing animation rig? | Rig from scratch or animate immediately |
| Are facial shape keys present? | Blink, talk, and emote, or build a face rig |

**What it does**

1. Detects the Colab hardware.
2. Mounts Google Drive and finds the `.blend` file, tolerating typos in folder names.
3. Installs the same pinned, checksum-verified Blender 4.5 LTS used in Milestone 1.
4. Writes the inspection script and the render helpers to disk.
5. Inspects the file in Blender: objects, hierarchy, rig, shape keys, textures.
6. Renders a front view, a portrait and a three-quarter view in a neutral studio.
7. Shows the images and a plain summary table.

**How to run it**

1. Upload the `.blend` to `MyDrive/character kael/` (any folder with "kael" in the name works).
2. Choose `Runtime ▸ Run all` and approve the Drive mount.

Nothing is uploaded anywhere. The model stays in your Drive, and the repository ignores
`.blend` files so a proprietary asset can never be committed by accident.

A GPU runtime makes the renders faster, but CPU works and is selected automatically.
'''

STEP_1_MD = r'''## Step 1 — Hardware, paths and the pinned Blender release

Colab gives a fresh machine each session, so the first cell records what we have and
defines the same Blender build Milestone 1 uses. Pinning the version and checking the
SHA-256 means every inspection runs on an identical renderer.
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
INSPECT_DIR = OUTPUT_DIR / "inspection"

# Same pinned official Blender LTS release as Milestone 1.
BLENDER_VERSION = "4.5.18"
BLENDER_SERIES = ".".join(BLENDER_VERSION.split(".")[:2])
BLENDER_ARCHIVE = f"blender-{BLENDER_VERSION}-linux-x64.tar.xz"
BLENDER_URL = f"https://download.blender.org/release/Blender{BLENDER_SERIES}/{BLENDER_ARCHIVE}"
BLENDER_SHA256 = "1109ac2261edee8d1074283ddefc6f150a7590e1d6c73ac00144ce64cc81ffad"
BLENDER_DIR = PROJECT_DIR / f"blender-{BLENDER_VERSION}-linux-x64"
BLENDER_BIN = BLENDER_DIR / "blender"

RENDER_SAMPLES = 48   # lower this to 16 for a quick look, raise it for portfolio stills


def say(message):
    """Print a progress line that is easy to find in long Colab output."""
    print(f"[Inspector] {message}", flush=True)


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
    if shutil.which("nvidia-smi"):
        try:
            result = run(
                ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                timeout=60, check=False,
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


for folder in (PROJECT_DIR, OUTPUT_DIR, INSPECT_DIR, PROJECT_DIR / "autostudio", PROJECT_DIR / "tools"):
    folder.mkdir(parents=True, exist_ok=True)

ENV = {
    "colab": in_colab(),
    "python": platform.python_version(),
    "platform": f"{platform.system()} {platform.release()}",
    "cpu_count": os.cpu_count(),
    "ram_gb": read_total_ram_gb(),
    "gpu": read_gpu_info(),
    "free_disk_gb": shutil.disk_usage(PROJECT_DIR).free / 1024 ** 3,
}
say(f"running in Colab: {ENV['colab']}")
say(f"Python {ENV['python']} on {ENV['platform']}")
say(f"CPU cores: {ENV['cpu_count']}  |  RAM: {ENV['ram_gb'] or 0:.1f} GB  |  free disk: {ENV['free_disk_gb']:.1f} GB")
say(f"GPU: {ENV['gpu'] or 'none detected (CPU rendering will be used)'}")
'''

STEP_2_MD = r'''## Step 2 — Mount Drive and find the model

The search is deliberately forgiving. It matches folder names after stripping spaces and
punctuation, so `character kael`, `charecharacter kael` and `Character_Kael_v2` all hit.
If nothing matches, it falls back to scanning the whole Drive for `.blend` files and picks
the most recently modified one that mentions the character.

If it picks the wrong file, set `BLEND_OVERRIDE` at the top of the next cell to the exact
path and run the cell again.
'''

STEP_2_CODE = r'''# Step 2 - mount Google Drive and locate the .blend file.
import os
import time
from pathlib import Path

DRIVE_ROOT = Path("/content/drive/MyDrive")
LOCAL_FALLBACK = None    # set to a local folder to inspect without Drive
BLEND_OVERRIDE = None    # set to an exact .blend path to skip the search

FOLDER_HINTS = (
    "character kael",
    "charecharacter kael",
    "character kale",
    "charcter kael",
    "kael character",
    "kael",
    "autotoon",
)

SEARCH_DEPTH = 4
MAX_FILES = 200
SEARCH_SECONDS = 90


def mount_drive():
    try:
        from google.colab import drive
    except ImportError:
        say("not running in Colab, Drive mount skipped")
        return False
    if DRIVE_ROOT.is_dir():
        say("Drive is already mounted")
        return True
    say("mounting Google Drive, approve the prompt")
    drive.mount("/content/drive")
    return DRIVE_ROOT.is_dir()


def normalise(text):
    """Lowercase and keep only letters and digits, so typos and separators do not matter."""
    return "".join(character for character in text.lower() if character.isalnum())


def safe_children(path):
    try:
        return sorted(path.iterdir())
    except (OSError, PermissionError):
        return []


def find_hint_folders(root, depth=SEARCH_DEPTH):
    """Every folder whose normalised name resembles one of the hints."""
    wanted = [normalise(hint) for hint in FOLDER_HINTS]
    matches = []
    queue = [(root, 0)]
    while queue:
        current, level = queue.pop(0)
        for child in safe_children(current):
            if not child.is_dir() or child.name.startswith("."):
                continue
            key = normalise(child.name)
            if len(key) >= 4 and any(candidate in key or key in candidate for candidate in wanted):
                matches.append(child)
            if level + 1 < depth:
                queue.append((child, level + 1))
    return matches


def find_blend_files(roots, max_files=MAX_FILES, budget=SEARCH_SECONDS):
    """Walk the given roots for .blend files, ignoring permission errors and hidden folders."""
    deadline = time.time() + budget
    found = []
    for root in roots:
        for current, folders, names in os.walk(root, onerror=lambda error: None):
            if time.time() > deadline:
                say(f"search stopped after {len(found)} file(s) to stay inside the time budget")
                return found
            if len(found) >= max_files:
                say(f"search stopped at {max_files} files")
                return found
            folders[:] = [folder for folder in folders if not folder.startswith(".")]
            for name in names:
                if name.lower().endswith(".blend") and not name.startswith("."):
                    found.append(Path(current) / name)
    return found


def file_age(path):
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


def file_size_mb(path):
    try:
        return path.stat().st_size / 1024 ** 2
    except OSError:
        return 0.0


def choose_blend(files, hint_folders):
    """Prefer a file inside a hinted folder, then one mentioning kael, then the newest."""
    hint_keys = [normalise(folder.name) for folder in hint_folders]

    def score(path):
        key = normalise(str(path))
        in_hint = any(hint and hint in key for hint in hint_keys)
        mentions_kael = "kael" in key
        return (in_hint, mentions_kael, file_age(path))

    return max(files, key=score)


if BLEND_OVERRIDE:
    BLEND_FILE = Path(BLEND_OVERRIDE).expanduser()
    say(f"using the override path: {BLEND_FILE}")
else:
    if LOCAL_FALLBACK:
        root = Path(LOCAL_FALLBACK).expanduser()
        say(f"using the local folder: {root}")
    else:
        if not mount_drive():
            raise RuntimeError(
                "Google Drive is not mounted. Run this cell in Colab and approve the prompt, "
                "or set LOCAL_FALLBACK to a local folder."
            )
        root = DRIVE_ROOT

    if not root.is_dir():
        raise RuntimeError(f"{root} does not exist. Mount Drive or set LOCAL_FALLBACK.")

    hint_folders = find_hint_folders(root)
    if hint_folders:
        say("folders matching the hints:")
        for folder in hint_folders[:10]:
            say(f"  {folder}")
    else:
        say("no folder name matched the hints, scanning the whole Drive instead")

    files = find_blend_files(hint_folders) if hint_folders else []
    if not files:
        say("no .blend inside the hinted folders, scanning everything (this can take a minute)")
        files = find_blend_files([root])

    if not files:
        raise RuntimeError(
            "No .blend file was found. Upload the model to MyDrive/character kael/ and run "
            "this cell again, or set BLEND_OVERRIDE to the exact path."
        )

    files.sort(key=file_age, reverse=True)
    say(f"found {len(files)} .blend file(s), newest first:")
    for candidate in files[:10]:
        try:
            shown = candidate.relative_to(root)
        except ValueError:
            shown = candidate
        say(f"  {shown}  ({file_size_mb(candidate):.1f} MB)")

    BLEND_FILE = choose_blend(files, hint_folders)
    say(f"inspecting: {BLEND_FILE}")

if not BLEND_FILE.is_file():
    raise RuntimeError(f"the chosen file does not exist: {BLEND_FILE}")
say(f"model size: {file_size_mb(BLEND_FILE):.1f} MB")
'''

STEP_3_MD = r'''## Step 3 — Install the pinned Blender

Identical to Milestone 1: download the official Linux build, verify the SHA-256, unpack it
and check that every shared library resolves. If the archive is already unpacked in this
session it is reused.
'''

STEP_3_CODE = r'''# Step 3 - download, verify and unpack the pinned Blender release.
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
            request = urllib.request.Request(url, headers={"User-Agent": "AutoToonStudio/2.2"})
            with urllib.request.urlopen(request, timeout=120) as response, open(destination, "wb") as handle:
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
say(f"Blender version: {run([str(BLENDER_BIN), '--version'], timeout=120).stdout.splitlines()[0]}")
'''

STEP_4_MD = r'''## Step 4 — Put the inspection code on disk

The inspector is a normal Python module in `tools/inspect_model.py`, not a giant cell, so
the same code can be run from a terminal or a future CI job. The render helpers come from
`autostudio/`, unchanged from Milestone 1.
'''

STEP_5_MD = r'''## Step 5 — Inspect the model in Blender

This opens the file in background mode and prints the inventory as it goes. The last line
starting with `INSPECTOR_JSON:` carries the machine-readable summary that the next cells use.
'''

STEP_5_CODE = r'''# Step 5 - run the inspector inside Blender.
INSPECTOR_SCRIPT = PROJECT_DIR / "tools" / "inspect_model.py"
if not INSPECTOR_SCRIPT.is_file():
    raise RuntimeError(f"missing {INSPECTOR_SCRIPT}, run the module cells above first")

command = [
    str(BLENDER_BIN), "-b", "--python-exit-code", "1",
    "--python", str(INSPECTOR_SCRIPT), "--",
    "--blend", str(BLEND_FILE),
    "--out-dir", str(INSPECT_DIR),
    "--samples", str(RENDER_SAMPLES),
]
say("running: " + " ".join(command))
started = time.time()
process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
report_marker = None
for line in process.stdout:
    if line.startswith("INSPECTOR_JSON:"):
        report_marker = line.strip()
        continue
    if line.startswith(("[Inspector]", "Error", "Traceback", "  File", "bpy")):
        print(line.rstrip())
process.wait()
say(f"Blender exited with {process.returncode} after {time.time() - started:.1f} s")

if process.returncode != 0 or report_marker is None:
    raise RuntimeError(
        "the inspector did not finish. Scroll up for the Blender error; a corrupt or "
        "password-protected .blend is the usual cause."
    )

REPORT_PATH = Path(json.loads(report_marker.split("INSPECTOR_JSON:", 1)[1])["path"])
REPORT = json.loads(REPORT_PATH.read_text())
say(f"report loaded from {REPORT_PATH}")
'''

STEP_6_MD = r'''## Step 6 — Look at the three diagnostic renders

Neutral grey studio, three-point lighting and the same camera framing every run, so two
models can be compared side by side.
'''

STEP_6_CODE = r'''# Step 6 - show the renders inline.
from IPython.display import Image, Markdown, display

if not REPORT["renders"]:
    say("no renders were produced (the file may contain no meshes)")
else:
    for render in REPORT["renders"]:
        path = Path(render["path"])
        display(Markdown(f"**{render['label']}** — {render['resolution']} on {render['device']}"))
        if path.is_file():
            display(Image(filename=str(path), width=520))
        else:
            say(f"missing render: {path}")
'''

STEP_7_MD = r'''## Step 7 — The answer table

The four questions, plus the inventory highlights that justify them.
'''

STEP_7_CODE = r'''# Step 7 - summary table.
summary = REPORT["summary"]
answers = [
    ("Head and hair separable", summary["head_hair_separable"]),
    ("Clothing separate from the body", summary["clothing_separate"]),
    ("Existing animation rig", summary["existing_rig"]),
    ("Facial shape keys present", summary["facial_shape_keys"]),
    ("Textures embedded or on disk", bool(REPORT["materials"]["textures_embedded"])),
]

say("answers")
for question, answer in answers:
    print(f"  {question:<38} {'YES' if answer else 'NO'}")

inventory = [
    {
        "object": record["name"],
        "type": record["type"],
        "role": record.get("role", "-"),
        "vertices": record.get("vertices", 0),
        "vertex groups": record.get("vertex_groups", 0),
        "shape keys": len(record.get("shape_keys", [])),
        "parent": record.get("parent") or "-",
    }
    for record in REPORT["objects"]
]

try:
    import pandas as pd
    display(pd.DataFrame(answers, columns=["Question", "Answer"]))
    display(pd.DataFrame(inventory))
except Exception:
    print()
    print(f"{'object':<24}{'type':<10}{'role':<10}{'verts':>8}{'groups':>8}{'keys':>6}  parent")
    for row in inventory:
        print(f"{row['object'][:23]:<24}{row['type']:<10}{row['role']:<10}"
              f"{row['vertices']:>8}{row['vertex groups']:>8}{row['shape keys']:>6}  {row['parent']}")

rig = REPORT["rig"]
print()
print(f"armatures: {rig['armatures'] or 'none'}  |  bones: {rig['bone_count']}  |  "
      f"skinned meshes: {len(rig['skinned_meshes'])}")
print(f"actions: {rig['actions'] or 'none'}")
print(f"shape keys: {REPORT['shape_keys']['shape_key_count']} total, "
      f"facial: {REPORT['shape_keys']['facial_keys'] or 'none'}")
print(f"textures: {REPORT['materials']['image_count']} image(s), "
      f"packed: {REPORT['materials']['packed_images'] or 'none'}")
for warning in REPORT["warnings"]:
    print(f"warning: {warning}")
'''

STEP_8_MD = r'''## Step 8 — Take the report with you

Downloads a zip with the JSON report and the three renders. The `.blend` itself is never
uploaded anywhere and is never committed to the repository.
'''

STEP_8_CODE = r'''# Step 8 - package the report for download.
import zipfile

bundle = OUTPUT_DIR / "kael_inspection.zip"
with zipfile.ZipFile(bundle, "w", zipfile.ZIP_DEFLATED) as archive:
    archive.write(REPORT_PATH, REPORT_PATH.name)
    for render in REPORT["renders"]:
        path = Path(render["path"])
        if path.is_file():
            archive.write(path, path.name)
say(f"bundle ready: {bundle} ({file_size_mb(bundle):.1f} MB)")

if in_colab():
    from google.colab import files
    files.download(str(bundle))
else:
    say(f"not in Colab, the bundle is at {bundle}")
'''

CLOSING = r'''## What the answers mean for production

| Result | Consequence |
| --- | --- |
| Head and hair separable: YES | You can restyle hair and frame face close-ups without touching the body |
| Head and hair separable: NO | Plan a retopology or a mask-based hair layer before close-ups |
| Clothing separate: YES | Costume swaps are a material and mesh swap |
| Clothing separate: NO | Costume changes mean editing the body mesh or using texture-only variations |
| Existing rig: YES | Animation can start immediately; check bone names before retargeting |
| Existing rig: NO | The character needs a rig, which is Milestone 3 work |
| Facial shape keys: YES | Blink and speech are possible by keyframing the morphs |
| Facial shape keys: NO | Expressions need either new shape keys or a bone-based face rig |
| Textures not embedded | Copy the texture folder next to the `.blend`, or pack the textures in Blender |

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `No .blend file was found` | Put the model in `MyDrive/character kael/`, or set `BLEND_OVERRIDE` |
| Wrong file chosen | Set `BLEND_OVERRIDE` to the exact path in step 2 |
| Blender exits non-zero | The `.blend` may be corrupt or from a much newer Blender; try opening it locally |
| Renders are slow | Lower `RENDER_SAMPLES` in step 1, or use a GPU runtime |
| Everything says NO | The asset is a single merged mesh with no rig; that is a real finding, not a bug |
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
    target = f"{PROJECT_DIR}/{relative_path}"
    return _code_cell(cell_id, f"%%writefile {target}\n{body}")


def build() -> dict:
    cells = [
        _markdown_cell("intro", TITLE),
        _markdown_cell("step1-md", STEP_1_MD),
        _code_cell("step1-code", STEP_1_CODE),
        _markdown_cell("step2-md", STEP_2_MD),
        _code_cell("step2-code", STEP_2_CODE),
        _markdown_cell("step3-md", STEP_3_MD),
        _code_cell("step3-code", STEP_3_CODE),
        _markdown_cell("step4-md", STEP_4_MD),
    ]
    for index, relative_path in enumerate(MODULE_FILES):
        cells.append(_module_cell(f"module-{index:02d}", relative_path))
    cells += [
        _markdown_cell("step5-md", STEP_5_MD),
        _code_cell("step5-code", STEP_5_CODE),
        _markdown_cell("step6-md", STEP_6_MD),
        _code_cell("step6-code", STEP_6_CODE),
        _markdown_cell("step7-md", STEP_7_MD),
        _code_cell("step7-code", STEP_7_CODE),
        _markdown_cell("step8-md", STEP_8_MD),
        _code_cell("step8-code", STEP_8_CODE),
        _markdown_cell("closing", CLOSING),
    ]

    return {
        "cells": cells,
        "metadata": {
            "colab": {
                "name": "ModelInspector.ipynb",
                "provenance": [],
                "toc_visible": True,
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
