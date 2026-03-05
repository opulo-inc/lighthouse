# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar, override

from glimmer.common.result import Err, Ok, Result, is_err
from glimmer.dogfood.app.job import Feeder

from . import errors
from .types import FeedInfo, IDriver


@dataclass(kw_only=True, slots=True)
class DogtreatDriver(IDriver):
    type: ClassVar[str] = "dogtreat"

    def _validate(self, feeder: Feeder) -> Result[None, errors.FeederError]:
        if not feeder.is_enabled:
            return Err(errors.NotEnabledError(feeder.name))

        if feeder.type != "dogtreat":
            return Err(
                errors.NotSupportedError(
                    feeder.name,
                    feeder.type,
                    "dogtreat",
                )
            )

        return Ok(None)

    @override
    def initialize(self, feeder):
        if is_err(validation_err := self._validate(feeder)):
            return validation_err

        return Ok(None)

    @override
    def feed(self, feeder: Feeder):
        if is_err(validation_err := self._validate(feeder)):
            return validation_err

        if feeder.pick_position is None:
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
                pick_position=feeder.pick_position,
                initial_rotation=feeder.initial_part_rotation,
            )
        )
