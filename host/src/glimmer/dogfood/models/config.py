# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

from glimmer.common import app_paths, logging

from .feeders_config import FeedersConfig
from .job_config import JobConfig


@dataclass(kw_only=True)
class Config:
    job: JobConfig
    feeders: FeedersConfig

    @classmethod
    def create_empty(cls) -> Config:
        return cls(job=JobConfig(), feeders=FeedersConfig())

    @classmethod
    def create_from_config_path(cls, config_path: Path | str | None) -> Config:
        job_config, feeders_config = load_job_and_feeders_configs(config_path=config_path)
        return cls(job=job_config, feeders=feeders_config)


def load_job_and_feeders_configs(config_path: Path | str | None = None) -> tuple[JobConfig, FeedersConfig]:
    """
    Load job and feeders configurations from the specified path.
    If no path is provided, it defaults to the 'dogfood' directory in the app config path (~/.config/glimmer/dogfood).
    """
    log = logging.bind(prefix="config")

    if config_path is None:
        config_path = app_paths.config() / "dogfood"
    else:
        config_path = Path(config_path)

    job_config_path = config_path / "job.toml"
    feeders_config_path = config_path / "feeders.toml"

    if not job_config_path.exists():
        msg = f"job configuration file not found at {job_config_path}"
        log.error(msg)
        raise FileNotFoundError(msg)

    if not feeders_config_path.exists():
        msg = f"feeders configuration file not found at {feeders_config_path}"
        log.error(msg)
        raise FileNotFoundError(msg)

    log.info(f"loading configurations from {config_path}...")

    with job_config_path.open("rb") as fp:
        tomldata = tomllib.load(fp)

    job_config = JobConfig.create_from_tomldata(tomldata)

    with feeders_config_path.open("rb") as fp:
        tomldata = tomllib.load(fp)

    feeders_config = FeedersConfig.create_from_tomldata(tomldata)

    log.success("job and feeder configurations loaded!")

    return job_config, feeders_config
