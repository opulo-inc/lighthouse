# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from glimmer.common import lifespan
from glimmer.dogfood.app import calibration, flight, job, managed_images
from glimmer.dogfood.app.flight import BoardState, LastActionType, PlacementState, Service
from glimmer.dogfood.common import store as storepkg
from glimmer.dogfood.common.store.datastore import create_datastore_stub

from .reporter import IDatastore, Reporter
from .schema import BoardUpdated, Entry, FlightUpdated, PlacementUpdated


@pytest.fixture
def machine_stubber() -> flight.MachineStubber:
    return flight.MachineStubber()


@pytest.fixture
def flight_machine(machine_stubber: flight.MachineStubber) -> flight.IMachine:
    return machine_stubber.machine


@pytest.fixture
def image_store(tmp_path) -> managed_images.Store:
    root = tmp_path / "managed-images"
    root.mkdir(parents=True)
    return managed_images.Store(root_path=root, max_in_memory=0)


@pytest.fixture
def datastore(example_job: job.Job, image_store: managed_images.Store) -> IDatastore:
    return create_datastore_stub(
        IDatastore,
        job=storepkg.singleton.MemoryStore(example_job),
        calibration=storepkg.singleton.MemoryStore(calibration.Calibration()),
        flight=storepkg.singleton.MemoryStore(flight.Flight(job=example_job)),
        images=image_store,
    )


@pytest.fixture
def flight_service(
    datastore: IDatastore,
    flight_machine: flight.IMachine,
) -> flight.Service:
    return flight.Service(
        datastore=datastore,
        machine=flight_machine,
    )


def test_basic(datastore: IDatastore, flight_service: Service, tmp_path: Path):
    dest = tmp_path / "report.zip"
    reporter = Reporter(
        destination=dest,
        datastore=datastore,
    )

    assert dest.exists(), "should have created the archive file at initialization"

    with lifespan.enter(reporter):
        # Once to start the flight
        flight_service.advance()
        # Once to start the board
        flight_service.advance()

    with zipfile.ZipFile(dest, mode="r") as archive:
        assert "version_info.json" in archive.namelist()
        assert "system_info.json" in archive.namelist()
        assert "journal.jsonseq" in archive.namelist()
        assert "calibration.initial.toml" in archive.namelist()
        assert "job.initial.toml" in archive.namelist()

    # TODO: Fow now, we'll reach into the storage directly since there's no public interface for actually reading the
    # report. When we add that, we should use it here instead.
    storage = reporter._storage  # pyright: ignore[reportPrivateUsage]
    entries = iter(storage.readback_entries(Entry))

    entry = next(entries)
    assert isinstance(entry.value, FlightUpdated)
    assert entry.value.last_action is None, "should be the initial state"

    entry = next(entries)
    assert isinstance(entry.value, FlightUpdated)
    assert entry.value.last_action
    assert entry.value.last_action.type == LastActionType.STARTED_FLIGHT

    entry = next(entries)
    assert isinstance(entry.value, BoardUpdated)
    assert entry.value.name == "ring-light"

    entry = next(entries)
    assert isinstance(entry.value, FlightUpdated)
    assert entry.value.last_action
    assert entry.value.last_action.type == LastActionType.STARTED_BOARD

    entry = next(entries)
    assert isinstance(entry.value, BoardUpdated)
    assert entry.value.name == "ring-light"
    assert entry.value.state == BoardState.IN_PROGRESS

    entry = next(entries)
    assert isinstance(entry.value, PlacementUpdated)
    assert entry.value.name == "D1"
    assert entry.value.state == PlacementState.NOT_STARTED


def test_images(datastore: IDatastore, flight_service: Service, image_store: managed_images.Store, tmp_path: Path):
    dest = tmp_path / "report.zip"
    reporter = Reporter(
        destination=dest,
        datastore=datastore,
    )

    assert dest.exists(), "should have created the archive file at initialization"

    with lifespan.enter(reporter):
        while not flight_service.get().is_done:
            flight_service.advance()

    with zipfile.ZipFile(dest, mode="r") as archive:
        names = archive.namelist()

    image_names = [name for name in names if name.startswith("images/")]

    assert len(image_names) == 3, "should have three images, one for each placement"
