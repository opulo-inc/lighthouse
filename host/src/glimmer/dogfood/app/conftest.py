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

from glimmer.common import protocol_stub as pstub
from glimmer.common import resources
from glimmer.common.dataclasses_ext import DataclassInstance
from glimmer.common.pathlib_ext import sanitize_filename, sanitize_path_name
from glimmer.dogfood.app import managed_images, session, settings
from glimmer.dogfood.app.feeders.photon import IPhotonIO

from . import feeders, job, projects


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

        match value:
            case pydantic.BaseModel():
                out = value.model_dump_json(indent=2)
            case DataclassInstance():
                adapter = pydantic.TypeAdapter(type(value))
                out = adapter.dump_json(value).decode("utf-8")
            case _:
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
def example_job_path() -> Path:
    return resources.path("configs/ring-light-two/jobs/job.toml")


@pytest.fixture
def example_project(example_job_path: Path) -> projects.Project:
    return projects.toml.decoder.decode_from(example_job_path)


@dataclass
class Services:
    job: job.Service
    feeders: feeders.Service
    settings: settings.Service
    photonio: IPhotonIO
    images: managed_images.WriterStub
    session: session.Service


@pytest.fixture
def services(example_project, tmp_path: Path):
    images_ = managed_images.WriterStub()
    photonio_stub_ = pstub.create(IPhotonIO)
    job_ = job.Service.create_with_initial_job(example_project.job)

    feeders_ = feeders.Service.create(
        job=job_,
        photonio=photonio_stub_,
    )

    settings_ = settings.Service(path=tmp_path / "settings.toml")

    session_ = session.Service(
        projects=projects.Service.create_with_file_storage(tmp_path / "projects"),
        job=job_,
        feeders=feeders_,
    )

    session_.apply(example_project)

    return Services(
        images=images_,
        job=job_,
        feeders=feeders_,
        settings=settings_,
        photonio=photonio_stub_,
        session=session_,
    )


@pytest.fixture
def example_job(services: Services) -> job.Job:
    return services.job.get()


@pytest.fixture
def photonio_stub(services: Services) -> IPhotonIO:
    return services.photonio


@pytest.fixture
def job_service(services: Services) -> job.Service:
    return services.job


@pytest.fixture
def feeders_service(services: Services) -> feeders.Service:
    return services.feeders


@pytest.fixture
def settings_service(services: Services) -> settings.Service:
    return services.settings


@pytest.fixture
def image_saver(services: Services) -> managed_images.WriterStub:
    return services.images
