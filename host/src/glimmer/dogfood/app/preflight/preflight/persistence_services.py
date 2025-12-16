# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.dogfood.app.job.repository import IRepository as JobRepository

from .service_events import IPreflightServiceEvents
from .step_models import CheckBoard, CheckFeeder


@dataclass
class PreflightJobPersistenceService:
    job_repository: Final[JobRepository]
    preflight_service: Final[IPreflightServiceEvents]

    def __post_init__(self):
        self.preflight_service.on_check_feeder_complete.add_listener(self.handle_check_feeder_complete)
        self.preflight_service.on_check_board_complete.add_listener(self.handle_check_board_complete)

    def handle_check_feeder_complete(self, check_feeder: CheckFeeder):
        self.job_repository.save()

    def handle_check_board_complete(self, check_board: CheckBoard):
        self.job_repository.save()
