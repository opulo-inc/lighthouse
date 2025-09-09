# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol, override

from loglady import Logger

from glimmer.common import app_paths, logging

from .job_config import JobConfig

# TODO: Add saving


class IConfigRepository(Protocol):
    def get(self) -> JobConfig: ...
    def load(self) -> JobConfig: ...


@dataclass
class ConfigRepository(IConfigRepository):
    config_path: Path = field(default_factory=lambda: app_paths.config() / "dogfood")

    _config: JobConfig | None = None
    _log: Logger = field(init=False, repr=False, default_factory=lambda: logging.bind(prefix="repository"))

    @override
    def get(self) -> JobConfig:
        if self._config is None:
            msg = "job config has not be loaded or set"
            raise LookupError(msg)
        return self._config

    @override
    def load(self):
        path = self.config_path / "job.toml"

        self._log.info(f"loading job config from {path}")

        if not path.exists():
            msg = f"configuration file not found at {path}"
            self._log.error(msg)
            raise FileNotFoundError(msg)

        with path.open("rb") as fp:
            tomldata = tomllib.load(fp)

        config = JobConfig.create_from_tomldata(tomldata)

        self._log.success(f"loaded job config from {path}")

        self._config = config
        return self._config
