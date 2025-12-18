# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.events import Emitter
from glimmer.dogfood.app.common.image_publisher import IImagePublisher
from glimmer.dogfood.app.job import IRepository as JobRepository
from glimmer.dogfood.app.job import Job

from .machine_services import IMachineServices
from .model import Preflight, StepRecord
from .persistence_services import PreflightJobPersistenceService
from .service_events import IPreflightServiceEvents
from .step_models import CheckBoard, CheckFeeder
from .step_services import CheckBoardsService, CheckFeedersService, StepService, create_step_service


@dataclass(kw_only=True)
class PreflightService(ChangeNotifier, IPreflightServiceEvents):
    job: Final[Job]
    machine: Final[IMachineServices]
    image_publisher: Final[IImagePublisher | None]

    preflight: Final[Preflight] = field(default_factory=Preflight)

    on_check_feeder_complete: Emitter[CheckFeeder] = field(init=False, repr=False, default_factory=Emitter)
    on_check_board_complete: Emitter[CheckBoard] = field(init=False, repr=False, default_factory=Emitter)

    _last_step_record: StepRecord | None = field(init=False, default=None, repr=False)
    _last_step_service: StepService | None = field(init=False, default=None, repr=False)

    @classmethod
    def create(
        cls,
        *,
        job: Job,
        machine: IMachineServices,
        image_publisher: IImagePublisher | None = None,
    ):
        preflight = Preflight()

        return cls(
            job=job,
            machine=machine,
            preflight=preflight,
            image_publisher=image_publisher,
        )

    @classmethod
    def create_with_persistence(
        cls,
        *,
        job_repository: JobRepository,
        machine: IMachineServices,
        image_publisher: IImagePublisher | None = None,
    ):
        service = cls.create(
            job=job_repository.get(),
            machine=machine,
            image_publisher=image_publisher,
        )
        PreflightJobPersistenceService(
            job_repository=job_repository,
            preflight_service=service,
        )
        return service

    def current_step_service(self) -> StepService | None:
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

    def _create_step_service(self, step: StepRecord) -> StepService:
        service = create_step_service(
            step=step,
            machine=self.machine,
            job=self.job,
            image_publisher=self.image_publisher,
        )

        match service:
            case CheckBoardsService():
                service.check.on_check_board_complete.add_listener(self.on_check_board_complete.fire)
            case CheckFeedersService():
                service.check.on_check_feeder_complete.add_listener(self.on_check_feeder_complete.fire)
            case _:
                pass

        return service

    @notify_listeners
    def cancel(self):
        self.preflight.cancel()
