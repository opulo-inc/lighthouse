# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.dogfood2.app.common.image_publisher import IImagePublisher
from glimmer.dogfood2.app.job.models import Job
from glimmer.dogfood2.app.preflight.check_boards import CheckBoardsService
from glimmer.dogfood2.app.preflight.check_bottom_camera import CheckBottomCameraService
from glimmer.dogfood2.app.preflight.check_feeders import CheckFeedersService
from glimmer.dogfood2.app.preflight.check_mechanical_home import CheckMechanicalHomeService
from glimmer.dogfood2.app.preflight.check_primary_nozzle import CheckPrimaryNozzleService
from glimmer.dogfood2.app.preflight.check_secondary_nozzle import CheckSecondaryNozzleService
from glimmer.dogfood2.app.preflight.check_visual_home import CheckVisualHomeService
from glimmer.dogfood2.app.preflight.review import ReviewService

from .machine_services import IMachineServices
from .model import StepRecord
from .repository import PreflightRepository
from .step_models import CheckMechanicalHome

__all__ = [
    "CheckBoardsService",
    "CheckBottomCameraService",
    "CheckFeedersService",
    "CheckMechanicalHomeService",
    "CheckPrimaryNozzleService",
    "CheckSecondaryNozzleService",
    "CheckVisualHomeService",
    "ReviewService",
    "StepService",
    "create_step_service",
]

type StepService = (
    CheckMechanicalHomeService
    | CheckVisualHomeService
    | CheckPrimaryNozzleService
    | CheckBottomCameraService
    | CheckSecondaryNozzleService
    | CheckFeedersService
    | CheckBoardsService
    | ReviewService
)


def create_step_service(
    *,
    preflight_repository: PreflightRepository,
    step: StepRecord,
    machine: IMachineServices,
    job: Job,
    image_publisher: IImagePublisher | None = None,
) -> StepService:
    match step.name:
        case "check_mechanical_home":
            service = CheckMechanicalHomeService(
                repository=preflight_repository.for_check_mechanical_home(),
                machine=machine.for_check_mechanical_home(),
            )
            # TODO: Move ths into preflight
            # step.observe(service.check)
            return service

        case "check_visual_home":
            service = CheckVisualHomeService(
                machine=machine.for_check_visual_home(),
                image_publisher=image_publisher,
            )
            step.observe(service.check)
            return service

        case "check_primary_nozzle":
            service = CheckPrimaryNozzleService(
                machine=machine.for_check_primary_nozzle(),
            )
            step.observe(service.check)
            return service

        case "check_bottom_camera":
            service = CheckBottomCameraService(
                machine=machine.for_check_bottom_camera(),
                image_publisher=image_publisher,
            )
            step.observe(service.check)
            return service

        case "check_secondary_nozzle":
            service = CheckSecondaryNozzleService(
                machine=machine.for_check_secondary_nozzle(),
                image_publisher=image_publisher,
            )
            step.observe(service.check)
            return service

        case "check_feeders":
            service = CheckFeedersService.create(
                feeders=job.feeders_for_preflight,
                machine=machine.for_check_feeders(),
            )
            step.observe(service.check)
            return service

        case "check_boards":
            service = CheckBoardsService.create(
                boards=job.enabled_boards,
                machine=machine.for_check_boards(),
                image_publisher=image_publisher,
            )
            step.observe(service.check)
            return service

        case "review":
            service = ReviewService.create(
                job=job,
                machine=machine.for_review(),
            )
            step.observe(service.review)
            return service

        case _:
            msg = f"can't construct service for unknown step {step.name}"
            raise TypeError(msg)
