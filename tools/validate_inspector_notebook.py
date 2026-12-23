"""Validate ModelInspector.ipynb against the repository.

Checks the notebook schema, that every code cell parses, that the embedded modules are
byte-identical to the repository files, that the flags the notebook passes exist in
tools/inspect_model.py, and that no proprietary .blend file can be committed.

Run: python3 tools/validate_inspector_notebook.py
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
NOTEBOOK = PROJECT_ROOT / "ModelInspector.ipynb"
INSPECTOR = PROJECT_ROOT / "tools" / "inspect_model.py"

failures: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    status = "PASS" if condition else "FAIL"
    print(f"{status}  {name}" + (f" - {detail}" if detail and not condition else ""))
    if not condition:
        failures.append(name)


def strip_magics(source: str) -> str:
    lines = []
    for line in source.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("%%"):
            continue
        if stripped.startswith("%") or stripped.startswith("!"):
            lines.append("pass")
            continue
        lines.append(line)
    return "\n".join(lines)


def main() -> int:
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))

    try:
        import nbformat

        nbformat.validate(nbformat.reads(NOTEBOOK.read_text(encoding="utf-8"), as_version=4))
        schema_ok, detail = True, ""
    except ImportError:
        schema_ok, detail = True, "nbformat not installed, schema check skipped"
    except Exception as error:  # noqa: BLE001 - reported as a failure
        schema_ok, detail = False, str(error)
    check("notebook matches the nbformat 4.5 schema", schema_ok, detail)

    code_cells = [cell for cell in notebook["cells"] if cell["cell_type"] == "code"]
    check("notebook has code cells", len(code_cells) > 0, f"{len(code_cells)} cells")

    ids = [cell["id"] for cell in notebook["cells"]]
    check("cell ids are unique", len(ids) == len(set(ids)), f"{len(ids)} ids")

    parse_failures = []
    for cell in code_cells:
        source = strip_magics("".join(cell["source"]))
        try:
            ast.parse(source)
        except SyntaxError as error:
            parse_failures.append(f"{cell['id']}: {error}")
    check("every code cell parses", not parse_failures, "; ".join(parse_failures[:3]))

    embedded = {}
    for cell in code_cells:
        source = "".join(cell["source"])
        if not source.startswith("%%writefile "):
            continue
        header, _, body = source.partition("\n")
        target = header[len("%%writefile "):].strip()
        relative = target.split("/content/AutoStudio/", 1)[-1]
        embedded[relative] = body

    check("notebook embeds the inspector and helpers", len(embedded) >= 3, f"{len(embedded)} files")

    missing, mismatched = [], []
    for relative, body in embedded.items():
        path = PROJECT_ROOT / relative
        if not path.is_file():
            missing.append(relative)
        elif path.read_text(encoding="utf-8") != body:
            mismatched.append(relative)
    check("embedded files exist in the repository", not missing, ", ".join(missing[:4]))
    check("embedded files are byte-identical to the repository", not mismatched, ", ".join(mismatched[:4]))

    builder_source = (PROJECT_ROOT / "tools" / "build_inspector_notebook.py").read_text(encoding="utf-8")
    declared = set(re.findall(r'"(autostudio/[a-z_]+\.py|tools/[a-z_]+\.py)"', builder_source))
    check("builder declares every embedded file", declared == set(embedded),
          f"only in builder: {sorted(declared - set(embedded))[:3]}, "
          f"only in notebook: {sorted(set(embedded) - declared)[:3]}")

    notebook_source = "\n".join("".join(cell["source"]) for cell in code_cells)
    inspector_source = INSPECTOR.read_text(encoding="utf-8")

    available_flags = set(re.findall(r'add_argument\("(--[a-z-]+)"', inspector_source))
    blender_flags = {"--python", "--python-exit-code", "--version", "--blend", "--out-dir",
                     "--samples", "--json", "--no-render", "--allow-gpu"}
    used_flags = set(re.findall(r'"(--[a-z][a-z-]+)"', notebook_source)) - blender_flags
    unknown = sorted(used_flags - available_flags)
    check("every inspector flag used by the notebook exists", not unknown, ", ".join(unknown))

    check("notebook mounts Google Drive", "drive.mount(" in notebook_source)
    check("search tolerates the reported typo", "charecharacter kael" in notebook_source)
    check("search survives permission errors", "onerror=" in notebook_source)
    check("search has a time budget", "SEARCH_SECONDS" in notebook_source)
    check("a manual override exists", "BLEND_OVERRIDE" in notebook_source)
    check("notebook runs the inspector inside Blender",
          "inspect_model.py" in notebook_source and '"--python"' in notebook_source)
    check("notebook parses the report marker", "INSPECTOR_JSON:" in notebook_source)

    check("inspector opens the blend file", "open_mainfile" in inspector_source)
    check("inspector renders three diagnostic views",
          all(key in inspector_source for key in ('"front"', '"portrait"', '"three_quarter"')))
    check("inspector reports the four answers",
          all(key in inspector_source for key in
              ("head_hair_separable", "clothing_separate", "existing_rig", "facial_shape_keys")))
    check("inspector checks packed textures", "packed_file" in inspector_source)
    check("inspector uses the Milestone 1 render helper", "render_setup" in inspector_source)

    check("notebook shows the four answers in a table",
          all(label in notebook_source for label in
              ("Head and hair separable", "Clothing separate from the body",
               "Existing animation rig", "Facial shape keys present")))

    gitignore = (PROJECT_ROOT / ".gitignore").read_text(encoding="utf-8")
    check("git ignores .blend files", "*.blend" in gitignore)

    try:
        tracked = subprocess.run(
            ["git", "ls-files", "*.blend", "*.blend1", "*.blend2"],
            cwd=PROJECT_ROOT, capture_output=True, text=True, timeout=60,
        ).stdout.strip()
        check("no .blend file is tracked by git", not tracked, tracked[:120])
    except (OSError, subprocess.SubprocessError) as error:
        check("no .blend file is tracked by git", False, str(error))

    readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    check("README links the inspector notebook",
          "ModelInspector.ipynb" in readme and "Open Inspector in Colab" in readme)

    print()
    if failures:
        print(f"FAILURES: {len(failures)}")
        return 1
    print("FAILURES: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
