# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Utilities for creating and reading the glimmer-simulator.run file.

This allows the host (and other tools) to automatically detect when the simulator is running and connect to it.
"""

import atexit
import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

from glimmer.common.app_paths import AppPaths

_discovery_file = (
    AppPaths.create_default(
        app_name="glimmer",
        app_version="simulator",
    ).runtime
    / "simulator.run"
)


# TODO: This should probably be a pydantic datamodel instead.
@dataclass
class RunningInstance:
    pid: int
    port: str
    top_camera_url: str
    bottom_camera_url: str
    overview_camera_url: str
    boardview_camera_url: str


def set_running_instance(instance: RunningInstance) -> Path:
    _discovery_file.write_text(json.dumps(asdict(instance), indent=2))
    atexit.register(clear_running_instance)
    return _discovery_file


def clear_running_instance():
    _discovery_file.unlink()


def get_running_instance() -> RunningInstance | None:
    if not _discovery_file.exists():
        return None

    data = json.loads(_discovery_file.read_text())

    instance = RunningInstance(
        pid=data["pid"],
        port=data["port"],
        top_camera_url=data["top_camera_url"],
        bottom_camera_url=data["bottom_camera_url"],
        overview_camera_url=data["overview_camera_url"],
        boardview_camera_url=data["boardview_camera_url"],
    )

    # Check if the process is alive using kill with signal 0 - this will do
    # error checking but not actually send any signal. See man kill(2)
    try:
        os.kill(data["pid"], 0)
    except PermissionError:
        pass
    except ProcessLookupError, OSError:
        return None

    return instance
