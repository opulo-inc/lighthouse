# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from glimmer.dogfood.app.managed_images import ImageSaver
from glimmer.dogfood.common.store import NotFoundError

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
from .model import Preflight
from .store import CheckStore, ISession, IStore, SavedEvent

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
    store: Final[IStore]
    machine: Final[Machine]
    image_saver: Final[ImageSaver | None] = None

    mechanical_home: mechanical_home.Service = field(init=False)
    visual_home: visual_home.Service = field(init=False)
    primary_nozzle: primary_nozzle.Service = field(init=False)
    bottom_camera: bottom_camera.Service = field(init=False)
    secondary_nozzle: secondary_nozzle.Service = field(init=False)
    feeders: feeders.Service = field(init=False)
    boards: boards.Service = field(init=False)
    review: review.Service = field(init=False)

    def __post_init__(self):
        self.mechanical_home = mechanical_home.Service(
            store=CheckStore(
                parent=self.store,
                type=mechanical_home.Check,
                getter=lambda p: p.mechanical_home,
            ),
            machine=self.machine.mechanical_home,
            on_done=self._handle_step_done,
        )
        self.visual_home = visual_home.Service(
            store=CheckStore(
                parent=self.store,
                type=visual_home.Check,
                getter=lambda p: p.visual_home,
            ),
            machine=self.machine.visual_home,
            image_saver=self.image_saver,
            on_done=self._handle_step_done,
        )
        self.primary_nozzle = primary_nozzle.Service(
            store=CheckStore(
                parent=self.store,
                type=primary_nozzle.Check,
                getter=lambda p: p.primary_nozzle,
            ),
            machine=self.machine.primary_nozzle,
            on_done=self._handle_step_done,
        )
        self.bottom_camera = bottom_camera.Service(
            store=CheckStore(
                parent=self.store,
                type=bottom_camera.Check,
                getter=lambda p: p.bottom_camera,
            ),
            machine=self.machine.bottom_camera,
            image_saver=self.image_saver,
            on_done=self._handle_step_done,
        )
        self.secondary_nozzle = secondary_nozzle.Service(
            store=CheckStore(
                parent=self.store,
                type=secondary_nozzle.Check,
                getter=lambda p: p.secondary_nozzle,
            ),
            machine=self.machine.secondary_nozzle,
            image_saver=self.image_saver,
            on_done=self._handle_step_done,
        )
        self.feeders = feeders.Service(
            store=CheckStore(
                parent=self.store,
                type=feeders.Check,
                getter=lambda p: p.feeders,
            ),
            machine=self.machine.feeders,
            on_done=self._handle_step_done,
        )
        self.boards = boards.Service(
            store=CheckStore(
                parent=self.store,
                type=boards.Check,
                getter=lambda p: p.boards,
            ),
            machine=self.machine.boards,
            image_saver=self.image_saver,
            on_done=self._handle_step_done,
        )
        self.review = review.Service(
            store=CheckStore(
                parent=self.store,
                type=review.Check,
                getter=lambda p: p.review,
            ),
            machine=self.machine.review,
            on_done=self._handle_step_done,
        )

    def get(self) -> Preflight:
        return self.store.preflight()

    def _handle_step_done(self):
        self.advance()

    def current_step(self) -> CheckService | None:
        try:
            preflight = self.store.preflight()
        except NotFoundError:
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
        with self.store.session() as session:
            current_step = session.preflight.current_step

            if not isinstance(current_step, mechanical_home.Check):
                raise AlreadyStartedError()

            if current_step.state != mechanical_home.State.INITIAL:
                raise AlreadyStartedError()

            service = self._advance_locked(session)

            if service is None:
                raise AlreadyStartedError()

        return service

    def advance(self) -> CheckService | None:
        with self.store.session() as session:
            self._advance_locked(session)

    def _advance_locked(self, session: ISession) -> CheckService | None:
        preflight = session.preflight

        if preflight.try_complete():
            session.save_preflight(SavedEvent(preflight=preflight))
            return None

        current_step = self.current_step()

        if current_step is None:
            return None

        current_step.start()
        session.save_preflight(SavedEvent(preflight=preflight, check=current_step.get()))

        return current_step

    def cancel(self):
        with self.store.session() as session:
            preflight = session.preflight
            preflight.cancel()
            session.save_preflight(SavedEvent(preflight=preflight))
