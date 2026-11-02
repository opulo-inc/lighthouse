# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import ClassVar, Final, Protocol

from glimmer import photonio
from glimmer.common.events import Emitter
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.result import Err, Ok, Result, is_err, is_ok
from glimmer.dogfood.app import job
from glimmer.dogfood.app.feeders.core import BaseFeeder, FeedResult, errors
from glimmer.dogfood.app.feeders.core import operations as coreops


@dataclass(kw_only=True, slots=True)
class PhotonFeeder(BaseFeeder):
    type: ClassVar[str] = "photon"

    address: int | None = None
    feed_distance_mm: int = 0

    is_present: bool = False
    presence_result: Result[None] | None = None

    @property
    def is_address_valid(self):
        return self.address is not None and self.address > 0


def _validate_fields(feeder: PhotonFeeder):
    if feeder.address is None or feeder.address <= 0:
        yield "address", "address must be greater than 0"
    if feeder.feed_distance_mm <= 0:
        yield "feed_distance_mm", "feed distance must be greater than 0"


class ConfigUpdates(coreops.ConfigUpdates, frozen=True):
    feed_distance_mm: int | None = None


class IPhotonIO(Protocol):
    def initialize(self, addr: int) -> None: ...
    def feed(self, addr: int, distance_tenths_mm: int) -> photonio.FeedResult: ...


@dataclass(kw_only=True, slots=True)
class Service:
    io: IPhotonIO = field(repr=False)
    job: job.Service = field(repr=False)

    feeders: dict[str, PhotonFeeder] = field(default_factory=dict, init=False)

    on_changed: Final[Emitter[Mapping[str, PhotonFeeder]]] = field(default_factory=Emitter, init=False, repr=False)

    def notify(self):
        self.on_changed.emit(self.feeders)

    def get(self, feeder_name: str) -> PhotonFeeder | None:
        return self.feeders.get(feeder_name)

    def all(self) -> Mapping[str, PhotonFeeder]:
        return dict(self.feeders)

    def list(self) -> Sequence[PhotonFeeder]:
        return list(self.feeders.values())

    def add(self, feeder: PhotonFeeder) -> None:
        self._update(feeder)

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

    def _get(self, feeder_name: str) -> PhotonFeeder:
        if (feeder := self.feeders.get(feeder_name)) is None:
            msg = f"feeder {feeder_name} not found"
            raise NameError(msg)
        return feeder

    def _update(self, feeder: PhotonFeeder):
        self.feeders[feeder.name] = feeder

        match feeder.part:
            case None:
                feeder.resolved_part = None
            case part_name:
                feeder.resolved_part = self.job.get().parts.get(part_name)

        if not feeder.is_present:
            feeder.is_confirmed = False

        self._validate(feeder)

        self.notify()

    def _validate(self, feeder: PhotonFeeder):
        return coreops.update_validation(feeder, _validate_fields(feeder))

    def _reset_flags(self, feeder: PhotonFeeder):
        coreops.reset_flags(feeder)
        feeder.is_present = False
        feeder.presence_result = None

    def set_enabled(self, feeder_name: str, *, enabled: bool):
        with self._modify(feeder_name) as feeder:
            feeder.is_enabled = enabled

    # NOTE: This is separate because `set_config` allows changing part parameters which can lead to an interesting
    # edge case. If the client shows a form to the user with the part name and the editable part options and the user
    # changes the part name, the old part's options will likely be included in the submitted data, causing the
    # the old part's options be applied to the new part, which is likely unintended.
    # TODO: Consider if it's possible to consolidate this with set_config while avoiding unintended part option carryover.
    def set_part(self, feeder_name: str, part_name: str | None = None):
        with self._modify(feeder_name) as feeder:
            feeder.part = part_name

    def set_address(self, feeder_name: str, address: int | None = None):
        with self._modify(feeder_name) as feeder:
            if address is None or feeder.address != address:
                self._reset_flags(feeder)

            feeder.address = address

    def set_config(self, feeder_name: str, updates: ConfigUpdates) -> None:
        with self._modify(feeder_name) as feeder:
            coreops.set_config(feeder, updates)

            if updates.feed_distance_mm is not None:
                feeder.feed_distance_mm = updates.feed_distance_mm

            # TODO: Should part saving be moved elsewhere??
            if (part := feeder.resolved_part) is not None:
                job = self.job.get()
                job.parts[part.name] = part
                self.job.update(job)

    def _io_wrap[**P, R](self, fn: Callable[P, R], *args: P.args, **kwargs: P.kwargs) -> Result[R]:
        try:
            return Ok(fn(*args, **kwargs))
        except photonio.PhotonError as exc:
            return Err(exc)

    def check_presence(self, feeder_name: str) -> Result[None]:
        with self._modify(feeder_name) as feeder:
            feeder.is_present = False
            feeder.presence_result = None

            if not feeder.is_address_valid:
                result = Err(
                    errors.InvalidConfigError(
                        feeder.name,
                        "address must be greater than zero",
                    )
                )
                feeder.presence_result = result
                self._update(feeder)
                return result

            assert feeder.address is not None

            result = self._io_wrap(
                self.io.initialize,
                addr=feeder.address,
            )

            feeder.presence_result = result
            feeder.is_present = is_ok(result)

            return result

    def check_presence_all(self) -> dict[str, Result[None]]:
        results: dict[str, Result[None]] = {}
        for feeder_name in self.feeders:
            results[feeder_name] = self.check_presence(feeder_name)
        return results

    def confirm(self, feeder_name: str) -> Result[None]:
        with self._modify(feeder_name) as feeder:
            feeder.is_confirmed = False

            if is_err(err := self._validate(feeder)):
                return err

            if not feeder.is_present:
                return Err(errors.NotPresentError(feeder.name))

            feeder.is_confirmed = True

            return Ok(None)

    def feed(self, feeder_name: str) -> FeedResult:
        with self._modify(feeder_name) as feeder_:
            if is_err(result := coreops.start_feed(feeder_)):
                return result

            assert feeder_.address is not None
            distance_tenths_mm = int(feeder_.feed_distance_mm * 10)

            result = self._io_wrap(
                self.io.feed,
                addr=feeder_.address,
                distance_tenths_mm=distance_tenths_mm,
            )

            match result:
                case Ok(photonio.FeedResult.SUCCESS):
                    result = Ok(
                        coreops.make_feed_info(
                            feeder_,
                            pick_position=feeder_.position or Vec3(),
                            initial_rotation=feeder_.initial_part_rotation,
                        )
                    )
                case Ok(status):
                    result = Err(
                        errors.FeedError(
                            feeder_.name,
                            feeder_.part or "unknown",
                            f"unexpected feed status: {status}",
                        )
                    )
                case Err() as result:
                    pass

            return coreops.finish_feed(feeder_, result)

    def correct_last_pick_position(self, feeder_name: str, position: Vec3):
        # For Photon, correcting the last pick position simply updates the feeder's position since the pick position
        # is constant.
        with self._modify(feeder_name) as feeder_:
            feeder_.position = position
