# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable

import pytest

from glimmer.common.result import Ok
from glimmer.dogfood2.app.preflight.check_repository import CheckRepositoryStub

from . import model
from .machine import IMachine, create_machine_stub
from .rpc import Check, MechanicalHomeRPC
from .service import Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def repository() -> CheckRepositoryStub:
    return CheckRepositoryStub(value=model.Check())


@pytest.fixture
def create_service(machine: IMachine, repository: CheckRepositoryStub) -> Callable[[], Service]:
    def factory():
        return Service(machine=machine, repository=repository)

    return factory


@pytest.fixture
def controller(create_service) -> MechanicalHomeRPC:
    return MechanicalHomeRPC(create_service=create_service)


def test_get(controller: MechanicalHomeRPC):
    response = controller.get()
    assert isinstance(response, Check)
    assert response.state == "initial"


def test_not_homed_workflow(controller: MechanicalHomeRPC):
    # Tests the workflow where the machine hasn't been homed before.
    check = controller.get()
    assert check.state == "initial", "should be at the initial state, since it hasn't been started"

    controller.start()

    check = controller.get()
    assert check.state == "prepared", "should have proceeded to prepared since homing is required"
    assert check.is_optional is False, "should not be optional"

    controller.home()

    check = controller.get()
    assert check.state == "homed", "should have successfully homed"
    assert isinstance(check.result, Ok)

    controller.confirm()

    check = controller.get()
    assert check.state == "done", "should be done"
