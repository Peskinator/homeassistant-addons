#!/usr/bin/env python3
"""Advertise a stable Rewindarr release only after its images are public."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "rewindarr" / "config.yaml"
CHANGELOG = ROOT / "rewindarr" / "CHANGELOG.md"
VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)")
AGENT = "peskinator-ha-rewindarr-updater"
ACCEPT = "application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json"


def fetch_json(url: str, headers: dict[str, str] | None = None) -> dict:
    request = Request(url, headers={"User-Agent": AGENT, **(headers or {})})
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def semver(version: str) -> tuple[int, int, int]:
    match = VERSION.fullmatch(version)
    if not match:
        raise ValueError(f"Not a stable version: {version!r}")
    return tuple(map(int, match.groups()))


def latest_release() -> str:
    headers = {"Accept": "application/vnd.github+json"}
    if token := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    release = fetch_json("https://api.github.com/repos/RaunoT/rewindarr/releases/latest", headers)
    if release.get("draft") or release.get("prerelease"):
        raise ValueError("Latest release is not stable")
    tag = release["tag_name"]
    version = tag.removeprefix("v")
    semver(version)
    return version


def verify_image(version: str) -> None:
    token = fetch_json("https://ghcr.io/token?scope=repository:raunot/rewindarr:pull")["token"]
    index = fetch_json(f"https://ghcr.io/v2/raunot/rewindarr/manifests/{version}",
                       {"Authorization": f"Bearer {token}", "Accept": ACCEPT})
    platforms = {(m.get("platform", {}).get("os"), m.get("platform", {}).get("architecture"))
                 for m in index.get("manifests", [])}
    missing = {("linux", "amd64"), ("linux", "arm64")} - platforms
    if missing:
        raise RuntimeError(f"Official {version} image lacks required platforms: {sorted(missing)}")


def main() -> int:
    source = CONFIG.read_text(encoding="utf-8")
    match = re.search(r'^version: "([^"]+)"$', source, re.MULTILINE)
    if not match:
        raise RuntimeError("Missing Rewindarr app version")
    current = match.group(1)
    upstream = latest_release()
    if semver(upstream) <= semver(current):
        print(f"Rewindarr already current: {current}")
        return 0
    verify_image(upstream)
    header = "# Changelog\n\n"
    changelog = CHANGELOG.read_text(encoding="utf-8")
    if not changelog.startswith(header):
        raise RuntimeError("Unexpected changelog header")
    updated = source[:match.start(1)] + upstream + source[match.end(1):]
    entry = f"## {upstream}\n\n- Update to the verified official stable Rewindarr image.\n\n"
    CONFIG.write_text(updated, encoding="utf-8", newline="\n")
    CHANGELOG.write_text(header + entry + changelog[len(header):], encoding="utf-8", newline="\n")
    print(f"Updated Rewindarr from {current} to {upstream}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(1)
