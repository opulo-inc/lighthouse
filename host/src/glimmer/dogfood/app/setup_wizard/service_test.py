# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app import settings as settingspkg
from glimmer.dogfood.app.flows import bottom_camera, mechanical_home, primary_nozzle, secondary_nozzle, visual_home
from glimmer.dogfood.common.wizard import Outcome, State, StepOutcome, StepState

from .machine import Machine, create_machine_stub
from .service import Flows, Service


@pytest.fixture
def machine() -> Machine:
    return create_machine_stub()


@pytest.fixture
def service(
    machine: Machine,
    settings_service: settingspkg.Service,
    image_saver: managed_images.WriterStub,
) -> Service:
    svc = Service(
        machine=machine,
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
    sw = service.get()

    assert sw.state == State.INITIAL
    assert sw.current_step is None
    assert sw.outcome == Outcome.NOT_DONE
    assert sw.is_done is False
    assert sw.is_cancelled is False
    assert sw.is_completed is False

    service.start()
    sw = service.get()

    assert sw.current_step is not None
    assert sw.current_step.name == "machine_connection"
    assert sw.state == StepState.IN_PROGRESS
    assert sw.current_step.outcome == StepOutcome.NOT_DONE
