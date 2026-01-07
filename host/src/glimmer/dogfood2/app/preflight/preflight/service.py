# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.dogfood2.app.common.image_publisher import IImagePublisher
from glimmer.dogfood2.app.job import Job
from glimmer.dogfood2.app.preflight import (
    boards,
    bottom_camera,
    feeders,
    mechanical_home,
    primary_nozzle,
    review,
    secondary_nozzle,
    visual_home,
)

from .machine_services import IMachineServices
from .model import Preflight, StepRecord
from .repository import Repository

type Step = (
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
class Service(ChangeNotifier):
    job: Final[Job]
    machine: Final[IMachineServices]
    image_publisher: Final[IImagePublisher | None]
    preflight_repository: Final[Repository]

    _last_step_record: StepRecord | None = field(init=False, default=None, repr=False)
    _last_step_service: Step | None = field(init=False, default=None, repr=False)

    @property
    def preflight(self) -> Preflight:
        return self.preflight_repository.get()

    def current_step(self) -> Step | None:
        step = self.preflight.current_step

        if step is None:
            return None

        # Don't unnecessarily re-create services.
        if step is self._last_step_record:
            return self._last_step_service

        service = self._create_step_service(step)

        self._last_step_record = step
        self._last_step_service = service

        return service

    def _create_step_service(self, step: StepRecord) -> Step:
        match step.name:
            case "check_mechanical_home":
                service = mechanical_home.Service(
                    repository=self.repository.for_check_mechanical_home(),
                    machine=self.machine.for_check_mechanical_home(),
                )
                # TODO: Move ths into preflight
                # step.observe(service.check)
                return service

            case "check_visual_home":
                service = visual_home.Service(
                    machine=self.machine.for_check_visual_home(),
                    image_publisher=self.image_publisher,
                )
                step.observe(service.check)
                return service

            case "check_primary_nozzle":
                service = primary_nozzle.Service(
                    machine=self.machine.for_check_primary_nozzle(),
                )
                step.observe(service.check)
                return service

            case "check_bottom_camera":
                service = bottom_camera.Service(
                    machine=self.machine.for_check_bottom_camera(),
                    image_publisher=self.image_publisher,
                )
                step.observe(service.check)
                return service

            case "check_secondary_nozzle":
                service = secondary_nozzle.Service(
                    machine=self.machine.for_check_secondary_nozzle(),
                    image_publisher=self.image_publisher,
                )
                step.observe(service.check)
                return service

            case "check_feeders":
                service = feeders.Service(
                    machine=self.machine.for_check_feeders(),
                )
                step.observe(service.check)
                return service

            case "check_boards":
                service = boards.Service.create(
                    boards=self.job.enabled_boards,
                    machine=self.machine.for_check_boards(),
                    image_publisher=self.image_publisher,
                )
                step.observe(service.check)
                return service

            case "review":
                service = review.Service.create(
                    job=self.job,
                    machine=self.machine.for_review(),
                )
                step.observe(service.review)
                return service

            case _:
                msg = f"can't construct service for unknown step {step.name}"
                raise TypeError(msg)

    @notify_listeners
    def cancel(self):
        self.preflight.cancel()
