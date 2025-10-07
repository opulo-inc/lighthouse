# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# Note: These tests use the Simulator to test the whole communication stack
# from Photon -> RS485 -> GCodeIO -> SerialIO.

import pytest

import glimmer.simulator as sim
from glimmer.machineio import MarlinRS485IO

from . import FeedResult, PhotonFeederError, PhotonIO, PhotonNoReplyError


@pytest.fixture
def photonio(
    virtual_serial_simulator: sim.VirtualSerialSimulatorFixture,
    virtual_serial_simulator_gcodeio: sim.VirtualSerialSimulatorGCodeIOFixture,
) -> PhotonIO:
    virtual_serial_simulator.reset()
    rs485 = MarlinRS485IO(virtual_serial_simulator_gcodeio)
    return PhotonIO(rs485)


@pytest.fixture
def simulated_feeders(virtual_serial_simulator: sim.VirtualSerialSimulatorFixture) -> list[sim.PhotonFeeder]:
    return virtual_serial_simulator.lumen.photon.feeders


def test_get_feeder_uuid(photonio: PhotonIO, simulated_feeders: list[sim.PhotonFeeder]):
    uuid = photonio.get_uuid(1)
    assert uuid is not None
    assert uuid.endswith("01")

    simulated_feeders[2].present = False
    uuid = photonio.get_uuid(2)
    assert uuid is None


def test_scan(photonio: PhotonIO, simulated_feeders: list[sim.PhotonFeeder]):
    for n in range(0, 51, 2):
        simulated_feeders[n].present = False

    found = photonio.scan()

    for n in range(1, 51, 2):
        assert n in found

    assert found[1].endswith("01")


def test_get_protocol_version(photonio: PhotonIO, simulated_feeders: list[sim.PhotonFeeder]):
    version = photonio.get_protocol_version(1)
    assert version == 1

    simulated_feeders[2].present = False
    version = photonio.get_protocol_version(2)
    assert version is None


def test_initialize(photonio: PhotonIO, simulated_feeders: list[sim.PhotonFeeder]):
    uuid = photonio.get_uuid(1)
    assert uuid is not None
    photonio.initialize(1, uuid)
    assert simulated_feeders[1].initialized

    simulated_feeders[2].present = False
    with pytest.raises(PhotonNoReplyError):
        photonio.initialize(2, uuid)


def test_move(photonio: PhotonIO, simulated_feeders: list[sim.PhotonFeeder]):
    uuid = photonio.get_uuid(1)
    assert uuid is not None
    photonio.initialize(1, uuid)

    result = photonio.start_feed(1, 100)

    # Simulator always replies with 64 as the expected feed time
    assert result > 0
    assert simulated_feeders[1].is_moving
    assert simulated_feeders[1].tape_position == 100

    done = photonio.get_feed_result(1)
    assert done
    assert not simulated_feeders[1].is_moving

    result = photonio.start_feed(1, -200)
    done = photonio.get_feed_result(1)
    assert done
    assert simulated_feeders[1].tape_position == -100


def test_move_error(photonio: PhotonIO, simulated_feeders: list[sim.PhotonFeeder]):
    # Uninitialized feeder
    with pytest.raises(PhotonFeederError, match="UNINITIALIZED_FEEDER"):
        _ = photonio.start_feed(1, 100)

    # Feeding in progress
    simulated_feeders[1].initialized = True
    simulated_feeders[1].is_moving = True
    with pytest.raises(PhotonFeederError, match="FEEDING"):
        _ = photonio.start_feed(1, 100)


def test_feed(photonio: PhotonIO, simulated_feeders: list[sim.PhotonFeeder]):
    uuid = photonio.get_uuid(1)
    assert uuid is not None
    photonio.initialize(1, uuid)

    result = photonio.feed(1, 100)

    assert result == FeedResult.SUCCESS


def test_program_floor(
    virtual_serial_simulator: sim.VirtualSerialSimulatorFixture,
    photonio: PhotonIO,
):
    virtual_serial_simulator.lumen.photon.start_floor_programming()

    # Only a single feeder should be present, and it should have the special UUID and 0xFF address.
    target_uuid = photonio.find_uninitialized()

    assert target_uuid is not None
    assert target_uuid.startswith("0ddba11")

    photonio.program_floor_address(target_uuid, 42)

    # Should now be able to get the uuid of the feeder at address 42
    found_uuid = photonio.get_uuid(42)
    assert found_uuid == target_uuid
