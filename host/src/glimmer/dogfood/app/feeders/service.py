# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec3
from glimmer.common.result import Err, Ok, Result, unwrap
from glimmer.dogfood.app import job

from . import photon, strip
from .core import errors

type FeederService = photon.Service | strip.Service
type Feeder = photon.PhotonFeeder | strip.StripFeeder


@dataclass(kw_only=True, slots=True)
class Service:
    job: job.Service
    photon: photon.Service
    strip: strip.Service

    on_changed: Emitter[Sequence[Feeder]] = field(default_factory=Emitter, repr=False)

    def __post_init__(self):
        self.photon.on_changed(lambda _: self._notify())
        self.strip.on_changed(lambda _: self._notify())

    @classmethod
    def create(cls, job: job.Service, photonio: photon.IPhotonIO) -> Service:
        return cls(
            job=job,
            photon=photon.Service(io=photonio, job=job),
            strip=strip.Service(job=job),
        )

    def _notify(self):
        self.on_changed.emit(self.list())

    def list(self) -> Sequence[Feeder]:
        feeders: list[Feeder] = []
        for svc in (self.photon, self.strip):
            feeders.extend(svc.list())
        return feeders

    def list_enabled(self) -> Sequence[Feeder]:
        return [f for f in self.list() if f.is_enabled]

    def list_ready(self) -> Sequence[Feeder]:
        return [f for f in self.list() if f.is_ready]

    def list_by_part(self, part_name: str, *, ready_only=True) -> Sequence[Feeder]:
        return [f for f in self.list() if f.part == part_name and (not ready_only or f.is_ready)]

    def replace_all(self, feeders: Sequence[Feeder]):
        self.photon.remove_all()
        self.strip.remove_all()

        for feeder in feeders:
            match feeder:
                case photon.PhotonFeeder():
                    self.photon.add(feeder)
                case strip.StripFeeder():
                    self.strip.add(feeder)

    def _lookup(self, feeder_name: str) -> Result[tuple[FeederService, Feeder], errors.FeederError]:
        for svc in (self.photon, self.strip):
            if feeder := svc.get(feeder_name):
                return Ok((svc, feeder))

        return Err(errors.FeederError(f"feeder {feeder_name} not found"))

    def get(self, feeder_name: str) -> Feeder:
        _, feeder = unwrap(self._lookup(feeder_name))
        return feeder

    def feeder_for_part(self, part_name: str) -> Result[Feeder, errors.NoFeederForPartError]:
        for feeder in self.list_by_part(part_name, ready_only=True):
            return Ok(feeder)
        return Err(errors.NoFeederForPartError(part_name))

    def feed(self, feeder_name: str):
        match self._lookup(feeder_name):
            case Err() as err:
                return err
            case Ok((svc, feeder)):
                return svc.feed(feeder.name)

    # TODO: This should probably be feeder-type-specific rather than generic to all. It makes sense
    # as-is for photon, but strip feeders might be a bit weirder. It probably make sense to have different
    # "operator feed" screens for the different types.
    def correct_last_pick_position(self, feeder_name: str, position: Vec3):
        match self._lookup(feeder_name):
            case Err() as err:
                return err
            case Ok((svc, feeder)):
                return svc.correct_last_pick_position(feeder.name, position)

    def confirm_all_configured(self):
        """Confirms all configured and enabled feeders."""
        for svc in (self.photon, self.strip):
            for feeder in svc.list():
                if not feeder.is_configured or not feeder.is_enabled:
                    continue
                svc.confirm(feeder.name)
