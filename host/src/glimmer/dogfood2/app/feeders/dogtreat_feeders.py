# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass, field, replace
from typing import ClassVar, override

from glimmer.common.geometry import Vec3
from glimmer.common.result import Err, Ok

from .feeder_service import BaseFeederService
from .values import FedPart, FeederInfo, NoFeederForPartError


@dataclass
class DogtreatFeeders(BaseFeederService):
    feeder_type: ClassVar[str] = "dogtreat"

    feeders: dict[str, FeederInfo] = field(default_factory=dict)

    # Queries

    @override
    def has_feeder(self, feeder_name: str) -> bool:
        return feeder_name in self.feeders

    @override
    def get_feeder(self, feeder_name: str) -> FeederInfo:
        return self.feeders[feeder_name]

    @override
    def list_feeders(self):
        return self.feeders.values()

    # Mutators

    @override
    def set_feeder_enabled(self, feeder_name: str, *, is_enabled: bool):
        feeder = self.feeders[feeder_name]
        self.feeders[feeder_name] = replace(feeder, is_enabled=is_enabled)

    @override
    def set_feeder_position(self, feeder_name: str, position: Vec3 | None):
        feeder = self.feeders[feeder_name]
        self.feeders[feeder_name] = replace(feeder, pick_position=position)

    # Actions

    @override
    def reconfigure(self, feeders):
        feeders = [feeder for feeder in feeders if feeder.type == "dogtreat"]
        self.feeders.clear()
        for feeder in feeders:
            self.add_feeder(
                feeder.name,
                feeder.part or "unknown",
                feeder.pick_position,
            )

    def add_feeder(self, feeder_name: str, part_name: str, pick_position: Vec3 | None = None):
        self.feeders[feeder_name] = FeederInfo(
            type=self.feeder_type,
            name=feeder_name,
            part_name=part_name,
            pick_position=pick_position,
            is_enabled=True,
            is_present=True,
            is_initialized=True,
        )

    def remove_feeder(self, feeder_name: str):
        self.feeders.pop(feeder_name, None)

    @override
    def initialize_feeders(self):
        return self.list_feeders()

    @override
    def initialize_feeder(self, feeder_name):
        return self.feeders[feeder_name]

    @override
    def check_feeder_presence(self, feeder_name: str) -> FeederInfo:
        return self.feeders[feeder_name]

    @override
    def feed_part(self, part_name, *, feeder_name=None):
        if feeder_name:
            feeders = [self.feeders[feeder_name]]
        else:
            feeders = self.list_ready_feeders_for_part(part_name)

        for feeder in feeders:
            if not feeder.is_ready:
                continue

            assert feeder.pick_position is not None, "should always hold, ready feeders must have a position"
            assert feeder.part_name is not None, "should always hold, ready feeders must have a part"

            return Ok(
                FedPart(
                    feeder_type=self.feeder_type,
                    feeder_name=feeder.name,
                    part_name=feeder.part_name,
                    pick_position=feeder.pick_position,
                )
            )

        return Err(NoFeederForPartError(part_name))
