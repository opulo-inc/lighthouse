# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.common.statemachine import InvalidStateError
from glimmer.dogfood.app import job as jobpkg
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app import settings as settingspkg
from glimmer.dogfood.app.checks import bottom_camera, mechanical_home, primary_nozzle, secondary_nozzle, visual_home
from glimmer.dogfood.common import store

from . import (
    boards,
    feeders,
    review,
)
from .machine import Machine
from .model import Outcome, Preflight

type CheckService = (
    boards.Service
    | bottom_camera.Service
    | feeders.Service
    | mechanical_home.Service
    | primary_nozzle.Service
    | review.Service
    | secondary_nozzle.Service
    | visual_home.Service
)


type IStore = store.singleton.IStore[Preflight]


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Preflight]]

    def get(self) -> Preflight: ...

    mechanical_home: Final[mechanical_home.IReadOnlyService]
    visual_home: Final[visual_home.IReadOnlyService]
    primary_nozzle: Final[primary_nozzle.IReadOnlyService]
    bottom_camera: Final[bottom_camera.IReadOnlyService]
    secondary_nozzle: Final[secondary_nozzle.IReadOnlyService]
    feeders: Final[feeders.IReadOnlyService]
    boards: Final[boards.IReadOnlyService]
    review: Final[review.IReadOnlyService]


@dataclass(kw_only=True)
class Service:
    settings: Final[settingspkg.Service]
    machine: Final[Machine]
    job: Final[jobpkg.Service]
    images: Final[managed_images.IWriter]
    store: Final[IStore] = field(repr=False, default_factory=store.singleton.MemoryStore[Preflight])

    on_changed: Final[Emitter[Preflight]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Preflight, Outcome]] = field(default_factory=Emitter)

    mechanical_home: mechanical_home.Service = field(init=False)
    visual_home: visual_home.Service = field(init=False)
    primary_nozzle: primary_nozzle.Service = field(init=False)
    bottom_camera: bottom_camera.Service = field(init=False)
    secondary_nozzle: secondary_nozzle.Service = field(init=False)
    feeders: feeders.Service = field(init=False)
    boards: boards.Service = field(init=False)
    review: review.Service = field(init=False)

    def __post_init__(self):
        def _handle_step_done(check: Any):
            self.advance()

        self.mechanical_home = mechanical_home.Service(
            store=store.singleton.ChildStore(
                parent=self.store,
                to_child=lambda preflight: preflight.mechanical_home,
                to_parent=lambda preflight, check: setattr(preflight, "mechanical_home", check),
            ),
            machine=self.machine.mechanical_home,
        )
        self.mechanical_home.on_done(_handle_step_done)

        self.visual_home = visual_home.Service(
            store=store.singleton.ChildStore(
                parent=self.store,
                to_child=lambda preflight: preflight.visual_home,
                to_parent=lambda preflight, check: setattr(preflight, "visual_home", check),
            ),
            machine=self.machine.visual_home,
            settings=self.settings,
            images=self.images,
        )
        self.visual_home.on_done(_handle_step_done)

        self.primary_nozzle = primary_nozzle.Service(
            store=store.singleton.ChildStore(
                parent=self.store,
                to_child=lambda preflight: preflight.primary_nozzle,
                to_parent=lambda preflight, check: setattr(preflight, "primary_nozzle", check),
            ),
            machine=self.machine.primary_nozzle,
            settings=self.settings,
        )
        self.primary_nozzle.on_done(_handle_step_done)

        self.bottom_camera = bottom_camera.Service(
            store=store.singleton.ChildStore(
                parent=self.store,
                to_child=lambda preflight: preflight.bottom_camera,
                to_parent=lambda preflight, check: setattr(preflight, "bottom_camera", check),
            ),
            machine=self.machine.bottom_camera,
            settings=self.settings,
            images=self.images,
        )
        self.bottom_camera.on_done(_handle_step_done)

        self.secondary_nozzle = secondary_nozzle.Service(
            store=store.singleton.ChildStore(
                parent=self.store,
                to_child=lambda preflight: preflight.secondary_nozzle,
                to_parent=lambda preflight, check: setattr(preflight, "secondary_nozzle", check),
            ),
            machine=self.machine.secondary_nozzle,
            settings=self.settings,
            images=self.images,
        )
        self.secondary_nozzle.on_done(_handle_step_done)

        self.feeders = feeders.Service(
            store=store.singleton.ChildStore(
                parent=self.store,
                to_child=lambda preflight: preflight.feeders,
                to_parent=lambda preflight, check: setattr(preflight, "feeders", check),
            ),
            machine=self.machine.feeders,
            job=self.job,
        )
        self.feeders.on_done(_handle_step_done)

        self.boards = boards.Service(
            store=store.singleton.ChildStore(
                parent=self.store,
                to_child=lambda preflight: preflight.boards,
                to_parent=lambda preflight, check: setattr(preflight, "boards", check),
            ),
            machine=self.machine.boards,
            images=self.images,
            job=self.job,
        )
        self.boards.on_done(_handle_step_done)

        self.review = review.Service(
            store=store.singleton.ChildStore(
                parent=self.store,
                to_child=lambda preflight: preflight.review,
                to_parent=lambda preflight, check: setattr(preflight, "review", check),
            ),
            machine=self.machine.review,
            settings=self.settings,
        )
        self.review.on_done(_handle_step_done)

    def get(self) -> Preflight:
        return self.store.get()

    def current_step(self) -> CheckService | None:
        try:
            preflight = self.get()
        except store.DoesNotExistError:
            return None

        step = preflight.current_step

        if step is None:
            return None

        match step:
            case mechanical_home.Check():
                return self.mechanical_home

            case visual_home.Check():
                return self.visual_home

            case primary_nozzle.Check():
                return self.primary_nozzle

            case bottom_camera.Check():
                return self.bottom_camera

            case secondary_nozzle.Check():
                return self.secondary_nozzle

            case feeders.Check():
                return self.feeders

            case boards.Check():
                return self.boards

            case review.Check():
                return self.review

    @contextmanager
    def _mut(self):
        preflight = self.get()
        yield preflight
        self.store.save(preflight)
        self.on_changed.emit(preflight)

    def setup(self):
        job = self.job.get()
        preflight = Preflight(job=job)
        self.store.save(preflight)
        self.on_changed.emit(preflight)

    def start(self) -> CheckService:
        with self._mut() as preflight:
            current_step = preflight.current_step

            if not isinstance(current_step, mechanical_home.Check):
                msg = f"expected first step to be mechanical_home, got {type(current_step)!r}"
                raise InvalidStateError(msg)

            if current_step.state != mechanical_home.State.INITIAL:
                msg = f"expected first step to be in the initial state, got {current_step.state}"
                raise InvalidStateError(msg)

            service = self.advance()

            if service is None:
                msg = "no steps left"
                raise InvalidStateError(msg)

        return service

    def advance(self) -> CheckService | None:
        with self._mut() as preflight:
            if preflight.try_complete():
                self.on_done.emit(preflight, preflight.outcome)
                return None

            current_step = self.current_step()

            if current_step is None:
                return None

            current_step.start()

            return current_step

    def cancel(self):
        with self._mut() as preflight:
            preflight.cancel()
        self.on_done.emit(preflight, preflight.outcome)
