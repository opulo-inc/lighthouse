# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, override

from glimmer.dogfood.app.job.models import Job
from glimmer.dogfood.app.job.repository import IRepository as JobRepository
from glimmer.dogfood.app.preflight import check_feeders, check_mechanical_home, check_visual_home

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
                model = check_mechanical_home.CheckMechanicalHome()
                model.step_observer = step.create_observer()

                service = check_mechanical_home.CheckMechanicalHomeService(
                    check_mechanical_home=model,
                    machine=self.machine.for_check_mechanical_home(),
                )

                return service

            case "check_visual_home":
                model = check_visual_home.CheckVisualHome()
                model.step_observer = step.create_observer()

                service = check_visual_home.CheckVisualHomeService(
                    check_visual_home=model,
                    machine=self.machine.for_check_visual_home(),
                )

                return service

            case "check_primary_nozzle":
                service = StepServiceStub(step)
                return service

            case "check_bottom_camera":
                service = StepServiceStub(step)
                return service

            case "check_secondary_nozzle":
                service = StepServiceStub(step)
                return service

            case "check_feeders":
                model = check_feeders.CheckFeeders.create(
                    self.job.feeders_for_preflight,
                )
                model.step_observer = step.create_observer()

                service = check_feeders.CheckFeedersService(
                    machine=self.machine.for_check_feeders(),
                    check_feeders=model,
                )

                # Save feeder locations
                def handle_check_feeder_complete(check_feeder):
                    self.job_repository.save()

                service.on_check_feeder_complete.add_listener(handle_check_feeder_complete)

                return service

            case "check_boards":
                service = StepServiceStub(step)
                return service

            case "review":
                service = StepServiceStub(step)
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
