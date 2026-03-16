# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path

from glimmer.common.background import Scheduler
from glimmer.dogfood.app.job import models as m
from glimmer.dogfood.common import toml_storage

from . import converters

type Storage = toml_storage.Storage[m.Job]


def create_storage(path: Path, scheduler: Scheduler | None = None) -> Storage:
    return toml_storage.Storage(
        converter=converters.Converter(),
        path=path,
        scheduler=scheduler,
    )
