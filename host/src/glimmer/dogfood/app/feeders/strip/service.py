# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import ClassVar, Final, Literal

from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.result import Err, Ok, Result, is_err
from glimmer.dogfood.app import job
from glimmer.dogfood.app.feeders.core import BaseFeeder, FeedInfo
from glimmer.dogfood.app.feeders.core import operations as coreops


@dataclass(kw_only=True, slots=True)
class StripFeeder(BaseFeeder):
    type: ClassVar[str] = "strip"

    mode: Literal["strip", "tray"] = "strip"
    step_distance: Vec2 | None = None

    # Only used if mode is "tray"
    major_step_distance: Vec2 | None = None
    stride: int = 0

    total: int = 0
    count: int = 0

    def nth_position(self, n: int) -> Vec3:
        if (pos := self.position) is None or (step := self.step_distance) is None:
            return Vec3()

        match self.mode:
            case "strip":
                return pos + step.scale(n)
            case "tray":
                if (major_step := self.major_step_distance) is None:
                    return Vec3()
                return pos + step.scale(n % self.stride) + major_step.scale(n // self.stride)


def _validate_fields(feeder: StripFeeder):
    if feeder.total <= 0:
        yield "total", "total must be greater than 0"
    if feeder.step_distance is None:
        yield "step_distance", "step distance must be set"

    if feeder.mode == "tray":
        if feeder.major_step_distance is None:
            yield "major_step_distance", "major step distance must be set"
        if feeder.stride <= 0:
            yield "stride", "stride must be greater than 0"


class ConfigUpdates(coreops.ConfigUpdates, frozen=True):
    mode: Literal["strip", "tray"] | None = None
    step_distance: Vec2 | None = None
    major_step_distance: Vec2 | None = None
    stride: int | None = None
    count: int | None = None
    total: int | None = None


@dataclass(kw_only=True, slots=True)
class Service:
    job: job.Service

    feeders: dict[str, StripFeeder] = field(default_factory=dict, init=False)

    on_changed: Final[Emitter[Mapping[str, StripFeeder]]] = field(default_factory=Emitter, init=False, repr=False)

    def notify(self):
        self.on_changed.emit(self.feeders)

    def all(self) -> Mapping[str, StripFeeder]:
        return dict(self.feeders)

    def list(self) -> Sequence[StripFeeder]:
        return list(self.feeders.values())

    def get(self, feeder_name: str) -> StripFeeder | None:
        return self.feeders.get(feeder_name)

    def add(self, feeder: StripFeeder) -> None:
        self._update(feeder)
        self.notify()

    def remove(self, feeder_name: str) -> None:
        self.feeders.pop(feeder_name, None)
        self.notify()

    def remove_all(self) -> None:
        self.feeders.clear()
        self.notify()

    @contextmanager
    def _modify(self, feeder_name: str):
        feeder = self._get(feeder_name)
        yield feeder
        self._update(feeder)

    def _get(self, feeder_name: str) -> StripFeeder:
        if (feeder := self.feeders.get(feeder_name)) is None:
            msg = f"feeder {feeder_name} not found"
            raise NameError(msg)
        return feeder

    def _update(self, feeder: StripFeeder):
        self.feeders[feeder.name] = feeder

        feeder.is_exhausted = feeder.count >= feeder.total

        match feeder.part:
            case None:
                feeder.resolved_part = None
            case part_name:
                feeder.resolved_part = self.job.get().parts.get(part_name)

        self._validate(feeder)

        self.notify()

    def _validate(self, feeder: StripFeeder):
        return coreops.update_validation(feeder, _validate_fields(feeder))

    def _reset_flags(self, feeder: StripFeeder):
        coreops.reset_flags(feeder)

    def set_enabled(self, feeder_name: str, *, enabled: bool):
        with self._modify(feeder_name) as feeder:
            feeder.is_enabled = enabled

    def set_count(self, feeder_name: str, count: int = 0):
        with self._modify(feeder_name) as feeder:
            feeder.count = count

    def set_part(self, feeder_name: str, part_name: str | None = None):
        with self._modify(feeder_name) as feeder:
            feeder.part = part_name

    def set_config(self, feeder_name: str, updates: ConfigUpdates) -> None:
        with self._modify(feeder_name) as feeder:
            coreops.set_config(feeder, updates)

            if updates.mode is not None:
                feeder.mode = updates.mode
            if updates.step_distance is not None:
                feeder.step_distance = updates.step_distance
            if updates.major_step_distance is not None:
                feeder.major_step_distance = updates.major_step_distance
            if updates.stride is not None:
                feeder.stride = updates.stride
            if updates.total is not None:
                feeder.total = updates.total
            if updates.count is not None:
                feeder.count = updates.count

            # TODO: Should part saving be moved elsewhere??
            if part := feeder.resolved_part:
                job = self.job.get()
                job.parts[part.name] = part
                self.job.update(job)

    def confirm(self, feeder_name: str) -> Result[None]:
        with self._modify(feeder_name) as feeder:
            match self._validate(feeder):
                case Ok():
                    feeder.is_confirmed = True
                    return Ok(None)
                case Err() as err:
                    feeder.is_confirmed = False
                    return err

    def feed(self, feeder_name: str) -> Result[FeedInfo]:
        with self._modify(feeder_name) as feeder:
            if is_err(result := coreops.start_feed(feeder)):
                return result

            pick_position = feeder.nth_position(feeder.count)

            feeder.count += 1

            return coreops.finish_feed(
                feeder,
                Ok(
                    coreops.make_feed_info(
                        feeder,
                        pick_position=pick_position,
                        initial_rotation=feeder.initial_part_rotation,
                    )
                ),
            )

    def correct_last_pick_position(self, feeder_name: str, position: Vec3):
        # TODO: Strip feeders need to be a bit more clever when correcting the last pick position. Also consider
        # whether this should just be different for each feeder type and have `operator_pick` / `flight.Service` call
        # into the feeder-specific implementation.
        pass
