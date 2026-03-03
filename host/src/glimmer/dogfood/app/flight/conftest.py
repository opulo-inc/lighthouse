# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

import pytest

from glimmer.dogfood.app import job
from glimmer.dogfood.app.job.models import Job
from glimmer.dogfood.app.managed_images import ImageSaverStub

from .machine import IMachine
from .machine_stub import MachineStubber
from .model import Board, Flight, LastActionType, Outcome, Placement
from .model.last_action import LastAction, LastActionComparable
from .service import Service
from .store import StoreStub


@pytest.fixture
def machine_stubber() -> MachineStubber:
    return MachineStubber()


@pytest.fixture
def machine(machine_stubber: MachineStubber) -> IMachine:
    return machine_stubber.machine


@pytest.fixture
def store(example_job: job.Job) -> StoreStub:
    store = StoreStub(
        job_=example_job,
        flight_=Flight(job=example_job),
    )
    return store


@pytest.fixture
def service(store: StoreStub, machine: IMachine, image_saver: ImageSaverStub) -> Service:
    return Service(
        store=store,
        machine=machine,
        image_saver=image_saver,
    )


@dataclass
class Helper:
    service: Service
    machine_stubber: MachineStubber
    store: StoreStub

    @property
    def machine(self) -> IMachine:
        return self.machine_stubber.machine

    @property
    def job(self) -> Job:
        return self.store.job()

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
    def photon1(self) -> job.Feeder:
        return self.store.job().feeders["photon:1"]

    @property
    def err_on_r1_feed(self) -> bool:
        return self.machine_stubber.err_on_feed == self.r1.part

    @err_on_r1_feed.setter
    def err_on_r1_feed(self, value: bool):
        self.machine_stubber.err_on_feed = self.r1.part if value else False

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
                if new == LastActionType.FLIGHT_DONE:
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
def h(service: Service, machine_stubber: MachineStubber, store: StoreStub) -> Helper:
    return Helper(service=service, machine_stubber=machine_stubber, store=store)
