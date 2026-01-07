# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.dogfood2.app.common.image_publisher import IImagePublisher
from glimmer.dogfood2.app.job import Job

from .machine_services import IMachineServices
from .model import Preflight, StepRecord
from .repository import PreflightRepository
from .step_services import StepService, create_step_service


@dataclass(kw_only=True)
class PreflightService(ChangeNotifier):
    job: Final[Job]
    machine: Final[IMachineServices]
    image_publisher: Final[IImagePublisher | None]
    preflight_repository: Final[PreflightRepository]

    _last_step_record: StepRecord | None = field(init=False, default=None, repr=False)
    _last_step_service: StepService | None = field(init=False, default=None, repr=False)

    @property
    def preflight(self) -> Preflight:
        return self.preflight_repository.get()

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
            preflight_repository=self.preflight_repository,
            step=step,
            machine=self.machine,
            job=self.job,
            image_publisher=self.image_publisher,
        )
        return service

    @notify_listeners
    def cancel(self):
        self.preflight.cancel()
