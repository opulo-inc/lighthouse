# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Application-specific paths for data, configuration, state, cache, and runtime.

References:
- https://specifications.freedesktop.org/basedir-spec/latest/
- https://github.com/tox-dev/platformdirs
"""

import os
from pathlib import Path

from glimmer.__about__ import NAME

_HOME: Path = Path.home()
_XDG_DATA_HOME: Path = Path(os.environ.get("XDG_DATA_HOME", _HOME / ".local" / "share")).absolute()
_XDG_CONFIG_HOME: Path = Path(os.environ.get("XDG_CONFIG_HOME", _HOME / ".config")).absolute()
_XDG_STATE_HOME: Path = Path(os.environ.get("XDG_STATE_HOME", _HOME / ".local" / "state")).absolute()
_XDG_CACHE_HOME: Path = Path(os.environ.get("_XDG_CACHE_HOME", _HOME / ".cache")).absolute()
# NOTE: We don't fallback to /var/run if XDG_RUNTIME_DIR is not set, as it is rarely writeable by non-root users. This
# is similar to the behavior of `GLib`: https://docs.gtk.org/glib/func.get_user_runtime_dir.html
_XDG_RUNTIME_DIR: Path = Path(os.environ.get("XDG_RUNTIME_DIR", _XDG_CACHE_HOME)).absolute()

_APP_DATA: Path = _XDG_DATA_HOME / NAME
_APP_CONFIG: Path = _XDG_CONFIG_HOME / NAME
_APP_STATE: Path = _XDG_STATE_HOME / NAME
_APP_CACHE: Path = _XDG_CACHE_HOME / NAME
_APP_RUNTIME: Path = _XDG_RUNTIME_DIR / NAME


def _ensure_exists(path: Path) -> Path:
    if not path.exists():
        path.mkdir(parents=True, exist_ok=True)
    return path


def readonly_data() -> Path:
    """Application-specific read-only data directory. This is for data that is not expected to change."""
    return _ensure_exists(_APP_DATA)


def config() -> Path:
    """Application-specific configuration directory."""
    return _ensure_exists(_APP_CONFIG)


def state() -> Path:
    """Application-specific read-write state directory. This is for data that persists across runs, including logs,
    history, recently opened files, etc."""
    return _ensure_exists(_APP_STATE)


def cache() -> Path:
    """Application-specific non-essential data files directory."""
    return _ensure_exists(_APP_CACHE)


def runtime() -> Path:
    """Application-specific runtime directory. This is for sockets, named pipes, etc."""
    return _ensure_exists(_APP_RUNTIME)
