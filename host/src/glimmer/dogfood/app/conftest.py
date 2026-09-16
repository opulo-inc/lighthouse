# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import itertools
import json
import shutil
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final, overload

import pydantic
import pytest

from glimmer.common import resources
from glimmer.common.events import Emitter
from glimmer.common.pathlib_ext import sanitize_filename, sanitize_path_name
from glimmer.dogfood.app import calibration as calpkg
from glimmer.dogfood.common.store.datastore import create_datastore_stub
from glimmer.dogfood.common.store.singleton import MemoryStore

from . import job


@pytest.fixture(scope="function")
def generated_output(request: pytest.FixtureRequest) -> GeneratedOutputFixture:
    cleaned_test_name = sanitize_filename(request.node.name.replace("test_", "").replace("Test", ""))
    destination = resources.resources_path("generated", anchor=request.module) / cleaned_test_name

    if destination.exists():
        shutil.rmtree(destination)

    destination.mkdir(parents=True, exist_ok=True)

    return GeneratedOutputFixture(
        destination=destination,
    )


@dataclass(kw_only=True, slots=True)
class GeneratedOutputFixture:
    destination: Final[Path]
    count: Final[Iterator[int]] = field(default_factory=lambda: itertools.count(0))

    @overload
    def save(self, value: Any, /) -> Path: ...
    @overload
    def save(self, name: Path | str, value: Any, /) -> Path: ...

    def save(self, name_or_value: Path | str, value: Any = None, /) -> Path:
        if value is None:
            value = name_or_value
            name = f"{next(self.count):02n}"
        else:
            name = name_or_value

        name = Path(name)

        if name.suffix != ".json":
            name = name.with_suffix(f"{name.suffix}.json")

        name = sanitize_path_name(name)

        dst = self.destination / name

        if isinstance(value, pydantic.BaseModel):
            out = value.model_dump_json(indent=2)
        else:
            out = json.dumps(value, indent=2)

        dst.write_text(out)

        return dst

    def save_numbered(self, name: str, value: Any):
        n = next(self.count)
        name = f"{n:02n}-{name}"

        return self.save(
            name,
            value,
        )

    __call__ = save


@pytest.fixture
def example_job() -> job.Job:
    return job.toml.create_decoder().decode_from(resources.path("configs/ring-light-two/job.toml"))


@pytest.fixture
def job_service(example_job: job.Job) -> job.Service:
    return job.Service(
        datastore=create_datastore_stub(
            job.IDatastore,
            job=MemoryStore(example_job),
        ),
        on_changed=Emitter(),
    )


@pytest.fixture
def calibration_service() -> calpkg.Service:
    return calpkg.Service(
        datastore=create_datastore_stub(
            calpkg.IDatastore,
            calibration=MemoryStore(calpkg.Calibration()),
        ),
        on_changed=Emitter(),
    )
