"""Pinned, licence-checked external assets, with reliable multi-source downloads.

Every archive is pinned by SHA-256 and byte size, so a changed or tampered download is
refused. Each asset lists several legitimate sources serving the same pinned bytes; a
source is only accepted after its hash matches.

Why the sources are listed explicitly: extensions.blender.org answers `403 Forbidden` to
the default `Python-urllib/*` user agent, which is what broke the first Colab run. Every
request here sends a real user agent and a Referer, and if the download endpoint still
fails the direct media URL is tried next.
"""

from __future__ import annotations

import hashlib
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/120.0 Safari/537.36 AutoToonStudio/2.1"
)
REQUEST_TIMEOUT = 120
CHUNK = 1024 * 1024

MPFB = {
    "id": "mpfb",
    "version": "2.0.18",
    "filename": "add-on-mpfb-v2.0.18.zip",
    "sha256": "c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad",
    "size": 45956992,
    "license_code": "GPL-3.0-or-later",
    "license_assets": "CC0-1.0",
    "sources": [
        {
            "name": "extensions.blender.org (official download endpoint)",
            "url": (
                "https://extensions.blender.org/download/"
                "sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/"
                "add-on-mpfb-v2.0.18.zip"
            ),
        },
        {
            "name": "extensions.blender.org (official media CDN)",
            "url": (
                "https://extensions.blender.org/media/files/c0/"
                "c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad.zip"
                "?filename=add-on-mpfb-v2.0.18.zip"
            ),
        },
    ],
    "manual_page": "https://extensions.blender.org/add-ons/mpfb/",
    "manual_hint": (
        "Open the MPFB page, click Download, and upload the add-on-mpfb-v2.0.18.zip it saves."
    ),
}

SYSTEM_ASSETS = {
    "id": "makehuman_system_assets",
    "filename": "makehuman_system_assets_cc0.zip",
    "sha256": "b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107",
    "size": 280737770,
    "license_assets": "CC0-1.0",
    "sources": [
        {
            "name": "files.makehumancommunity.org (official)",
            "url": (
                "https://files.makehumancommunity.org/asset_packs/"
                "makehuman_system_assets/makehuman_system_assets_cc0.zip"
            ),
        },
        {
            "name": "files2.makehumancommunity.org (official mirror)",
            "url": (
                "https://files2.makehumancommunity.org/asset_packs/"
                "makehuman_system_assets/makehuman_system_assets_cc0.zip"
            ),
        },
    ],
    "manual_page": "https://static.makehumancommunity.org/mpfb.html",
    "manual_hint": (
        "Download the system assets pack (CC0) from the MPFB downloads page and upload the zip."
    ),
}

EXTENSION_MODULE = "bl_ext.user_default.mpfb"
DRIVE_CACHE = Path("/content/drive/MyDrive/AutoToonStudio/assets")


class AssetError(RuntimeError):
    """Raised when an asset cannot be obtained or verified."""


def sha256_of(path: Path, chunk_size: int = CHUNK) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(chunk_size), b""):
            digest.update(block)
    return digest.hexdigest()


def verify_local_archive(path: Path, expected_sha256: str, expected_size: int | None = None) -> bool:
    if not path.is_file():
        return False
    if expected_size is not None and path.stat().st_size != expected_size:
        return False
    return sha256_of(path) == expected_sha256


def _request(url: str, referer: str = "https://extensions.blender.org/") -> urllib.request.Request:
    return urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "*/*",
            "Referer": referer,
        },
    )


def _download_once(url: str, destination: Path, log=print) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(destination.suffix + ".part")
    with urllib.request.urlopen(_request(url), timeout=REQUEST_TIMEOUT) as response:
        total = int(response.headers.get("Content-Length") or 0)
        written = 0
        with open(partial, "wb") as handle:
            while True:
                block = response.read(CHUNK)
                if not block:
                    break
                handle.write(block)
                written += len(block)
                if total and written % (16 * CHUNK) < CHUNK:
                    log(f"    {written / 1e6:.0f} / {total / 1e6:.0f} MB")
    if destination.exists():
        destination.unlink()
    partial.replace(destination)
    return destination


def download_asset(asset: dict, destination: Path, log=print) -> dict:
    """Try every pinned source in order and return the one that verified."""
    attempts = []
    for source in asset["sources"]:
        log(f"  source: {source['name']}")
        try:
            _download_once(source["url"], destination, log=log)
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError) as error:
            attempts.append(f"{source['name']}: {error}")
            log(f"    failed: {error}")
            continue
        if verify_local_archive(destination, asset["sha256"], asset["size"]):
            log(f"    verified {asset['id']} from {source['name']}")
            return {"source": source["name"], "url": source["url"], "path": destination}
        attempts.append(f"{source['name']}: checksum mismatch")
        log("    checksum mismatch, discarding")
        destination.unlink(missing_ok=True)

    detail = "\n  ".join(attempts)
    raise AssetError(
        f"could not download {asset['id']} from any pinned source:\n  {detail}\n"
        f"  Download it manually from {asset['manual_page']} and upload it when prompted, "
        f"or put it in the Drive cache at {DRIVE_CACHE / asset['filename']}."
    )


