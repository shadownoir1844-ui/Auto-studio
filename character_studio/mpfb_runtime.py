"""Blender-side MPFB runtime: enable the extension, import it, verify it, install assets.

Everything here runs inside Blender. It answers the questions that matter separately:
is MPFB on disk, is it activated, does it import, and are the MakeHuman assets installed.
Detection is never treated as success.

The module name is resolved instead of assumed: a headless Blender can register the
extension under a different repository than `user_default`, and if the repository is not
registered at all the extension folder is loaded directly so the generator still works.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
import zipfile
from pathlib import Path

import bpy

from . import assets

DEFAULT_MODULE = assets.EXTENSION_MODULE
FALLBACK_MODULES = (assets.EXTENSION_MODULE, "bl_ext.blender_org.mpfb", "mpfb")

_ACTIVE: dict[str, str] = {}


def installed_dir() -> Path | None:
    return assets.installed_extension_dir()


def candidate_modules() -> list[str]:
    """Module names Blender could use, starting with the registered repositories."""
    names: list[str] = []
    try:
        for repo in bpy.context.preferences.extensions.repos:
            directory = getattr(repo, "directory", "")
            module = getattr(repo, "module", "")
            if directory and module and (Path(directory) / "mpfb" / "blender_manifest.toml").is_file():
                names.append(f"bl_ext.{module}.mpfb")
    except (AttributeError, TypeError, RuntimeError):
        pass
    for name in FALLBACK_MODULES:
        if name not in names:
            names.append(name)
    return names


def ensure_repo(directory: Path, log=print) -> bool:
    """Make sure a repository covering the extension folder exists, adding one if possible."""
    try:
        for repo in bpy.context.preferences.extensions.repos:
            repo_dir = getattr(repo, "directory", "")
            if repo_dir and Path(repo_dir).resolve() == directory.resolve():
                return True
    except (AttributeError, TypeError, RuntimeError):
        return False

    add = getattr(bpy.ops.preferences, "extension_repo_add", None)
    if add is None:
        log("  no repository covers the extension folder and this Blender cannot add one")
        return False
    try:
        add(name="AutoToon Studio", module="autotoons", directory=str(directory), source="USER")
        log(f"  registered a repository for {directory}")
        return True
    except Exception as error:  # noqa: BLE001 - optional repair, reported only
        log(f"  could not register a repository for {directory}: {type(error).__name__}: {error}")
        return False


def _load_from_directory(directory: Path):
    """Import the extension straight from its folder when no repository is registered."""
    spec = importlib.util.spec_from_file_location(
        "mpfb",
        directory / "__init__.py",
        submodule_search_locations=[str(directory)],
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"could not build an import spec for {directory}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["mpfb"] = module
    spec.loader.exec_module(module)
    return module


def resolve(log=print) -> dict:
    """Find the module name that actually imports, trying repositories first."""
    if _ACTIVE.get("module"):
        return dict(_ACTIVE)

    for name in candidate_modules():
        try:
            importlib.import_module(name)
        except Exception as error:  # noqa: BLE001 - the next candidate may work
            log(f"  {name} did not import: {type(error).__name__}: {error}")
            continue
        _ACTIVE.update(module=name, mode="repository")
        log(f"  MPFB resolved as {name}")
        return dict(_ACTIVE)

    directory = installed_dir()
    if directory is not None:
        ensure_repo(directory.parent, log=log)
        log(f"  no repository exposes MPFB, loading {directory} directly")
        _load_from_directory(directory)
        _ACTIVE.update(module="mpfb", mode="direct")
        return dict(_ACTIVE)

    raise RuntimeError(
        "MPFB is not installed: no extension folder was found in "
        f"{[str(root) for root in assets.config_roots()]}"
    )


def enable(log=print) -> bool:
    """Activate MPFB, then confirm the import works."""
    for name in candidate_modules():
        try:
            bpy.ops.preferences.addon_enable(module=name)
            log(f"  addon_enable({name}) succeeded")
        except Exception as error:  # noqa: BLE001 - the next candidate may work
            log(f"  addon_enable({name}) failed: {type(error).__name__}: {error}")
            continue
        try:
            importlib.import_module(name)
            return True
        except Exception as error:  # noqa: BLE001 - try the next candidate
            log(f"  {name} still does not import: {type(error).__name__}: {error}")

    if installed_dir() is not None:
        return True
    return False


def module():
    return importlib.import_module(resolve()["module"])


def services():
    return importlib.import_module(f"{resolve()['module']}.services")


def status(log=print) -> dict:
    """Report installation, activation, import, version and asset availability."""
    directory = installed_dir()
    report = {
        "blender_version": bpy.app.version_string,
        "installed_on_disk": directory is not None,
        "installed_path": str(directory) if directory else "",
        "activated": False,
        "importable": False,
        "module": DEFAULT_MODULE,
        "import_mode": None,
        "version": None,
        "package": None,
        "human_service": False,
        "system_assets": False,
        "system_assets_modern": None,
        "asset_roots": [],
        "candidates": [],
        "error": None,
    }
    report["activated"] = enable(log)
    report["candidates"] = candidate_modules()

    try:
        resolved = resolve(log=log)
        report["module"] = resolved["module"]
        report["import_mode"] = resolved["mode"]

        mpfb = importlib.import_module(resolved["module"])
        report["importable"] = True
        report["version"] = ".".join(str(part) for part in (getattr(mpfb, "VERSION", ()) or ()))
        context = getattr(mpfb, "MPFB_CONTEXTUAL_INFORMATION", {}) or {}
        report["package"] = context.get("package") or context.get("module") or resolved["module"]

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
