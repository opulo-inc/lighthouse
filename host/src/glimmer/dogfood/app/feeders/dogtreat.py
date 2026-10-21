# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.result import Err, Ok, Result, is_err
from glimmer.dogfood.app.job import DogtreatFeeder, Feeder

from . import errors
from .types import FeedInfo, IDriver


@dataclass(kw_only=True, slots=True)
class DogtreatDriver(IDriver[DogtreatFeeder]):
    def _validate(self, feeder: DogtreatFeeder) -> Result[None, errors.FeederError]:
        if not feeder.is_enabled:
            return Err(errors.NotEnabledError(feeder.name))
        return Ok(None)

    @override
    def supports(self, feeder: Feeder) -> bool:
        return isinstance(feeder, DogtreatFeeder)

    @override
    def initialize(self, feeder):
        if is_err(validation_err := self._validate(feeder)):
            return validation_err

        return Ok(None)

    @override
    def feed(self, feeder: DogtreatFeeder):
        if is_err(validation_err := self._validate(feeder)):
            return validation_err

        if feeder.position is None:
            return Err(
                errors.InvalidConfigurationError(
                    feeder.name,
                    "pick position must be set",
                )
            )

        return Ok(
            FeedInfo(
                feeder_type=feeder.type,
                feeder_name=feeder.name,
                part=feeder.part or "unknown",
                nozzle=feeder.nozzle,
                pick_position=feeder.position,
                initial_rotation=feeder.initial_part_rotation,
            )
        )
