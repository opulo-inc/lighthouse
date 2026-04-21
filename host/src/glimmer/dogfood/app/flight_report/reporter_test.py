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
from glimmer.dogfood.common import datastore

from .reporter import Reporter
from .schema import BoardUpdated, Entry, FlightUpdated, PlacementUpdated


@pytest.fixture
def machine_stubber() -> flight.MachineStubber:
    return flight.MachineStubber()


@pytest.fixture
def flight_machine(machine_stubber: flight.MachineStubber) -> flight.IMachine:
    return machine_stubber.machine


@pytest.fixture
def store(example_job: job.Job) -> datastore.Memory:
    store = datastore.Memory()
    with store.writer(silent=True) as s:
        s.save(example_job)
        s.save(calibration.Calibration())
        s.save(flight.Flight(job=example_job))
    return store


@pytest.fixture
def image_store(tmp_path) -> managed_images.Store:
    root = tmp_path / "managed-images"
    root.mkdir(parents=True)
    return managed_images.Store(root_path=root, max_in_memory=0)


@pytest.fixture
def flight_service(
    store: datastore.Memory,
    image_store: managed_images.Store,
    flight_machine: flight.IMachine,
) -> flight.Service:
    return flight.Service(
        store=store,
        image_writer=image_store,
        machine=flight_machine,
    )


def test_basic(flight_service: Service, image_store: managed_images.Store, tmp_path: Path):
    dest = tmp_path / "report.zip"
    reporter = Reporter(
        destination=dest,
        store=flight_service.store,
        image_reader=image_store,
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


def test_images(flight_service: Service, image_store: managed_images.Store, tmp_path: Path):
    dest = tmp_path / "report.zip"
    reporter = Reporter(
        destination=dest,
        store=flight_service.store,
        image_reader=image_store,
    )

    assert dest.exists(), "should have created the archive file at initialization"

    with lifespan.enter(reporter):
        while not flight_service.get().is_done:
            flight_service.advance()

    with zipfile.ZipFile(dest, mode="r") as archive:
        names = archive.namelist()

    image_names = [name for name in names if name.startswith("images/")]

    assert len(image_names) == 3, "should have three images, one for each placement"
