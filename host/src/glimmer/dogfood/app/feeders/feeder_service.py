# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Iterable, Sequence
from typing import Protocol, override

from glimmer.common.geometry import Vec3
from glimmer.common.result import Err, Ok, Result
from glimmer.dogfood.app.job import Feeder as JobFeeder

from .values import FeederInfo, FeedResult, NoFeederForPartError


class IFeederService(Protocol):
    # Queries

    def has_feeder(self, feeder_name: str) -> bool: ...
    def get_feeder(self, feeder_name: str) -> FeederInfo: ...
    def list_feeders(self) -> Iterable[FeederInfo]: ...
    def list_feeders_for_part(self, part_name: str) -> Iterable[FeederInfo]: ...
    def list_ready_feeders_for_part(self, part_name: str) -> Iterable[FeederInfo]: ...
    def get_ready_feeder_for_part(self, part_name: str) -> Result[FeederInfo]: ...
    def can_feed_part(self, part_name: str) -> bool: ...

    # Simple mutators
    # NOTE: Use with caution, as reconfigure() will overwrite manually set values here.

    def set_feeder_enabled(self, feeder_name: str, *, is_enabled: bool): ...
    def set_feeder_position(self, feeder_name: str, position: Vec3 | None): ...

    # Actions

    def initialize(self):
        """Perform any one-time setup for this service."""
        ...

    def reconfigure(self, feeders: Sequence[JobFeeder]): ...

    def initialize_feeders(self) -> Iterable[FeederInfo]:
        """Initialize all feeders"""
        ...

    def initialize_feeder(self, feeder_name: str) -> FeederInfo:
        """Initialize a single feeder"""
        ...

    def check_feeder_presence(self, feeder_name: str) -> FeederInfo: ...

    # TODO: It probably makes sense to break this up into phases - start_feed, get_feed_status, etc.
    # this would be useful not only for things like concurrent feeding, but also funnier things like dogtreat feeder
    # being able to pause and wait for the operator to "feed" it.
    def feed_part(self, part_name: str, *, feeder_name: str | None = None) -> FeedResult: ...


class BaseFeederService(IFeederService):
    @override
    def initialize(self):
        pass

    @override
    def list_feeders_for_part(self, part_name: str) -> Iterable[FeederInfo]:
        return (feeder for feeder in self.list_feeders() if feeder.part_name == part_name)

    @override
    def get_ready_feeder_for_part(self, part_name: str) -> Result[FeederInfo]:
        for feeder in self.list_ready_feeders_for_part(part_name):
            return Ok(feeder)
        return Err(NoFeederForPartError(part_name))

    @override
    def list_ready_feeders_for_part(self, part_name: str) -> Iterable[FeederInfo]:
        return (feeder for feeder in self.list_feeders_for_part(part_name) if feeder.is_ready)

    @override
    def can_feed_part(self, part_name: str) -> bool:
        return any(self.list_ready_feeders_for_part(part_name))
