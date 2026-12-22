"""Blender-side MPFB runtime: enable the extension, import it, verify it, install assets.

Everything here runs inside Blender. It answers the questions that matter separately:
is MPFB on disk, is it activated, does it import, and are the MakeHuman assets installed.
Detection is never treated as success.
"""

from __future__ import annotations

import importlib
import zipfile
from pathlib import Path

import bpy

MODULE = "bl_ext.user_default.mpfb"


def _extension_roots() -> list[Path]:
    roots: list[Path] = []
    try:
        roots.append(Path(bpy.utils.user_resource("EXTENSIONS")))
    except (AttributeError, TypeError):
        pass
    roots.append(
        Path.home() / ".config" / "blender"
        / f"{bpy.app.version[0]}.{bpy.app.version[1]}" / "extensions"
    )
    return [root for root in roots if root.is_dir()]


def installed_dir() -> Path | None:
    for root in _extension_roots():
        for manifest in root.glob("*/mpfb/blender_manifest.toml"):
            return manifest.parent
    return None


def enable(log=print) -> bool:
    try:
        bpy.ops.preferences.addon_enable(module=MODULE)
        return True
    except Exception as exc:  # noqa: BLE001 - reported as a status field
        log(f"  could not activate {MODULE}: {exc}")
        return False


def module():
    return importlib.import_module(MODULE)


def services():
    return importlib.import_module(f"{MODULE}.services")


def status(log=print) -> dict:
    """Report installation, activation, import, version and asset availability."""
    directory = installed_dir()
    report = {
        "blender_version": bpy.app.version_string,
        "module": MODULE,
        "installed_on_disk": directory is not None,
        "installed_path": str(directory) if directory else "",
        "activated": False,
        "importable": False,
        "version": None,
        "package": None,
        "human_service": False,
        "system_assets": False,
        "system_assets_modern": None,
        "asset_roots": [],
        "error": None,
    }
    report["activated"] = enable(log)

    try:
        mpfb = module()
        report["importable"] = True
        report["version"] = ".".join(str(part) for part in (getattr(mpfb, "VERSION", ()) or ()))
        context = getattr(mpfb, "MPFB_CONTEXTUAL_INFORMATION", {}) or {}
        report["package"] = context.get("package") or context.get("module") or MODULE

        svc = services()
        report["human_service"] = hasattr(svc, "HumanService")
        report["system_assets"] = bool(svc.AssetService.system_assets_pack_is_installed())
        try:
            report["system_assets_modern"] = list(
                svc.AssetService.check_if_modern_makehuman_system_assets_installed()
            )
        except Exception:  # noqa: BLE001 - optional detail
            pass
        try:
            report["asset_roots"] = [str(path) for path in svc.AssetService.get_asset_roots("clothes")]
        except Exception:  # noqa: BLE001 - optional detail
            pass
    except Exception as exc:  # noqa: BLE001 - reported as a status field
        report["error"] = f"{type(exc).__name__}: {exc}"

    return report


def install_system_assets(zip_path: Path, log=print) -> dict:
    """Install the CC0 system asset pack the way MPFB's own operator does."""
    svc = services()
    asset_service = svc.AssetService
    data_dir = svc.LocationService.get_user_data()
    log(f"  installing the CC0 asset pack into {data_dir}")

    problem = asset_service.check_asset_pack_zip(str(zip_path))
    if problem is not None:
        log(f"  zip needs repair: {problem}")
        failure = asset_service.fix_and_extract_asset_pack_zip(str(zip_path), data_dir)
        if failure is not None:
            raise RuntimeError(f"asset pack install failed: {failure}")
    else:
        with zipfile.ZipFile(zip_path) as archive:
            archive.extractall(data_dir)

    asset_service.update_all_asset_lists()
    return {
        "data_dir": str(data_dir),
        "installed": bool(asset_service.system_assets_pack_is_installed()),
    }
