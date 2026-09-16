# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Final, Protocol

from glimmer.common.events import Emitter
from glimmer.dogfood.app import calibration as calpkg
from glimmer.dogfood.app import job as jobpkg
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.common import store as storepkg

from . import (
    boards,
    bottom_camera,
    feeders,
    mechanical_home,
    primary_nozzle,
    review,
    secondary_nozzle,
    visual_home,
)
from .errors import AlreadyStartedError
from .machine import Machine
from .model import IReader, IWriter, Outcome, Preflight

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


class RO(Protocol):
    job: Final[jobpkg.models.IReader]
    calibration: Final[calpkg.IReader]
    preflight: Final[IReader]


class RW(Protocol):
    job: Final[jobpkg.models.IWriter]
    calibration: Final[calpkg.IWriter]
    preflight: Final[IWriter]
    images: Final[managed_images.IWriter]


class IDatastore(storepkg.IDatastore[RO, RW], Protocol):
    pass


@dataclass(kw_only=True)
class Service:
    datastore: Final[IDatastore]
    machine: Final[Machine]
    on_changed: Final[Emitter[Preflight]]
    on_done: Final[Emitter[tuple[Preflight, Outcome]]]

    mechanical_home: mechanical_home.Service = field(init=False)
    visual_home: visual_home.Service = field(init=False)
    primary_nozzle: primary_nozzle.Service = field(init=False)
    bottom_camera: bottom_camera.Service = field(init=False)
    secondary_nozzle: secondary_nozzle.Service = field(init=False)
    feeders: feeders.Service = field(init=False)
    boards: boards.Service = field(init=False)
    review: review.Service = field(init=False)

    def __post_init__(self):
        def create_setter[T](attr: str):
            def set_and_return(preflight: Preflight, value: T) -> Preflight:
                setattr(preflight, attr, value)
                return preflight

            return set_and_return

        self.mechanical_home = mechanical_home.Service(
            datastore=_CheckDatastore[mechanical_home.Check](
                parent=self.datastore,
                getter=lambda preflight: preflight.mechanical_home,
                setter=create_setter("mechanical_home"),
            ),
            on_changed=Emitter(),
            on_done=Emitter(),
            machine=self.machine.mechanical_home,
        )
        self.mechanical_home.on_done(self._handle_step_done)

        self.visual_home = visual_home.Service(
            datastore=_CheckDatastore[visual_home.Check](
                parent=self.datastore,
                getter=lambda preflight: preflight.visual_home,
                setter=create_setter("visual_home"),
            ),
            on_changed=Emitter(),
            on_done=Emitter(),
            machine=self.machine.visual_home,
        )
        self.visual_home.on_done(self._handle_step_done)

        self.primary_nozzle = primary_nozzle.Service(
            datastore=_CheckDatastore[primary_nozzle.Check](
                parent=self.datastore,
                getter=lambda preflight: preflight.primary_nozzle,
                setter=create_setter("primary_nozzle"),
            ),
            on_changed=Emitter(),
            on_done=Emitter(),
            machine=self.machine.primary_nozzle,
        )
        self.primary_nozzle.on_done(self._handle_step_done)

        self.bottom_camera = bottom_camera.Service(
            datastore=_CheckDatastore[bottom_camera.Check](
                parent=self.datastore,
                getter=lambda preflight: preflight.bottom_camera,
                setter=create_setter("bottom_camera"),
            ),
            on_changed=Emitter(),
            on_done=Emitter(),
            machine=self.machine.bottom_camera,
        )
        self.bottom_camera.on_done(self._handle_step_done)

        self.secondary_nozzle = secondary_nozzle.Service(
            datastore=_CheckDatastore[secondary_nozzle.Check](
                parent=self.datastore,
                getter=lambda preflight: preflight.secondary_nozzle,
                setter=create_setter("secondary_nozzle"),
            ),
            on_changed=Emitter(),
            on_done=Emitter(),
            machine=self.machine.secondary_nozzle,
        )
        self.secondary_nozzle.on_done(self._handle_step_done)

        self.feeders = feeders.Service(
            datastore=_CheckDatastore[feeders.Check](
                parent=self.datastore,
                getter=lambda preflight: preflight.feeders,
                setter=create_setter("feeders"),
            ),
            on_changed=Emitter(),
            on_done=Emitter(),
            machine=self.machine.feeders,
        )
        self.feeders.on_done(self._handle_step_done)

        self.boards = boards.Service(
            datastore=_CheckDatastore[boards.Check](
                parent=self.datastore,
                getter=lambda preflight: preflight.boards,
                setter=create_setter("boards"),
            ),
            on_changed=Emitter(),
            on_done=Emitter(),
            machine=self.machine.boards,
        )
        self.boards.on_done(self._handle_step_done)

        self.review = review.Service(
            datastore=_CheckDatastore[review.Check](
                parent=self.datastore,
                getter=lambda preflight: preflight.review,
                setter=create_setter("review"),
            ),
            on_changed=Emitter(),
            on_done=Emitter(),
            machine=self.machine.review,
        )
        self.review.on_done(self._handle_step_done)

    def get(self) -> Preflight:
        with self.datastore.ro() as ds:
            return ds.preflight.get()

    def _handle_step_done(self, check: Any):
        self.advance()

    def current_step(self) -> CheckService | None:
        try:
            preflight = self.get()
        except storepkg.DoesNotExistError:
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
        with self.datastore.rw() as ds:
            preflight = ds.preflight.get()
            yield preflight
            ds.preflight.save(preflight)
            self.on_changed.emit(preflight)

    def start(self) -> CheckService:
        with self._mut() as preflight:
            current_step = preflight.current_step

            if not isinstance(current_step, mechanical_home.Check):
                raise AlreadyStartedError()

            if current_step.state != mechanical_home.State.INITIAL:
                raise AlreadyStartedError()

            service = self.advance()

            if service is None:
                raise AlreadyStartedError()

        return service

    def advance(self) -> CheckService | None:
        with self._mut() as preflight:
            if preflight.try_complete():
                self.on_done.emit((preflight, preflight.outcome))
                return None

            current_step = self.current_step()

            if current_step is None:
                return None

            current_step.start()

            return current_step

    def cancel(self):
        with self._mut() as preflight:
            preflight.cancel()
        self.on_done.emit((preflight, preflight.outcome))


