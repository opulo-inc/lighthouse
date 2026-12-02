#!/usr/bin/env python3

# NOTE: Do not rely on third-party packages from this file, since it's invoked by the deployment script.

import argparse
import datetime
import json
import os
import platform
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import override


@dataclass
class BuildInfo:
    revision: str | None = None
    date: str | None = None
    machine: str | None = None

    @override
    def __str__(self) -> str:
        return "-".join(v or "unknown" for v in (self.revision, self.date, self.machine))


def get_build_info() -> BuildInfo:
    """Gets the build info, preferring static info if available, falling back to repo info."""
    if static_info := get_static_build_info():
        return static_info
    if repo_info := get_repo_build_info():
        return repo_info
    return BuildInfo()


def get_static_build_info() -> BuildInfo | None:
    """Gets build info from an existing `build_info.json` in the monorepo root.

    This file is generated and put in place by the deployer. See `deployment/deployer/build.sh`.
    """
    if (root := _monorepo_root()) is None:
        return None

    build_info_path = root / "build_info.json"
    if not build_info_path.exists():
        return None

    try:
        data = json.loads(build_info_path.read_text())
    except (json.JSONDecodeError, OSError) as _:
        return None
    else:
        return BuildInfo(
            revision=data.get("revision"),
            date=data.get("date"),
            machine=data.get("machine"),
        )


def get_repo_build_info() -> BuildInfo:
    """Plucks build info from a full checkout of the repository.

    Note that this generally will not work on shallow clones or on deployed installations.
    """
    try:
        revision = subprocess.run(
            [
                "git",
                "describe",
                "--all",
                "--tags",
                "--long",
                "--always",
                "--dirty",
                "--broken",
            ],
            capture_output=True,
            check=True,
            text=True,
        ).stdout.strip()
    except subprocess.CalledProcessError:
        revision = None

    date = datetime.datetime.now(datetime.UTC).isoformat()
    machine = platform.node()

    return BuildInfo(
        revision=revision,
        date=date,
        machine=machine,
    )


def _monorepo_root() -> Path | None:
    if root := os.environ.get("GLIMMER_MONOREPO_ROOT"):
        return Path(root)
    try:
        from glimmer import __about__  # noqa: PLC0415
    except ImportError:
        return None
    else:
        return __about__.MONOREPO_ROOT


def main() -> None:
    parser = argparse.ArgumentParser(description="Get build info")
    parser.add_argument("--source", choices=["auto", "static", "repo"], help="Source of build info", default="auto")
    args = parser.parse_args()

    match args.source:
        case "static":
            info = get_static_build_info()
        case "repo":
            info = get_repo_build_info()
        case "auto" | _:
            info = get_build_info()

    print(json.dumps(asdict(info) if info else None, indent=2))


if __name__ == "__main__":
    main()
