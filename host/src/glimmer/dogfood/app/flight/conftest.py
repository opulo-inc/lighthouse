# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

import pytest

from glimmer.common.result import unwrap
from glimmer.dogfood.app import feeders, job, managed_images

from .machine import IMachine
from .machine_stub import MachineStubber
from .model import Board, Flight, LastActionType, Outcome, Placement
from .model.last_action import LastAction, LastActionComparable
from .service import IStore, Service


@pytest.fixture
def machine_stubber(photonio_stub) -> MachineStubber:
    return MachineStubber(photonio=photonio_stub)


@pytest.fixture
def machine(machine_stubber: MachineStubber) -> IMachine:
    return machine_stubber.machine


@pytest.fixture
def service(
    job_service: job.Service,
    feeders_service: feeders.Service,
    image_saver: managed_images.WriterStub,
    machine: IMachine,
) -> Service:
    for feeder in feeders_service.photon.list():
        feeder.is_present = True
        feeders_service.photon.confirm(feeder.name)
        assert feeder.is_ready, f"expected feeder {feeder.name} to be ready, it's not. {feeder.validation_errors=}"

    return Service(
        job=job_service,
        feeders=feeders_service,
        machine=machine,
        images=image_saver,
    )


@dataclass
class Helper:
    service: Service
    machine_stubber: MachineStubber

    job_changed_count: int = field(init=False, default=0)

    def __post_init__(self):
        def handle_job_saved(_):
            self.job_changed_count += 1

        self.service.job.on_changed(handle_job_saved)

    @property
    def machine(self) -> IMachine:
        return self.machine_stubber.machine

    @property
    def store(self) -> IStore:
        return self.service.store

    @property
    def job(self) -> job.Job:
        return self.service.job.get()

    @property
    def flight(self) -> Flight:
        return self.service.get()

    @property
    def placement_names(self) -> list[str]:
        return list(self.ring_light.placements.keys())

    @property
    def ring_light(self) -> Board:
        return self.flight.boards["ring-light"]

    @property
    def r1(self) -> Placement:
        return self.flight.boards["ring-light"].placements["R1"]

    @property
    def u1(self) -> Placement:
        return self.flight.boards["ring-light"].placements["U1"]

    @property
    def d1(self) -> Placement:
        return self.flight.boards["ring-light"].placements["D1"]

    @property
    def photon1(self) -> feeders.Feeder:
        return self.service.feeders.photon.feeders["photon:1"]

    @property
    def r1_feeder(self) -> feeders.PhotonFeeder:
        feeder = unwrap(self.service.feeders.feeder_for_part(self.r1.part.name))
        assert isinstance(feeder, feeders.PhotonFeeder), "R1 feeder should be a PhotonFeeder"
        return feeder

    @property
    def err_on_r1_feed(self) -> bool:
        return self.machine_stubber.err_on_photon_feed == self.r1_feeder.address

    @err_on_r1_feed.setter
    def err_on_r1_feed(self, value: bool):
        assert self.r1_feeder.address is not None, "R1 feeder should have an address"
        self.machine_stubber.err_on_photon_feed = self.r1_feeder.address if value else False

    @property
    def err_on_r1_pick(self) -> bool:
        return self.machine_stubber.err_on_pick == self.r1.part

    @err_on_r1_pick.setter
    def err_on_r1_pick(self, value: bool):
        self.machine_stubber.err_on_pick = self.r1.part if value else False

    @property
    def err_on_r1_align(self) -> bool:
        return self.machine_stubber.err_on_align == self.r1.part

    @err_on_r1_align.setter
    def err_on_r1_align(self, value: bool):
        self.machine_stubber.err_on_align = self.r1.part if value else False

    def advance(self) -> LastAction | None:
        return self.service.advance().last_action

    def advance_until(self, *actions: LastActionComparable) -> None:
        while new := self.advance():
            for action in actions:
                if new == action:
                    return
                if new == LastActionType.DONE:
                    msg = f"flight completed before reaching {action!r}"
                    raise AssertionError(msg)

    def advance_until_finished(self) -> Flight:
        self.advance_until(LastActionType.FINISHED_FLIGHT)
        return self.flight

    def assert_partially_completed(self):
        assert self.flight.outcome == Outcome.PARTIALLY_COMPLETED, (
            "flight should be partially completed due to failed placement"
        )

    def assert_completed(self):
        assert self.flight.outcome == Outcome.COMPLETED

    def advance_until_r1(self, *actions: LastActionType) -> Placement:
        self.advance_until(*((action, "ring-light", "R1") for action in actions))
        return self.r1

    def advance_until_r1_fed(self):
        return self.advance_until_r1(LastActionType.FED, LastActionType.FEED_FAILED)

    def advance_until_r1_picked(self):
        return self.advance_until_r1(LastActionType.PICKED, LastActionType.PICK_FAILED)

    def advance_until_r1_aligned(self):
        return self.advance_until_r1(LastActionType.ALIGNED, LastActionType.ALIGN_FAILED)

    def advance_until_r1_placed(self):
        return self.advance_until_r1(LastActionType.PLACED)


@pytest.fixture
def h(service: Service, machine_stubber: MachineStubber) -> Helper:
    return Helper(service=service, machine_stubber=machine_stubber)
