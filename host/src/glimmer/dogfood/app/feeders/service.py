# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Final, override

from glimmer.common.result import Err, Ok, Result
from glimmer.dogfood.app.job import Feeder

from . import errors
from .types import IDriver, IService


@dataclass(kw_only=True, slots=True)
class Service(IService):
    drivers: Final[Sequence[IDriver]]

    @classmethod
    def create(cls, drivers: Iterable[IDriver]) -> Service:
        return cls(drivers=list(drivers))

    def _get_driver(self, feeder: Feeder) -> Result[IDriver, errors.NoDriverError]:
        for driver in self.drivers:
            if driver.supports(feeder):
                return Ok(driver)

        return Err(errors.NoDriverError(feeder.name, feeder.type))

    @override
    def initialize_all(self, feeders):
        return [(feeder, self.initialize(feeder)) for feeder in feeders]

    @override
    def initialize(self, feeder):
        match self._get_driver(feeder):
            case Err() as err:
                return err
            case Ok(driver):
                return driver.initialize(feeder)

    @override
    def feed(self, feeder):
        match self._get_driver(feeder):
            case Err() as err:
                return err
            case Ok(driver):
                return driver.feed(feeder)
