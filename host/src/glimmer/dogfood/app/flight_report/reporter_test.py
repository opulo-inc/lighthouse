# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from glimmer.common import lifespan
from glimmer.common.result import is_ok
from glimmer.dogfood.app import feeders, flight, job, managed_images, settings
from glimmer.dogfood.app.flight import BoardState, LastActionType, PlacementState, Service

from .reporter import Reporter
from .schema import BoardUpdated, Entry, FlightUpdated, PlacementUpdated


@pytest.fixture
def machine_stubber(photonio_stub) -> flight.MachineStubber:
    return flight.MachineStubber(photonio=photonio_stub)


@pytest.fixture
def flight_machine(machine_stubber: flight.MachineStubber) -> flight.IMachine:
    return machine_stubber.machine


@pytest.fixture
def image_store(tmp_path) -> managed_images.Store:
    root = tmp_path / "managed-images"
    root.mkdir(parents=True)
    return managed_images.Store(root_path=root, max_in_memory=0)


@pytest.fixture
def flight_service(
    job_service: job.Service,
    feeders_service: feeders.Service,
    flight_machine: flight.IMachine,
    image_store: managed_images.Store,
) -> flight.Service:
    # TODO: I Don't like this it should be a separate helper
    for feeder in feeders_service.photon.list():
        feeders_service.photon.check_presence(feeder.name)
        assert is_ok(feeders_service.photon.confirm(feeder.name))

    return flight.Service(
        job=job_service,
        feeders=feeders_service,
        machine=flight_machine,
        images=image_store,
    )


@pytest.fixture
def reporter(
    tmp_path: Path,
    flight_service: Service,
    image_store: managed_images.Store,
    job_service: job.Service,
    settings_service: settings.Service,
    feeders_service: feeders.Service,
) -> Reporter:
    dest = tmp_path / "report.zip"
    return Reporter(
        destination=dest,
        settings=settings_service,
        job=job_service,
        flight=flight_service,
        images=image_store,
        feeders=feeders_service,
    )


def test_basic(
    reporter: Reporter,
    flight_service: Service,
):
    dest = reporter.destination
    assert isinstance(dest, Path)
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
        assert "settings.initial.toml" in archive.namelist()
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


def test_images(reporter: Reporter, flight_service: Service):
    dest = reporter.destination
    assert isinstance(dest, Path)
    assert dest.exists(), "should have created the archive file at initialization"

    with lifespan.enter(reporter):
        while not flight_service.get().is_done:
            flight_service.advance()

    d1 = flight_service.get().boards["ring-light"].placements["D1"]
    print(d1.feed_result)
    assert d1.was_placed

    with zipfile.ZipFile(dest, mode="r") as archive:
        names = archive.namelist()

    image_names = [name for name in names if name.startswith("images/")]

    assert len(image_names) == 3, "should have three images, one for each placement"
