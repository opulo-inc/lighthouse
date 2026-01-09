# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec3
from glimmer.dogfood2.app.preflight.check import Outcome
from glimmer.dogfood2.app.preflight.check_repository import CheckRepositoryStub

from . import model
from .machine import IMachine, create_machine_stub
from .rpc import Check, PrimaryNozzleRPC
from .service import Service

REFERENCE_POSITION = Vec3(10, 20, 5)
INITIAL_OFFSET = Vec3(1, -1, 0)
INITIAL_POSITION = REFERENCE_POSITION - INITIAL_OFFSET


@pytest.fixture
def machine() -> IMachine:
    machine = create_machine_stub()
    pstub.method(machine.get_primary_nozzle_reference_position).return_value = REFERENCE_POSITION
    pstub.method(machine.get_primary_nozzle_offset).return_value = INITIAL_OFFSET
    return machine


@pytest.fixture
def repository() -> CheckRepositoryStub:
    return CheckRepositoryStub(value=model.Check())


@pytest.fixture
def create_service(machine: IMachine, repository: CheckRepositoryStub) -> Callable[[], Service]:
    def factory():
        return Service(machine=machine, repository=repository)

    return factory


@pytest.fixture
def controller(create_service) -> PrimaryNozzleRPC:
    return PrimaryNozzleRPC(create_service=create_service)


def test_get(controller: PrimaryNozzleRPC):
    response = controller.get()
    assert isinstance(response, Check)
    assert response.state == "initial"


def test_basic_flow(controller: PrimaryNozzleRPC, machine: IMachine):
    controller.start()
    controller.move_to_reference()

    check = controller.get()
    assert check.state == "pending"
    assert check.reference_position == REFERENCE_POSITION
    assert check.initial_offset == INITIAL_OFFSET
    assert check.initial_position == INITIAL_POSITION
    assert pstub.method(machine.move_primary_nozzle_uncalibrated).last_call == pstub.call(INITIAL_POSITION)

    new_position = check.position + Vec3(3, 2, 1)

    controller.adjust_position(position=new_position)

    check = controller.get()
    assert check.state == "pending"
    assert check.position == new_position
    assert check.offset == REFERENCE_POSITION - new_position
    assert pstub.method(machine.move_primary_nozzle_uncalibrated).last_call == pstub.call(new_position)

    controller.confirm()

    check = controller.get()
    assert check.state == "done"
    assert check.is_done is True
    assert check.outcome == Outcome.COMPLETED
