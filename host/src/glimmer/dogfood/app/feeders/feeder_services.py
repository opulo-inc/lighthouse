# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass, field
from typing import Final, override

from glimmer.common.result import Err

# NOTE: We could decouple from job by using a protocol for job feeder and a separate repository protocol, but it's not worth it.
from glimmer.dogfood.app.job import IRepository as JobRepository

from .feeder_service import BaseFeederService, IFeederService
from .values import FeedResult, NoFeederForPartError

# NOTE: I experimented with a version of this that required both `feeder_type` and `feeder_name` to identify which
# service and feeder to route calls to, which had the added benefit of making it where feeder names didn't have to be
# unique across all services, but it felt like more trouble that it's worth.


@dataclass(kw_only=True, slots=True)
class FeederServices(BaseFeederService):
    services: Final[list[IFeederService]] = field(default_factory=list)
    job: Final[JobRepository | None] = None

    def __post_init__(self):
        if self.job:
            self.job.add_listener(self.reconfigure_from_job)

    def reconfigure_from_job(self):
        # NOTE: This is currently somewhat inefficient since this run every time the job is saved, even if it doesn't
        # actually change any feeders.
        assert self.job is not None
        feeders = list(self.job.get().feeders.values())
        self.reconfigure(feeders)

    # Queries

    def service_for_feeder(self, feeder_name: str):
        for service in self.services:
            if service.has_feeder(feeder_name):
                return service
        msg = f"No feeder named {feeder_name}"
        raise KeyError(msg)

    @override
    def list_feeders(self):
        for service in self.services:
            yield from service.list_feeders()

    @override
    def has_feeder(self, feeder_name):
        return any(service.has_feeder(feeder_name) for service in self.services)

    @override
    def get_feeder(self, feeder_name):
        return self.service_for_feeder(feeder_name).get_feeder(feeder_name)

    # Mutators

    @override
    def set_feeder_enabled(self, feeder_name, *, is_enabled):
        self.service_for_feeder(feeder_name).set_feeder_enabled(feeder_name, is_enabled=is_enabled)

    @override
    def set_feeder_position(self, feeder_name, position):
        self.service_for_feeder(feeder_name).set_feeder_position(feeder_name, position)

    # Actions

    @override
    def reconfigure(self, feeders):
        for service in self.services:
            service.reconfigure(feeders)

    @override
    def initialize(self):
        for service in self.services:
            service.initialize()

    @override
    def initialize_feeder(self, feeder_name):
        return self.service_for_feeder(feeder_name).initialize_feeder(feeder_name)

    @override
    def initialize_feeders(self):
        def gen():
            for service in self.services:
                yield from service.initialize_feeders()

        return list(gen())

    @override
    def check_feeder_presence(self, feeder_name):
        return self.service_for_feeder(feeder_name).check_feeder_presence(feeder_name)

    @override
    def feed_part(self, part_name, *, feeder_name=None) -> FeedResult:
        if feeder_name is not None:
            return self.service_for_feeder(feeder_name).feed_part(part_name, feeder_name=feeder_name)

        for feeder in self.list_ready_feeders_for_part(part_name):
            return self.feed_part(part_name, feeder_name=feeder.name)

        return Err(NoFeederForPartError(part_name))
