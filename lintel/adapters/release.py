#!/usr/bin/env python3
"""Installed-version metadata and GitHub Release lookup."""

import hashlib
import json
import os
import platform
import subprocess
import sys
import tempfile
import tomllib
from importlib.metadata import PackageNotFoundError, distribution
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from lintel.core import build_info


RELEASES_URL = "https://api.github.com/repos/DustinEwan/lintel/releases/latest"
# `lintel` on PyPI belongs to an unrelated project; never use it here.
DISTRIBUTION_NAMES = ("lintel-architecture",)


def embedded_build_info():
    """Return build-time metadata available to frozen binaries."""
    return {
        "build_version": build_info.VERSION,
        "build_channel": build_info.CHANNEL,
        "commit": build_info.COMMIT,
        "contract_revision": build_info.CONTRACT_REVISION,
        "config_sha256": build_info.CONFIG_SHA256,
        "rule_catalog_sha256": build_info.RULE_CATALOG_SHA256,
        "checker_artifact_sha256": build_info.CHECKER_ARTIFACT_SHA256,
        "baseline_sha256": build_info.BASELINE_SHA256,
    }

class ReleaseError(RuntimeError):
    """Raised when a release advisory cannot be produced."""


def installed_version(root):
    """Read the installed version, falling back to a source checkout."""
    if build_info.VERSION:
        return build_info.VERSION
    for name in DISTRIBUTION_NAMES:
        try:
            return distribution(name).version
        except PackageNotFoundError:
            continue

    pyproject = os.path.join(root, "pyproject.toml")
    if os.path.isfile(pyproject):
        with open(pyproject, "rb") as handle:
            data = tomllib.load(handle)
        return data.get("project", {}).get("version") or "unknown"
    return "unknown"


def install_info(root):
    """Describe how the running CLI was installed."""
    version = installed_version(root)
    if build_info.CHANNEL == "binary":
        return {"version": version, "channel": "binary", "source": None}
    package_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    root_path = os.path.realpath(root)
    has_source_manifest = os.path.isfile(os.path.join(root_path, "pyproject.toml"))
    if has_source_manifest and (
        package_path == root_path or package_path.startswith(root_path + os.sep)
    ):
        return {"version": version, "channel": "editable", "source": root_path}
    for name in DISTRIBUTION_NAMES:
        try:
            metadata = distribution(name)
        except PackageNotFoundError:
            continue
        raw = metadata.read_text("direct_url.json")
        if not raw:
            continue
        details = json.loads(raw)
        if details.get("dir_info", {}).get("editable"):
            return {
                "version": version,
                "channel": "editable",
                "source": details.get("url", ""),
            }
    return {"version": version, "channel": "package", "source": None}


def latest_release(timeout=3.0):
    """Fetch the latest published GitHub Release."""
    request = Request(
        RELEASES_URL,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "lintel-version-check",
        },
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            payload = json.load(response)
    except HTTPError as error:
        if error.code == 404:
            raise ReleaseError("no published release") from error
        raise ReleaseError(f"GitHub returned HTTP {error.code}") from error
    except (URLError, TimeoutError) as error:
        raise ReleaseError(f"could not reach GitHub: {error}") from error

    tag = payload.get("tag_name")
    if not tag:
        raise ReleaseError("latest release has no tag")
    return {
        "version": tag.lstrip("v"),
        "url": payload.get("html_url"),
        "published_at": payload.get("published_at"),
        "assets": {
            asset.get("name"): asset.get("browser_download_url")
            for asset in payload.get("assets", [])
            if asset.get("name") and asset.get("browser_download_url")
        },

    }


def binary_asset_name():
    """Return the release asset for the current POSIX host."""
    systems = {"Linux": "linux", "Darwin": "macos"}
    machines = {
        "x86_64": "x86_64",
        "amd64": "x86_64",
        "arm64": "aarch64",
        "aarch64": "aarch64",
    }
    system = systems.get(platform.system())
    machine = machines.get(platform.machine().lower())
    if not system or not machine:
        raise ReleaseError("automatic binary updates support Linux and macOS x86_64/aarch64")
    return f"lintel-{system}-{machine}"


def update_binary(latest, executable):
    """Replace a running POSIX binary with the verified latest release."""
    asset = binary_asset_name()
    urls = latest.get("assets", {})
    asset_url = urls.get(asset)
    sums_url = urls.get("SHA256SUMS")
    if not asset_url or not sums_url:
        raise ReleaseError(f"release is missing {asset} or SHA256SUMS")
    target_dir = os.path.dirname(os.path.abspath(executable))
    with tempfile.TemporaryDirectory(dir=target_dir) as directory:

        asset_path = os.path.join(directory, asset)
        sums_path = os.path.join(directory, "SHA256SUMS")
        for url, path in ((asset_url, asset_path), (sums_url, sums_path)):
            try:
                with urlopen(url, timeout=10) as response, open(path, "wb") as handle:
                    handle.write(response.read())
            except (HTTPError, URLError, TimeoutError) as error:
                raise ReleaseError(f"could not download update: {error}") from error
        expected = ""
        with open(sums_path, encoding="utf-8") as handle:
            for line in handle:
                digest, _, name = line.strip().partition("  ")
                if name == asset:
                    expected = digest
                    break
        if not expected:
            raise ReleaseError(f"SHA256SUMS has no entry for {asset}")
        with open(asset_path, "rb") as handle:
            actual = hashlib.sha256(handle.read()).hexdigest()
        if actual != expected:
            raise ReleaseError("update checksum mismatch")
        try:
            os.replace(asset_path, executable)
        except OSError as error:
            raise ReleaseError(f"could not replace executable: {error}") from error



def upgrade_package():
    """Upgrade the canonical distribution in the active environment."""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--upgrade", DISTRIBUTION_NAMES[0]],
            check=False,
        )
    except OSError as error:
        raise ReleaseError(f"could not run pip: {error}") from error
    if result.returncode != 0:
        raise ReleaseError("pip upgrade failed")


def windows_update_instructions(latest):
    """Return manual replacement steps for the running Windows binary."""
    urls = latest.get("assets", {})
    asset_url = urls.get("lintel-windows-x86_64.exe")
    sums_url = urls.get("SHA256SUMS")
    if not asset_url or not sums_url:
        raise ReleaseError("release is missing the Windows asset or SHA256SUMS")
    return (
        "Close lintel, then run in PowerShell:\n"
        f"  Invoke-WebRequest -Uri {asset_url} -OutFile lintel.exe\n"
        f"  Invoke-WebRequest -Uri {sums_url} -OutFile SHA256SUMS\n"
        "  (Get-FileHash lintel.exe -Algorithm SHA256).Hash.ToLowerInvariant()\n"
        "Replace lintel.exe only when the hash matches SHA256SUMS."
    )

