"""Pinned, licence-checked external assets used to build the character.

Every entry here was verified before being committed:

* MPFB 2.0.18 — human base mesh generator, published on the official Blender
  extension platform. Code: GPL-3.0-or-later. Generated assets: CC0-1.0.
* MakeHuman system assets (CC0 pack) — base mesh, rigs, targets and skins.
  Licence: CC0-1.0, so the generated character is ours to use commercially.

The archives are pinned by SHA-256 so a changed or tampered download is refused.
"""

from __future__ import annotations

import hashlib
import subprocess
import urllib.request
from pathlib import Path

MPFB = {
    "id": "mpfb",
    "version": "2.0.18",
    "url": (
        "https://extensions.blender.org/download/"
        "sha256:c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad/"
        "add-on-mpfb-v2.0.18.zip"
    ),
    "sha256": "c075b3e9b94b8e5556a5f03f4653602d02ea306de08126e8f55ed6dee28a2dad",
    "size": 45956992,
    "license_code": "GPL-3.0-or-later",
    "license_assets": "CC0-1.0",
    "source": "extensions.blender.org",
}

SYSTEM_ASSETS = {
    "id": "makehuman_system_assets",
    "url": (
        "https://files.makehumancommunity.org/asset_packs/"
        "makehuman_system_assets/makehuman_system_assets_cc0.zip"
    ),
    "sha256": "b542127a8e25547c7c29c19f2d1d2adb9a664c80396ecd694095dbc8028a0107",
    "size": 280737770,
    "license_assets": "CC0-1.0",
    "source": "files.makehumancommunity.org",
}

EXTENSION_MODULE = "bl_ext.user_default.mpfb"


def sha256_of(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(chunk_size), b""):
            digest.update(block)
    return digest.hexdigest()


def download(url: str, destination: Path, expected_sha256: str | None = None,
             expected_size: int | None = None, attempts: int = 3, log=print) -> Path:
    """Download a file and verify it against the pinned size and hash."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(url, timeout=180) as response, open(destination, "wb") as handle:
                total = int(response.headers.get("Content-Length") or 0)
                written = 0
                next_mark = 20
                while True:
                    block = response.read(1024 * 1024)
                    if not block:
                        break
                    handle.write(block)
                    written += len(block)
                    if total:
                        percent = written * 100 // total
                        if percent >= next_mark:
                            log(f"  {destination.name}: {percent}% of {total / 1e6:.0f} MB")
                            next_mark += 20
            if expected_size and destination.stat().st_size != expected_size:
                raise ValueError(
                    f"size mismatch for {destination.name}: "
                    f"{destination.stat().st_size} != {expected_size}"
                )
            if expected_sha256 and expected_sha256 != "PENDING_VERIFICATION":
                actual = sha256_of(destination)
                if actual != expected_sha256:
                    raise ValueError(f"checksum mismatch for {destination.name}: {actual}")
            return destination
        except Exception as exc:  # noqa: BLE001 - retried, then re-raised
            destination.unlink(missing_ok=True)
            if attempt == attempts:
                raise
            log(f"  attempt {attempt} failed ({exc}); retrying")
    raise RuntimeError("unreachable")


def extension_install_command(blender_bin: Path, archive: Path) -> list[str]:
    """Command that installs an extension zip into Blender's user repository."""
    return [str(blender_bin), "-b", "--command", "extension", "install-file", "-r", "user", str(archive)]


def install_extension(blender_bin: Path, archive: Path, log=print) -> None:
    result = subprocess.run(
        extension_install_command(blender_bin, archive), capture_output=True, text=True, timeout=900
    )
    if result.returncode != 0:
        tail = (result.stderr or result.stdout or "").strip()[-1200:]
        raise RuntimeError(f"MPFB extension install failed:\n{tail}")
    log(f"  MPFB extension installed from {archive.name}")


def verify_local_archive(path: Path, expected_sha256: str) -> bool:
    return Path(path).is_file() and sha256_of(path) == expected_sha256


def licence_report() -> dict:
    """Facts a reviewer can check without running anything."""
    return {
        "mpfb": {
            "version": MPFB["version"],
            "source": MPFB["source"],
            "code_license": MPFB["license_code"],
            "asset_license": MPFB["license_assets"],
            "pinned_sha256": MPFB["sha256"],
        },
        "system_assets": {
            "source": SYSTEM_ASSETS["source"],
            "asset_license": SYSTEM_ASSETS["license_assets"],
            "pinned_sha256": SYSTEM_ASSETS["sha256"],
            "size_bytes": SYSTEM_ASSETS["size"],
        },
        "notes": [
            "CC0 assets can be used and redistributed commercially without attribution.",
            "GPL-3.0-or-later applies to MPFB's code only; it is installed at runtime, not vendored.",
            "No copyrighted character models are downloaded or referenced.",
            "No paid service, API key or account is required.",
        ],
    }
