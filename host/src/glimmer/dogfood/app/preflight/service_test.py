# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.dogfood.app import feeders, job, managed_images, settings
from glimmer.dogfood.app.flows import bottom_camera, mechanical_home, primary_nozzle, secondary_nozzle, visual_home
from glimmer.dogfood.common.wizard import Outcome, State, StepOutcome, StepState

from .machine import Machine, create_machine_stub
from .service import Flows, Service


@pytest.fixture
def machine() -> Machine:
    stub = create_machine_stub()
    pstub.method(stub.mechanical_home.is_mechanically_homed).return_value = True
    return stub


@pytest.fixture
def service(
    machine: Machine,
    job_service: job.Service,
    feeders_service: feeders.Service,
    settings_service: settings.Service,
    image_saver: managed_images.WriterStub,
) -> Service:
    svc = Service(
        machine=machine,
        job=job_service,
        feeders=feeders_service,
        settings=settings_service,
        images=image_saver,
        flows=Flows(
            mechanical_home=mechanical_home.Service(
                machine=machine.mechanical_home,
            ),
            visual_home=visual_home.Service(
                machine=machine.visual_home,
                settings=settings_service,
                images=image_saver,
            ),
            primary_nozzle=primary_nozzle.Service(
                machine=machine.primary_nozzle,
                settings=settings_service,
            ),
            secondary_nozzle=secondary_nozzle.Service(
                machine=machine.secondary_nozzle,
                settings=settings_service,
                images=image_saver,
            ),
            bottom_camera=bottom_camera.Service(
                machine=machine.bottom_camera,
                settings=settings_service,
                images=image_saver,
            ),
        ),
    )
    return svc


def test_basics(service: Service):
    pf = service.get()

    assert pf.state == State.INITIAL
    assert pf.outcome == Outcome.NOT_DONE
    assert pf.is_done is False
    assert pf.is_cancelled is False
    assert pf.is_completed is False
    assert pf.current_step is None

    service.start()
    pf = service.get()

    assert pf.current_step is not None
    assert pf.current_step.name == "mechanical_home"
    assert pf.state == StepState.IN_PROGRESS
    assert pf.current_step.outcome == StepOutcome.NOT_DONE
