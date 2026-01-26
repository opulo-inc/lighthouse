# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.dogfood.app.managed_images import ImageSaver
from glimmer.dogfood.app.preflight import (
    boards,
    bottom_camera,
    feeders,
    fiducial,
    mechanical_home,
    primary_nozzle,
    review,
    secondary_nozzle,
    visual_home,
)

from .machine import Machine
from .repository import Repository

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
    preflight: Final[Repository]
    machine: Final[Machine]
    image_saver: Final[ImageSaver | None] = None

    def mechanical_home(self) -> mechanical_home.Service:
        self._check_current_step(mechanical_home.Check)
        return mechanical_home.Service(
            check=self.preflight.mechanical_home,
            machine=self.machine.mechanical_home,
            on_done=self._handle_step_done,
        )

    def visual_home(self) -> visual_home.Service:
        self._check_current_step(visual_home.Check)
        return visual_home.Service(
            check=self.preflight.visual_home,
            machine=self.machine.visual_home,
            image_saver=self.image_saver,
            on_done=self._handle_step_done,
        )

    def primary_nozzle(self) -> primary_nozzle.Service:
        self._check_current_step(primary_nozzle.Check)
        return primary_nozzle.Service(
            check=self.preflight.primary_nozzle,
            machine=self.machine.primary_nozzle,
            on_done=self._handle_step_done,
        )

    def bottom_camera(self) -> bottom_camera.Service:
        self._check_current_step(bottom_camera.Check)
        return bottom_camera.Service(
            check=self.preflight.bottom_camera,
            machine=self.machine.bottom_camera,
            image_saver=self.image_saver,
            on_done=self._handle_step_done,
        )

    def secondary_nozzle(self) -> secondary_nozzle.Service:
        self._check_current_step(secondary_nozzle.Check)
        return secondary_nozzle.Service(
            check=self.preflight.secondary_nozzle,
            machine=self.machine.secondary_nozzle,
            image_saver=self.image_saver,
            on_done=self._handle_step_done,
        )

    def feeders(self) -> feeders.Service:
        self._check_current_step(feeders.Check)
        return feeders.Service(
            check=self.preflight.feeders,
            job=self.preflight.job,
            machine=self.machine.feeders,
            on_done=self._handle_step_done,
        )

    def boards(self) -> boards.Service:
        self._check_current_step(boards.Check)
        return boards.Service(
            check=self.preflight.boards,
            job=self.preflight.job,
            machine=self.machine.boards,
            image_saver=self.image_saver,
            on_done=self._handle_step_done,
        )

    def fiducial(self) -> fiducial.Service:
        fid = self.boards().current_fiducial
        if not fid:
            raise StepNotCurrentError()
        return fid

    def review(self) -> review.Service:
        self._check_current_step(review.Check)
        return review.Service(
            check=self.preflight.review,
            machine=self.machine.review,
            on_done=self._handle_step_done,
        )

    def _handle_step_done(self):
        self.advance()

    def _check_current_step(self, step_type: type):
        preflight = self.preflight.get()
        step = preflight.current_step
        if not isinstance(step, step_type):
            raise StepNotCurrentError()

    def current_step(self) -> CheckService | None:
        preflight = self.preflight.get()
        step = preflight.current_step

        if step is None:
            return None

        match step:
            case mechanical_home.Check():
                return self.mechanical_home()

            case visual_home.Check():
                return self.visual_home()

            case primary_nozzle.Check():
                return self.primary_nozzle()

            case bottom_camera.Check():
                return self.bottom_camera()

            case secondary_nozzle.Check():
                return self.secondary_nozzle()

            case feeders.Check():
                return self.feeders()

            case boards.Check():
                return self.boards()

            case review.Check():
                return self.review()

    def start(self) -> CheckService:
        preflight = self.preflight.get()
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
        preflight = self.preflight.get()

        if preflight.try_complete():
            self.preflight.save()
            self.preflight.notify_done(preflight.outcome)
            return None

        current_step = self.current_step()

        if current_step is None:
            return None

        current_step.start()

        return current_step

    def cancel(self):
        preflight = self.preflight.get()
        preflight.cancel()
        self.preflight.save()
        self.preflight.notify_done(preflight.outcome)


class AlreadyStartedError(RuntimeError):
    pass


class StepNotCurrentError(RuntimeError):
    pass
