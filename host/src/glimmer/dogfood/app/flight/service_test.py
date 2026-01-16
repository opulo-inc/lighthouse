# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from .machine import IMachine, create_machine_stub
from .repository import Repository
from .service import AdvanceStatus, Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def repository(example_job) -> Repository:
    repository = Repository(job=example_job)
    repository.new()
    return repository


def test_basics(repository: Repository, machine: IMachine):
    service = Service(
        flight=repository,
        machine=machine,
    )

    assert service.advance()[1] == AdvanceStatus.STARTED_FLIGHT
    assert service.advance()[1] == (AdvanceStatus.STARTED_BOARD, "ring-light")

    placement_names = ("D1", "R1", "U1")

    for placement_name in placement_names:
        assert service.advance()[1] == (AdvanceStatus.STARTED_PLACEMENT, "ring-light", placement_name)
        assert service.advance()[1] == (AdvanceStatus.FED_PLACEMENT, "ring-light", placement_name)
        assert service.advance()[1] == (AdvanceStatus.PICKED_PLACEMENT, "ring-light", placement_name)
        assert service.advance()[1] == (AdvanceStatus.ALIGNED_PLACEMENT, "ring-light", placement_name)
        assert service.advance()[1] == (AdvanceStatus.PLACED_PLACEMENT, "ring-light", placement_name)
        assert service.advance()[1] == (AdvanceStatus.COMPLETED_PLACEMENT, "ring-light", placement_name)

    assert service.advance()[1] == (AdvanceStatus.COMPLETED_BOARD, "ring-light")
    assert service.advance()[1] == AdvanceStatus.COMPLETED_FLIGHT
