# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from glimmer.dogfood.app import calibration as calpkg
from glimmer.dogfood.app import job, managed_images
from glimmer.dogfood.common.store.singleton import MemoryStore

from . import model as m
from .machine import Machine, create_machine_stub
from .service import IStore, Service


@pytest.fixture
def machine() -> Machine:
    return create_machine_stub()


@pytest.fixture
def store(example_job) -> IStore:
    return MemoryStore(m.Preflight(job=example_job))


@pytest.fixture
def service(
    machine: Machine,
    store: IStore,
    job_service: job.Service,
    calibration_service: calpkg.Service,
    image_saver: managed_images.WriterStub,
) -> Service:
    return Service(
        machine=machine,
        store=store,
        job=job_service,
        calibration=calibration_service,
        images=image_saver,
    )


def test_basics(service: Service):
    pf = service.get()

    assert pf.current_step is not None
    assert pf.outcome == m.Outcome.NOT_DONE
    assert pf.is_done is False
    assert pf.is_cancelled is False
    assert pf.is_completed is False
