# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import itertools
import json
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

import pydantic
import pytest

from glimmer.common import resources
from glimmer.dogfood.app.managed_images import ImageSaver, ImageSaverStub

from . import job


@pytest.fixture(scope="function")
def generated_output_path(request: pytest.FixtureRequest) -> Path:
    example_dir = resources.resources_path("generated", anchor=request.module)

    if not example_dir.exists():
        example_dir.mkdir(parents=True)

    return example_dir


@dataclass(kw_only=True, slots=True)
class GeneratedOutputFixture:
    test_name: Final[str]
    destination: Final[Path]
    count: Final[Iterator[int]] = field(default_factory=lambda: itertools.count(0))

    def save(
        self,
        name: str,
        value: Any,
        *,
        prefixed: bool = False,
        numbered: bool = False,
    ) -> Path:
        n = next(self.count)

        if numbered:
            name = f"{n:02n}-{name}"

        if prefixed:
            name = f"{self.test_name}-{name}"

        name_ = Path(name)

        if name_.suffix != ".json":
            name_ = name_.with_suffix(".json")

        dst = self.destination / name_

        dst.parent.mkdir(parents=True, exist_ok=True)

        if isinstance(value, pydantic.BaseModel):
            out = value.model_dump_json(indent=2)
        else:
            out = json.dumps(value, indent=2)

        dst.write_text(out)

        return dst

    def save_numbered(self, name: str, value: Any):
        return self.save(
            name,
            value,
            numbered=True,
            prefixed=True,
        )

    __call__ = save


@pytest.fixture
def generated_output(request: pytest.FixtureRequest, generated_output_path: Path) -> GeneratedOutputFixture:
    test_name = request.node.name.replace("test_", "")

    return GeneratedOutputFixture(
        test_name=test_name,
        destination=generated_output_path,
    )


@pytest.fixture
def example_job() -> job.Job:
    return job.toml.Storage(resources.path("configs/ring-light-two")).load()


@pytest.fixture
def example_job_store(example_job: job.Job) -> job.StoreStub:
    return job.StoreStub(
        job_=example_job,
    )


@pytest.fixture
def image_saver() -> ImageSaverStub:
    return ImageSaverStub()
