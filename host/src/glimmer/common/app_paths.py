# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Application-specific paths for data, configuration, state, cache, and runtime.

References:
- https://specifications.freedesktop.org/basedir-spec/latest/
- https://github.com/tox-dev/platformdirs
"""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Final


@dataclass(frozen=True, slots=True, kw_only=True)
class AppPaths:
    app_name: Final[str]
    app_version: Final[str | None]
    readonly_data: Final[Path]
    config: Final[Path]
    state: Final[Path]
    cache: Final[Path]
    runtime: Final[Path]

    @classmethod
    def create_default(cls, app_name: str, app_version: str | None = None) -> AppPaths:
        home = Path.home()

        data_root = Path(os.environ.get("XDG_DATA_HOME", home / ".local" / "share"))
        config_root = Path(os.environ.get("XDG_CONFIG_HOME", home / ".config"))
        state_root = Path(os.environ.get("XDG_STATE_HOME", home / ".local" / "state"))
        cache_root = Path(os.environ.get("XDG_CACHE_HOME", home / ".cache"))
        # NOTE: We don't fallback to /var/run if XDG_RUNTIME_DIR is not set, as it is rarely writeable by non-root users. This
        # is similar to the behavior of `GLib`: https://docs.gtk.org/glib/func.get_user_runtime_dir.html
        runtime_root = Path(os.environ.get("XDG_RUNTIME_DIR", cache_root))

        app_stem = Path(app_name)
        if app_version is not None:
            app_stem = app_stem / app_version

        return cls(
            app_name=app_name,
            app_version=app_version,
            readonly_data=_ensure_exists(data_root / app_stem),
            config=_ensure_exists(config_root / app_stem),
            state=_ensure_exists(state_root / app_stem),
            cache=_ensure_exists(cache_root / app_stem),
            runtime=_ensure_exists(runtime_root / app_stem),
        )

    @classmethod
    def create_with_home(cls, home: Path, app_name: str, app_version: str | None = None) -> AppPaths:
        app_stem = Path(app_name)
        if app_version is not None:
            app_stem = app_stem / app_version

        return cls(
            app_name=app_name,
            app_version=app_version,
            readonly_data=_ensure_exists(home / ".local" / "share" / app_stem),
            config=_ensure_exists(home / ".config" / app_stem),
            state=_ensure_exists(home / ".local" / "state" / app_stem),
            cache=_ensure_exists(home / ".cache" / app_stem),
            runtime=_ensure_exists(home / ".cache" / app_stem),
        )


def _ensure_exists(path: Path) -> Path:
    path = path.resolve()
    if not path.exists():
        path.mkdir(parents=True, exist_ok=True)
    return path
