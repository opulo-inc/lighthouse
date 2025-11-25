# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.dogfood.app.job import IRepository as JobRepository

from .machine_services import IMachineServices
from .model import Preflight
from .service import PreflightService
from .step_services import StepServiceFactory


def create_preflight_service(
    job_repository: JobRepository,
    machine_services: IMachineServices,
    preflight: Preflight | None = None,
):
    if preflight is None:
        preflight = Preflight()

    step_service_factory = StepServiceFactory(
        job_repository=job_repository,
        machine=machine_services,
    )

    service = PreflightService(
        preflight=preflight,
        step_service_factory=step_service_factory,
    )

    return service