def drive_cache_available() -> bool:
    return Path("/content/drive/MyDrive").is_dir()


def cache_store(asset: dict, path: Path, log=print) -> bool:
    if not drive_cache_available():
        return False
    try:
        DRIVE_CACHE.mkdir(parents=True, exist_ok=True)
        target = DRIVE_CACHE / asset["filename"]
        shutil.copy2(path, target)
        log(f"  cached {asset['id']} to Drive: {target}")
        return True
    except OSError as error:
        log(f"  Drive cache write skipped: {error}")
        return False


def cache_restore(asset: dict, destination: Path, log=print) -> bool:
    cached = DRIVE_CACHE / asset["filename"]
    if not cached.is_file():
        return False
    if not verify_local_archive(cached, asset["sha256"], asset["size"]):
        log(f"  Drive copy of {asset['id']} failed verification, ignoring it")
        return False
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(cached, destination)
    log(f"  restored {asset['id']} from the Drive cache")
    return True


def manual_upload(asset: dict, destination: Path, log=print) -> dict:
    """Ask the user to upload the archive in Colab, then verify it like any other source."""
    try:
        from google.colab import files  # noqa: PLC0415 - Colab only
    except ImportError as error:
        raise AssetError(
            f"manual upload needs Colab; download {asset['filename']} from "
            f"{asset['manual_page']} and place it at {destination}"
        ) from error

    log(f"  upload {asset['filename']} - {asset['manual_hint']}")
    uploaded = files.upload()
    if not uploaded:
        raise AssetError(f"no file was uploaded for {asset['id']}")

    name, payload = next(iter(uploaded.items()))
    candidate = Path(name)
    if not candidate.is_file():
        candidate.write_bytes(payload)
    if not verify_local_archive(candidate, asset["sha256"], asset["size"]):
        candidate.unlink(missing_ok=True)
        raise AssetError(
            f"the uploaded file {name} does not match the pinned SHA-256 for {asset['id']}. "
            f"Download it again from {asset['manual_page']}."
        )
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(candidate), destination)
    log(f"  uploaded archive verified and stored at {destination}")
    return {"source": "manual upload", "url": str(candidate), "path": destination}


def ensure_asset(asset: dict, destination: Path, allow_upload: bool = True, log=print) -> dict:
    """Get a verified archive: local file, Drive cache, pinned sources, then manual upload."""
    if verify_local_archive(destination, asset["sha256"], asset["size"]):
        log(f"  {asset['id']} already present and verified")
        return {"source": "local file", "url": str(destination), "path": destination}

    if cache_restore(asset, destination, log=log):
        return {"source": "Drive cache", "url": str(destination), "path": destination}

    try:
        result = download_asset(asset, destination, log=log)
    except AssetError:
        if not allow_upload:
            raise
        log("  automatic download failed, asking for a manual upload")
        result = manual_upload(asset, destination, log=log)

    cache_store(asset, destination, log=log)
    return result


def install_extension(blender: Path, archive: Path, log=print) -> dict:
    """Install the extension zip into Blender's user repository."""
    if not blender.is_file():
        raise AssetError(f"no Blender binary at {blender}")
    command = [str(blender), "-b", "--command", "extension", "install-file",
               "-r", "user", str(archive)]
    result = subprocess.run(command, capture_output=True, text=True, timeout=600)
    if result.returncode != 0:
        raise AssetError(
            "Blender refused the extension install:\n"
            f"  command: {' '.join(command)}\n"
            f"  {(result.stderr or result.stdout).strip()[-800:]}"
        )
    log("  extension installed into the user repository")
    return {"returncode": result.returncode, "output": result.stdout.strip()[-400:]}


def extension_roots() -> list[Path]:
    return [path for path in (Path.home() / ".config" / "blender",) if path.is_dir()]


def installed_extension_dir() -> Path | None:
    """Locate the installed MPFB extension on disk, whatever Blender version created it."""
    for config in extension_roots():
        for manifest in config.glob("*/extensions/*/mpfb/blender_manifest.toml"):
            return manifest.parent
    return None


def licence_report() -> dict:
    return {
        "mpfb_version": MPFB["version"],
        "mpfb_code_license": MPFB["license_code"],
        "mpfb_assets_license": MPFB["license_assets"],
        "mpfb_sources": [source["name"] for source in MPFB["sources"]],
        "makehuman_assets_license": SYSTEM_ASSETS["license_assets"],
        "makehuman_sources": [source["name"] for source in SYSTEM_ASSETS["sources"]],
        "notes": "CC0 assets may be used commercially without attribution; no paid service involved",
    }
