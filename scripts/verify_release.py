"""Validate the public updater before promoting latest.json. Never executes installers."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import urllib.request

RAW = "https://raw.githubusercontent.com/danratoiu/ansy-conta-releases/main/"
LIMIT = 100 * 1024 * 1024

def validate(data):
    version = data.get("version")
    if not isinstance(version, str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)+", version):
        raise ValueError("Invalid version")
    name = f"ansy-conta-setup-{version}.exe"
    if data.get("url") != RAW + name:
        raise ValueError(f"Catalog URL must be exactly {RAW + name}")
    size = data.get("size")
    if type(size) is not int or not 0 < size <= LIMIT:
        raise ValueError("Installer size is invalid or exceeds GitHub's 100 MiB file limit")
    sha = data.get("sha256")
    if not isinstance(sha, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", sha):
        raise ValueError("Invalid SHA-256")
    return name, size, sha.lower()

def verify_stream(stream, size, sha, label):
    digest = hashlib.sha256()
    count = 0
    while True:
        chunk = stream.read(1024 * 1024)
        if not chunk:
            break
        count += len(chunk)
        if count > size:
            raise ValueError(f"{label}: exceeds declared byte count")
        digest.update(chunk)
    if count != size or digest.hexdigest() != sha:
        raise ValueError(f"{label}: byte count or SHA-256 mismatch (got {count} bytes)")

def verify_local(root, manifest):
    name, size, sha = validate(manifest)
    path = root / name
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"Missing regular file: {name}")
    with path.open("rb") as stream:
        verify_stream(stream, size, sha, name)

def verify_public(manifest):
    name, size, sha = validate(manifest)
    request = urllib.request.Request(RAW + name, headers={"Cache-Control": "no-cache", "Accept-Encoding": "identity", "User-Agent": "Ansy-Conta-release-check"})
    with urllib.request.urlopen(request, timeout=60) as response:
        if response.status != 200:
            raise ValueError(f"Public installer returned HTTP {response.status}")
        verify_stream(response, size, sha, "Public installer")

def check(root, current, previous=None):
    verify_local(root, current)
    if previous:
        name, size, sha = validate(previous)
        if current["version"] == previous["version"]:
            if validate(current) != (name, size, sha):
                raise ValueError("Published version is immutable; use a new version")
        else:
            # Keep the outgoing installer during promotion; cached catalogs still reference it.
            verify_local(root, previous)
    verify_public(current)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-ref")
    ns = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    current = json.loads((root / "latest.json").read_text(encoding="utf-8-sig"))
    previous = None
    if ns.base_ref:
        if not re.fullmatch(r"[0-9a-f]{40}", ns.base_ref):
            raise ValueError("Invalid base commit SHA")
        result = subprocess.run(["git", "show", f"{ns.base_ref}:latest.json"], cwd=root, check=True, capture_output=True)
        previous = json.loads(result.stdout.decode("utf-8-sig"))
    check(root, current, previous)
    print(f"OK: release {current['version']} has the exact public URL, size and SHA-256.")
    if current["size"] >= 95 * 1024 * 1024:
        print("::warning::Installer is approaching the GitHub 100 MiB file limit.")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Release verification failed: {exc}", file=sys.stderr)
        sys.exit(1)
