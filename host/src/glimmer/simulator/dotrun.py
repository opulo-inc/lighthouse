# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Utilities for creating and reading the glimmer-simulator.run file.

This allows the host (and other tools) to automatically detect when the simulator is running and connect to it.
"""

import atexit
import json
import os
from pathlib import Path

_discovery_file = Path("/tmp/glimmer-simulator.run")


def set_running_instance(tty):
    _discovery_file.write_text(json.dumps(dict(pid=os.getpid(), tty=tty)))
    atexit.register(clear_running_instance)


def clear_running_instance():
    _discovery_file.unlink()


def get_running_instance():
    if not _discovery_file.exists():
        return None

    data = json.loads(_discovery_file.read_text())

    # Check if the process is alive using kill with signal 0 - this will do
    # error checking but not actually send any signal. See man kill(2)
    try:
        os.kill(data["pid"], 0)
    except PermissionError:
        pass
    except (ProcessLookupError, OSError):
        return None

    return data["tty"]