@dataclass(frozen=True)
class _CheckRO[T]:
    job: Final[jobpkg.models.IReader]
    calibration: Final[calpkg.IReader]
    check: Final[storepkg.singleton.IReader[T]]


@dataclass(frozen=True)
class _CheckRW[T]:
    job: Final[jobpkg.models.IWriter]
    calibration: Final[calpkg.IWriter]
    check: Final[storepkg.singleton.IWriter[T]]
    images: Final[managed_images.IWriter]


@dataclass(frozen=True)
class _CheckDatastore[T]:
    parent: Final[IDatastore]
    getter: Final[Callable[[Preflight], T]]
    setter: Final[Callable[[Preflight, T], Preflight]]

    @contextmanager
    def ro(self) -> Generator[_CheckRO[T]]:
        with self.parent.ro() as ds:
            yield _CheckRO(
                job=ds.job,
                calibration=ds.calibration,
                check=storepkg.singleton.ChildReader(
                    parent=ds.preflight,
                    to_child=self.getter,
                ),
            )

    @contextmanager
    def rw(self) -> Generator[_CheckRW[T]]:
        with self.parent.rw() as ds:
            yield _CheckRW(
                job=ds.job,
                calibration=ds.calibration,
                images=ds.images,
                check=storepkg.singleton.ChildWriter(
                    parent=ds.preflight,
                    to_child=self.getter,
                    to_parent=self.setter,
                ),
            )
