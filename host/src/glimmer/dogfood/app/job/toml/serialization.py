# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import tomlkit

from . import schema as s

type Destructured = Mapping[str, Any]


def load(source: Path) -> s.Job:
    with source.open("r") as fh:
        data = tomlkit.load(fh)

    data = data.unwrap()
    return s.Job.model_validate(data)


def load_from_string(source: str) -> s.Job:
    data = tomlkit.loads(source).unwrap()
    return s.Job.model_validate(data)


def save(job: s.Job, dest: Path):
    data = job.model_dump()

    with dest.open("w") as fh:
        tomlkit.dump(data, fh)


def save_to_string(job: s.Job) -> str:
    data = job.model_dump()
    return tomlkit.dumps(data)
