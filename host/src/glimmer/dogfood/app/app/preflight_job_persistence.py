# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.dogfood.app.job.repository import IRepository as JobRepository
from glimmer.dogfood.app.preflight.preflight.repository import PreflightRepository
from glimmer.dogfood.app.preflight.preflight.step_models import CheckBoard, CheckFeeder


# TODO: Maybe just incorporate this into PreflightRepository?
@dataclass
class PreflightJobPersistenceService:
    job_repository: Final[JobRepository]
    preflight_repository: Final[PreflightRepository]

    def __post_init__(self):
        self.preflight_repository.on_check_feeder_complete.add_listener(self.handle_check_feeder_complete)
        self.preflight_repository.on_check_board_complete.add_listener(self.handle_check_board_complete)

    def handle_check_feeder_complete(self, check_feeder: CheckFeeder):
        self.job_repository.save()

    def handle_check_board_complete(self, check_board: CheckBoard):
        self.job_repository.save()
