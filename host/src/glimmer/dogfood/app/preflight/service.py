# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from glimmer.dogfood.app import managed_images
from glimmer.dogfood.common import datastore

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
from ._check_store import create_check_store
from .errors import AlreadyStartedError
from .machine import Machine
from .model import Preflight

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


@dataclass(kw_only=True)
class Service:
    store: Final[datastore.IDatastore]
    image_writer: Final[managed_images.IWriter]
    machine: Final[Machine]

    mechanical_home: mechanical_home.Service = field(init=False)
    visual_home: visual_home.Service = field(init=False)
    primary_nozzle: primary_nozzle.Service = field(init=False)
    bottom_camera: bottom_camera.Service = field(init=False)
    secondary_nozzle: secondary_nozzle.Service = field(init=False)
    feeders: feeders.Service = field(init=False)
    boards: boards.Service = field(init=False)
    review: review.Service = field(init=False)

    _check_store: datastore.Hookable = field(init=False)

    def __post_init__(self):
        self._check_store = create_check_store(self.store)

        self.mechanical_home = mechanical_home.Service(
            store=self._check_store,
            machine=self.machine.mechanical_home,
            on_done=self._handle_step_done,
        )
        self.visual_home = visual_home.Service(
            store=self._check_store,
            image_writer=self.image_writer,
            machine=self.machine.visual_home,
            on_done=self._handle_step_done,
        )
        self.primary_nozzle = primary_nozzle.Service(
            store=self._check_store,
            machine=self.machine.primary_nozzle,
            on_done=self._handle_step_done,
        )
        self.bottom_camera = bottom_camera.Service(
            store=self._check_store,
            image_writer=self.image_writer,
            machine=self.machine.bottom_camera,
            on_done=self._handle_step_done,
        )
        self.secondary_nozzle = secondary_nozzle.Service(
            store=self._check_store,
            image_writer=self.image_writer,
            machine=self.machine.secondary_nozzle,
            on_done=self._handle_step_done,
        )
        self.feeders = feeders.Service(
            store=self._check_store,
            machine=self.machine.feeders,
            on_done=self._handle_step_done,
        )
        self.boards = boards.Service(
            store=self._check_store,
            image_writer=self.image_writer,
            machine=self.machine.boards,
            on_done=self._handle_step_done,
        )
        self.review = review.Service(
            store=self._check_store,
            machine=self.machine.review,
            on_done=self._handle_step_done,
        )

    def get(self) -> Preflight:
        with self.store.reader() as s:
            return s.get(Preflight)

    def _handle_step_done(self):
        self.advance()

    def current_step(self) -> CheckService | None:
        try:
            preflight = self.get()
        except datastore.DoesNotExistError:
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

    def start(self) -> CheckService:
        with self.store.writer() as s:
            preflight = s.get(Preflight)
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
        with self.store.writer() as s:
            preflight = s.get(Preflight)

            if preflight.try_complete():
                s.save(preflight)
                return None

            current_step = self.current_step()

            if current_step is None:
                return None

            current_step.start()
            s.save(preflight)

            return current_step

    def cancel(self):
        with self.store.writer() as s:
            preflight = s.get(Preflight)
            preflight.cancel()
            s.save(preflight)
