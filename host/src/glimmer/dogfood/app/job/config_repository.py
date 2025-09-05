# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import tomllib
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol, override

from loglady import Logger

from glimmer.common import app_paths, logging
from glimmer.dogfood.app.job.config import Config

from .feeders_config import FeedersConfig
from .job_config import JobConfig

# TODO: Add saving


class IConfigRepository(Protocol):
    def load(self) -> Config: ...
    def get(self) -> Config: ...


@dataclass
class ConfigRepository(IConfigRepository):
    config_path: Path = field(default_factory=lambda: app_paths.config() / "dogfood")

    _job_config: JobConfig | None = None
    _feeders_config: FeedersConfig | None = None
    _log: Logger = field(init=False, repr=False, default_factory=lambda: logging.bind(prefix="repository"))

    @override
    def load(self):
        self.load_job_config()
        self.load_feeders_config()
        return self.get()

    @override
    def get(self) -> Config:
        return Config(
            job=self.get_job_config(),
            feeders=self.get_feeders_config(),
        )

    def get_job_config(self) -> JobConfig:
        if self._job_config is None:
            msg = "job config has not be loaded or set"
            raise LookupError(msg)
        return self._job_config

    def load_job_config(self) -> JobConfig:
        path = self.config_path / "job.toml"
        config = self._load_from_tomldata(path=path, factory=JobConfig.create_from_tomldata)
        self._job_config = config
        return self._job_config

    def get_feeders_config(self) -> FeedersConfig:
        if self._feeders_config is None:
            msg = "feeders config has not be loaded or set"
            raise LookupError(msg)
        return self._feeders_config

    def load_feeders_config(self):
        path = self.config_path / "feeders.toml"
        config = self._load_from_tomldata(path=path, factory=FeedersConfig.create_from_tomldata)
        self._feeders_config = config
        return self._feeders_config

    def _load_from_tomldata[T](self, *, path: Path, factory: Callable[[dict[str, Any]], T]):
        if not path.exists():
            msg = f"configuration file not found at {path}"
            self._log.error(msg)
            raise FileNotFoundError(msg)

        with path.open("rb") as fp:
            tomldata = tomllib.load(fp)

        return factory(tomldata)
