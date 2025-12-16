# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, override

from glimmer.dogfood.app.job.models import Job
from glimmer.dogfood.app.job.repository import IRepository as JobRepository
from glimmer.dogfood.app.preflight import (
    check_boards,
    check_bottom_camera,
    check_feeders,
    check_mechanical_home,
    check_primary_nozzle,
    check_secondary_nozzle,
    check_visual_home,
    review,
)

from .machine_services import IMachineServices
from .model import StepRecord


class IStepServiceFactory(Protocol):
    def __call__(self, step: StepRecord) -> object: ...


@dataclass
class StepServiceFactory(IStepServiceFactory):
    job_repository: JobRepository
    machine: IMachineServices

    @property
    def job(self) -> Job:
        return self.job_repository.get()

    @override
    def __call__(self, step: StepRecord):
        match step.name:
            case "check_mechanical_home":
                service = check_mechanical_home.CheckMechanicalHomeService(
                    machine=self.machine.for_check_mechanical_home(),
                )
                service.check.step_observer = step.create_observer()

                return service

            case "check_visual_home":
                service = check_visual_home.CheckVisualHomeService(
                    machine=self.machine.for_check_visual_home(),
                )
                service.check.step_observer = step.create_observer()

                return service

            case "check_primary_nozzle":
                service = check_primary_nozzle.CheckPrimaryNozzleService(
                    machine=self.machine.for_check_primary_nozzle(),
                )
                service.check.step_observer = step.create_observer()

                return service

            case "check_bottom_camera":
                service = check_bottom_camera.CheckBottomCameraService(
                    machine=self.machine.for_check_bottom_camera(),
                )
                service.check.step_observer = step.create_observer()

                return service

            case "check_secondary_nozzle":
                service = check_secondary_nozzle.CheckSecondaryNozzleService(
                    machine=self.machine.for_check_secondary_nozzle(),
                )
                service.check.step_observer = step.create_observer()

                return service

            case "check_feeders":
                service = check_feeders.CheckFeedersService.create(
                    feeders=self.job.feeders_for_preflight,
                    machine=self.machine.for_check_feeders(),
                )
                service.check.step_observer = step.create_observer()

                # Save feeder locations
                def handle_check_feeder_complete(check_feeder):
                    self.job_repository.save()

                service.on_check_feeder_complete.add_listener(handle_check_feeder_complete)

                return service

            case "check_boards":
                service = check_boards.CheckBoardsService.create(
                    boards=self.job.enabled_boards,
                    machine=self.machine.for_check_boards(),
                )
                service.check.step_observer = step.create_observer()

                # Save updated board positions
                def handle_check_board_complete(check_board):
                    self.job_repository.save()

                service.on_check_board_complete.add_listener(handle_check_board_complete)

                return service

            case "review":
                service = review.ReviewService.create(
                    job=self.job,
                    machine=self.machine.for_review(),
                )
                service.review.step_observer = step.create_observer()

                return service

            case _:
                msg = f"can't construct service for unknown step {step.name}"
                raise RuntimeError(msg)


@dataclass
class StepServiceStub:
    step: StepRecord

    def complete(self):
        self.step.complete()

    def skip(self):
        self.step.skip()


@dataclass
class StepServiceFactoryStub(IStepServiceFactory):
    @override
    def __call__(self, step):
        return StepServiceStub(step)
