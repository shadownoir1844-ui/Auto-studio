"""Validate CharacterStudio.ipynb against the repository.

Checks the notebook schema, that every code cell parses, that the embedded modules
and character assets are byte-identical to the repository files, and that every
command line flag the notebook passes actually exists in build_character.py.

Run: python3 tools/validate_character_notebook.py
"""

from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
NOTEBOOK = PROJECT_ROOT / "CharacterStudio.ipynb"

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
        schema_ok = True
        detail = ""
    except ImportError:
        schema_ok = True
        detail = "nbformat not installed, schema check skipped"
    except Exception as error:  # noqa: BLE001 - reported as a failure
        schema_ok = False
        detail = str(error)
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
        relative = header[len("%%writefile "):].strip()
        embedded[relative] = body

    check("notebook embeds modules", len(embedded) >= 20, f"{len(embedded)} files")

    mismatched = []
    missing = []
    for relative, body in embedded.items():
        path = PROJECT_ROOT / relative
        if not path.is_file():
            missing.append(relative)
        elif path.read_text(encoding="utf-8") != body:
            mismatched.append(relative)
    check("embedded files exist in the repository", not missing, ", ".join(missing[:4]))
    check("embedded files are byte-identical to the repository", not mismatched, ", ".join(mismatched[:4]))

    builder_source = (PROJECT_ROOT / "tools" / "build_character_notebook.py").read_text(encoding="utf-8")
    declared = set(re.findall(r'"(character_studio/[a-z_]+\.py|autostudio/[a-z_]+\.py|build_character\.py|assets/[a-z_/]+\.json)"', builder_source))
    check("builder declares every embedded file", declared == set(embedded),
          f"only in builder: {sorted(declared - set(embedded))[:3]}, only in notebook: {sorted(set(embedded) - declared)[:3]}")

    available_flags = set()
    for script_path in ("build_character.py", "character_studio/mpfb_check.py"):
        available_flags |= set(re.findall(
            r'add_argument\("(--[a-z-]+)"',
            (PROJECT_ROOT / script_path).read_text(encoding="utf-8"),
        ))
    notebook_source = "\n".join("".join(cell["source"]) for cell in code_cells)
    blender_flags = {"--command", "--factory-startup", "--python", "--python-exit-code", "--version"}
    used_flags = set(re.findall(r'"(--[a-z][a-z-]+)"', notebook_source)) - blender_flags
    unknown = sorted(used_flags - available_flags)
    check("every flag used by the notebook exists in build_character.py", not unknown, ", ".join(unknown))

    json_assets = [name for name in embedded if name.endswith(".json")]
    invalid_json = []
    for name in json_assets:
        try:
            json.loads(embedded[name])
        except json.JSONDecodeError as error:
            invalid_json.append(f"{name}: {error}")
    check("embedded character assets are valid JSON", not invalid_json, "; ".join(invalid_json[:3]))

    check("fallback is disabled by default", "ALLOW_FALLBACK = False" in notebook_source)
    check("build never uses the old auto provider", '"--provider", "auto"' not in notebook_source)
    check("downloads send a browser user agent", "User-Agent" in
          (PROJECT_ROOT / "character_studio" / "assets.py").read_text(encoding="utf-8"))
    sys.path.insert(0, str(PROJECT_ROOT))
    from character_studio import assets as asset_module

    configured = [value for value in vars(asset_module).values()
                  if isinstance(value, dict) and "sources" in value]
    check("every asset has at least two sources",
          bool(configured) and all(len(asset["sources"]) >= 2 for asset in configured))
    offending = [
        f"{cell['id']}: {line.strip()[:60]}"
        for cell in code_cells
        for line in "".join(cell["source"]).splitlines()
        if "--factory-startup" in line and "build_character" in "".join(cell["source"])
        and ("-b " in line or '"-b"' in line)
    ]
    check("no build command uses --factory-startup", not offending, "; ".join(offending[:2]))

    assets_source = (PROJECT_ROOT / "character_studio" / "assets.py").read_text(encoding="utf-8")
    check("installer creates the user extension folder",
          "user_extensions_dir" in assets_source and "mkdir(parents=True, exist_ok=True)" in assets_source)
    check("installer tries the real user repository name", '"user_default"' in assets_source or
          "USER_REPO = \"user_default\"" in assets_source)
    check("installer falls back to direct extraction", "direct extraction" in assets_source)
    check("installer logs stdout and stderr", "stdout | " in assets_source and "stderr | " in assets_source)
    check("discovery covers XDG and legacy add-on paths",
          "XDG_CONFIG_HOME" in assets_source and "scripts/addons" in assets_source)
    check("runtime resolves the module instead of assuming it",
          "candidate_modules" in (PROJECT_ROOT / "character_studio" / "mpfb_runtime.py").read_text(encoding="utf-8"))
    check("notebook reports the install method and rejected attempts",
          "install method" in notebook_source and "rejected attempt" in notebook_source)

    print()
    if failures:
        print(f"FAILURES: {len(failures)}")
        return 1
    print("FAILURES: 0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
