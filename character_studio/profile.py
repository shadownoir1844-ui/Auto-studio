"""Load and validate the permanent character definition files."""

from __future__ import annotations

import json
from pathlib import Path

CHARACTER_ID = "kael_varyn_001"
REQUIRED_FILES = ("character.json", "materials.json", "identity.json")


def character_root(project_root: Path) -> Path:
    return Path(project_root) / "assets" / "characters" / "kael"


def load_character(project_root: Path) -> dict:
    """Return character, materials and identity definitions in one dictionary."""
    root = character_root(project_root)
    missing = [name for name in REQUIRED_FILES if not (root / name).is_file()]
    if missing:
        raise FileNotFoundError(f"missing character files in {root}: {', '.join(missing)}")

    loaded = {name.split(".")[0]: json.loads((root / name).read_text(encoding="utf-8")) for name in REQUIRED_FILES}
    character = loaded["character"]
    if character.get("character_id") != CHARACTER_ID:
        raise ValueError(f"unexpected character id: {character.get('character_id')!r}")
    if not 1.5 <= float(character["demographics"]["height_m"]) <= 2.1:
        raise ValueError("height_m outside the supported range")
    return {
        "character": character,
        "materials": loaded["materials"],
        "identity": loaded["identity"],
        "root": root,
    }


def palette(profile: dict) -> dict:
    return profile["materials"]["palette"]


def material_specs(profile: dict) -> dict:
    return profile["materials"]["materials"]


def view_settings(profile: dict, view: str) -> dict:
    views = profile["character"]["views"]
    if view not in views:
        raise KeyError(f"unknown view {view!r}; expected one of {sorted(views)}")
    return views[view]
