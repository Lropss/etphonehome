"""Install Deck Link releases into a versioned per-user directory."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import tempfile
import urllib.request
import zipfile

VERSION = Path(__file__).with_name("VERSION").read_text().strip()
REPO = "Lropss/etphonehome"
API = f"https://api.github.com/repos/{REPO}/releases?per_page=50"
ROOT = Path.home() / ".local/share/deck-link"
FILES = ("deck-link.py", "askpass", "updater.py", "VERSION")


def version_key(version):
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:-(alpha|beta|rc)\.(\d+))?", version)
    if not match:
        return ()
    major, minor, patch, stage, iteration = match.groups()
    order = {"alpha": 0, "beta": 1, "rc": 2, None: 3}
    return (int(major), int(minor), int(patch), order[stage], int(iteration or 0))


def fetch(url, limit):
    request = urllib.request.Request(url, headers={"User-Agent": "Deck-Link/" + VERSION})
    with urllib.request.urlopen(request, timeout=4) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Update exceeds size limit")
    return data


def select_release(releases):
    candidates = []
    for release in releases:
        tag = release.get("tag_name", "")
        if release.get("draft") or not tag.startswith("deck-link-v"):
            continue
        version = tag.removeprefix("deck-link-v")
        key = version_key(version)
        if key <= version_key(VERSION):
            continue
        name = f"Deck-Link-{version}-SteamOS.zip"
        url = f"https://github.com/{REPO}/releases/download/{tag}/{name}"
        for asset in release.get("assets", []):
            digest = asset.get("digest") or ""
            if asset.get("browser_download_url") == url and re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
                candidates.append((key, version, url, digest[7:]))
    return max(candidates, default=None)


def activate(root, folder):
    with tempfile.TemporaryDirectory(dir=root) as temporary:
        link = Path(temporary) / "link"
        link.symlink_to(folder, target_is_directory=True)
        os.replace(link, root / "current")


def update():
    entry = select_release(json.loads(fetch(API, 2_000_000)))
    if not entry:
        return False
    _, version, url, digest = entry
    data = fetch(url, 4_000_000)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("SHA-256 verification failed")
    versions = ROOT / "versions"
    versions.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=versions) as scratch:
        stage = Path(scratch) / "app"
        stage.mkdir()
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for name in FILES:
                if archive.namelist().count(name) != 1 or archive.getinfo(name).file_size > 512_000:
                    raise ValueError("Incomplete release archive")
                target = stage / name
                target.write_bytes(archive.read(name))
                target.chmod(0o755 if name in ("deck-link.py", "askpass") else 0o644)
        if (stage / "VERSION").read_text().strip() != version:
            raise ValueError("Archive version differs from release tag")
        destination = versions / version
        if destination.exists():
            if any((destination / name).read_bytes() != (stage / name).read_bytes() for name in FILES):
                raise ValueError("Existing release directory differs from verified download")
        else:
            stage.rename(destination)
        activate(ROOT, destination)
    return True
