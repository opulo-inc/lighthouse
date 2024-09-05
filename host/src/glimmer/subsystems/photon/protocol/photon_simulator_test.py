# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# Note: These tests use the Simulator to test the whole communication stack
# from Photon -> RS485 -> GCodeIO -> SerialIO.

import pytest

from glimmer.simulator.lumen_simulator import LumenSimulator
from glimmer.simulator.photon_simulator import PhotonFeederState
from glimmer.subsystems.machineio import AbstractGCodeIO
from glimmer.subsystems.machineio._marlin_rs485io import MarlinRS485IO

from . import Photon, PhotonFeederError, PhotonNoReplyError


@pytest.fixture
def photon(simulator: LumenSimulator, simulator_gcodeio: AbstractGCodeIO):
    simulator.reset()

    rs485 = MarlinRS485IO(simulator_gcodeio)
    return Photon(rs485)


@pytest.fixture
def feeders(simulator: LumenSimulator) -> list[PhotonFeederState]:
    return simulator.photon.feeders


def test_get_feeder_uuid(photon: Photon, feeders: list[PhotonFeederState]):
    uuid = photon.get_uuid(1)
    assert uuid is not None
    assert uuid.endswith("01")

    feeders[2].present = False
    uuid = photon.get_uuid(2)
    assert uuid is None


def test_scan(photon: Photon, feeders: list[PhotonFeederState]):
    for n in range(0, 51, 2):
        feeders[n].present = False

    found = photon.scan()

    for n in range(1, 51, 2):
        assert n in found

    assert found[1].endswith("01")


def test_get_protocol_version(photon: Photon, feeders: list[PhotonFeederState]):
    version = photon.get_protocol_version(1)
    assert version == 1

    feeders[2].present = False
    version = photon.get_protocol_version(2)
    assert version is None


def test_initialize(photon: Photon, feeders: list[PhotonFeederState]):
    uuid = photon.get_uuid(1)
    assert uuid is not None
    photon.initialize(1, uuid)
    assert feeders[1].initialized

    feeders[2].present = False
    with pytest.raises(PhotonNoReplyError):
        photon.initialize(2, uuid)


def test_move(photon: Photon, feeders: list[PhotonFeederState]):
    uuid = photon.get_uuid(1)
    assert uuid is not None
    photon.initialize(1, uuid)

    result = photon.feed(1, 100)

    # Simulator always replies with 64 as the expected feed time
    assert result == 64
    assert feeders[1].feeding
    assert feeders[1].distance_fed == 100

    done = photon.feed_status(1)
    assert done
    assert not feeders[1].feeding

    result = photon.feed(1, -200)
    done = photon.feed_status(1)
    assert done
    assert feeders[1].distance_fed == -100


def test_move_error(photon: Photon, feeders: list[PhotonFeederState]):
    # Uninitialized feeder
    with pytest.raises(PhotonFeederError, match="UNINITIALIZED_FEEDER"):
        _ = photon.feed(1, 100)

    # Feeding in progress
    feeders[1].initialized = True
    feeders[1].feeding = True
    with pytest.raises(PhotonFeederError, match="FEEDING"):
        _ = photon.feed(1, 100)


def test_program_floor(photon: Photon, simulator: LumenSimulator, feeders: list[PhotonFeederState]):
    # Default state simulates a fully bootstraped machine, so there should be *no* uninitialized feeders hanging out.
    target_uuid = photon.find_uninitialized()
    assert target_uuid is None

    # Same as sending START_FEEDER_FLOOR_PROGRAMMING to the simulator
    simulator.photon.start_floor_programming()

    assert not feeders[42].present

    target_uuid = photon.find_uninitialized()
    assert target_uuid is not None
    assert target_uuid.startswith("0ddba11")

    photon.program_floor_address(target_uuid, 42)

    assert feeders[42].present
    assert feeders[42].uuid.hex() == target_uuid
