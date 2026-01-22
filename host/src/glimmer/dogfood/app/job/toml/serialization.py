# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import tomlkit
import tomlkit.container

from glimmer.dogfood.app.job import models as m

from . import converters, schema

type Destructured = Mapping[str, Any]


def load(source: Path) -> m.Job:
    with source.open("r") as fh:
        data = tomlkit.load(fh)

    return restructure(data)


def load_from_string(data: str):
    return restructure(tomlkit.loads(data))


def save(job: m.Job, dest: Path):
    data = destructure(job)

    with dest.open("w") as fh:
        tomlkit.dump(data, fh)


def save_to_string(job: m.Job) -> str:
    return tomlkit.dumps(destructure(job))


def destructure(job: m.Job) -> Destructured:
    converted = converters.job_to_schema(job)
    destructured = converted.model_dump()
    return destructured


def restructure(destructured: Destructured) -> m.Job:
    if isinstance(destructured, tomlkit.container.Container):
        destructured = destructured.unwrap()

    converted = schema.Job.model_validate(destructured)
    job = converters.job_from_schema(converted)
    return job
