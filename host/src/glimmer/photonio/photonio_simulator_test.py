# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# Note: These tests use the Simulator to test the whole communication stack
# from Photon -> RS485 -> GCodeIO -> SerialIO.

import pytest

from glimmer.machineio import MarlinRS485IO
from glimmer.simulator import PhotonFeederModel, VirtualSerialSimulatorFixture, VirtualSerialSimulatorGCodeIOFixture

from . import PhotonFeederError, PhotonIO, PhotonNoReplyError


@pytest.fixture
def photonio(
    virtual_serial_simulator: VirtualSerialSimulatorFixture,
    virtual_serial_simulator_gcodeio: VirtualSerialSimulatorGCodeIOFixture,
) -> PhotonIO:
    virtual_serial_simulator.reset()
    rs485 = MarlinRS485IO(virtual_serial_simulator_gcodeio)
    return PhotonIO(rs485)


@pytest.fixture
def simulated_feeders(virtual_serial_simulator: VirtualSerialSimulatorFixture) -> list[PhotonFeederModel]:
    return virtual_serial_simulator.lumen.photon.feeders


def test_get_feeder_uuid(photonio: PhotonIO, simulated_feeders: list[PhotonFeederModel]):
    uuid = photonio.get_uuid(1)
    assert uuid is not None
    assert uuid.endswith("01")

    simulated_feeders[2].present = False
    uuid = photonio.get_uuid(2)
    assert uuid is None


def test_scan(photonio: PhotonIO, simulated_feeders: list[PhotonFeederModel]):
    for n in range(0, 51, 2):
        simulated_feeders[n].present = False

    found = photonio.scan()

    for n in range(1, 51, 2):
        assert n in found

    assert found[1].endswith("01")


def test_get_protocol_version(photonio: PhotonIO, simulated_feeders: list[PhotonFeederModel]):
    version = photonio.get_protocol_version(1)
    assert version == 1

    simulated_feeders[2].present = False
    version = photonio.get_protocol_version(2)
    assert version is None


def test_initialize(photonio: PhotonIO, simulated_feeders: list[PhotonFeederModel]):
    uuid = photonio.get_uuid(1)
    assert uuid is not None
    photonio.initialize(1, uuid)
    assert simulated_feeders[1].initialized

    simulated_feeders[2].present = False
    with pytest.raises(PhotonNoReplyError):
        photonio.initialize(2, uuid)


def test_move(photonio: PhotonIO, simulated_feeders: list[PhotonFeederModel]):
    uuid = photonio.get_uuid(1)
    assert uuid is not None
    photonio.initialize(1, uuid)

    result = photonio.feed(1, 100)

    # Simulator always replies with 64 as the expected feed time
    assert result == 64
    assert simulated_feeders[1].feeding
    assert simulated_feeders[1].distance_fed == 100

    done = photonio.feed_status(1)
    assert done
    assert not simulated_feeders[1].feeding

    result = photonio.feed(1, -200)
    done = photonio.feed_status(1)
    assert done
    assert simulated_feeders[1].distance_fed == -100


def test_move_error(photonio: PhotonIO, simulated_feeders: list[PhotonFeederModel]):
    # Uninitialized feeder
    with pytest.raises(PhotonFeederError, match="UNINITIALIZED_FEEDER"):
        _ = photonio.feed(1, 100)

    # Feeding in progress
    simulated_feeders[1].initialized = True
    simulated_feeders[1].feeding = True
    with pytest.raises(PhotonFeederError, match="FEEDING"):
        _ = photonio.feed(1, 100)


def test_program_floor(
    virtual_serial_simulator: VirtualSerialSimulatorFixture,
    photonio: PhotonIO,
    simulated_feeders: list[PhotonFeederModel],
):
    # Default state simulates a fully bootstraped machine, so there should be *no* uninitialized feeders hanging out.
    target_uuid = photonio.find_uninitialized()
    assert target_uuid is None

    # Same as sending START_FEEDER_FLOOR_PROGRAMMING to the simulator
    virtual_serial_simulator.lumen.photon.start_floor_programming()

    assert not simulated_feeders[42].present

    target_uuid = photonio.find_uninitialized()
    assert target_uuid is not None
    assert target_uuid.startswith("0ddba11")

    photonio.program_floor_address(target_uuid, 42)

    assert simulated_feeders[42].present
    assert simulated_feeders[42].uuid.hex() == target_uuid
