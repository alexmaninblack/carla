#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 EPAM Systems, Inc.
# SPDX-License-Identifier: MIT
"""Import the verified November 27 inventory tags into the three local owners."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys


DIRECTORY = Path(__file__).resolve().parent
OWNERS = {
    "carla": DIRECTORY.parents[1],
    "sdv-carplay": Path("/Volumes/SDV-Lab/sdv-carplay"),
    "aos-vehicle-platform": Path("/Volumes/SDV-Dev/sdv/workspace/aos-vehicle-platform"),
}
BUNDLES = (
    ("carla", "pi-jetson-inventory-20261127.bundle",
     "fa352a5c9e935d2c8d958d89cf7366d5b8ee6b578006d208e14ef28da26b82e7"),
    ("carla", "reproducibility/carla-rtsp-source.bundle",
     "db30a93aa4fee578823e7c4c99a685254de866863b96229d5658bcf1f804d9eb"),
    ("sdv-carplay", "reproducibility/sdv-carplay-jetson-source.bundle",
     "69349ff95780fb05c4bc1aade234eca2eed18631b12fd05baf3e291f193c9228"),
    ("aos-vehicle-platform", "reproducibility/aos-vehicle-platform-jetson-source.bundle",
     "4a2ee2796ac07dfb288f71f3c2a3a3d15d1d8fe262cd3e509a324f5bc652c248"),
)


def git(repo, *args):
    cmd = ["git", "--no-optional-locks", "-C", str(repo), *map(str, args)]
    return subprocess.run(cmd, check=True, text=True, capture_output=True).stdout.strip()


def current_tag(repo, ref):
    # for-each-ref also matches nested names. Use the exact ref.
    rows = git(repo, "for-each-ref", "--format=%(refname) %(objectname)", ref)
    return dict(row.split() for row in rows.splitlines()).get(ref)


def import_tags(owners):
    plan = []
    for owner, filename, digest in BUNDLES:
        repo, bundle = owners[owner], DIRECTORY / filename
        if sha256(bundle.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Bundle checksum mismatch: {filename}")
        git(repo, "bundle", "verify", bundle)
        tags = {}
        for row in git(repo, "bundle", "list-heads", bundle).splitlines():
            oid, ref = row.split()
            if not ref.startswith("refs/tags/"):
                raise ValueError(f"Unexpected ref in {filename}: {ref}")
            if current_tag(repo, ref) not in (None, oid):
                raise ValueError(f"Existing tag points elsewhere: {owner} {ref}")
            tags[ref] = oid
        plan.append((owner, repo, bundle, tags))

    for owner, repo, bundle, tags in plan:
        missing = [ref for ref in tags if current_tag(repo, ref) is None]
        if missing:
            git(repo, "fetch", "--atomic", "--no-tags", "--no-recurse-submodules",
                "--no-write-fetch-head", "--no-auto-maintenance", bundle,
                *(ref + ":" + ref for ref in missing))
        for ref, oid in tags.items():
            if current_tag(repo, ref) != oid:
                raise ValueError(f"Tag did not verify: {owner} {ref}")
            print(f"{owner}: {ref.removeprefix('refs/tags/')} verified")


if __name__ == "__main__":
    try:
        import_tags(OWNERS)
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.stderr.strip() or str(exc))
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
