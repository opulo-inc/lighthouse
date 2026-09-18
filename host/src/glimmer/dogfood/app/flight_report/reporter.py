# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, Protocol

from glimmer import __about__
from glimmer.common import git
from glimmer.common.result import Err, Ok
from glimmer.common.system_info import system_info
from glimmer.dogfood.app import calibration as calpkg
from glimmer.dogfood.app import flight as flightpkg
from glimmer.dogfood.app import job as jobpkg
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.common import store as storepkg

from . import schema
from ._storage import Destination, FileSource, Storage

# class RO(Protocol):
#     calibration: Final[calpkg.IReader]
#     job: Final[jobpkg.models.IReader]
#     images: Final[managed_images.IReader]
#     flight: Final[storepkg.singleton.IReader[flightpkg.Flight]]


# class RW(Protocol):
#     images: Final[managed_images.IWriter]


# class IDatastore(storepkg.IDatastore[RO, RW], Protocol):
#     pass


@dataclass(kw_only=True, slots=True)
class Reporter:
    datastore: Final[IDatastore]
    destination: Final[Destination]

    _storage: Storage = field(init=False)

    # Helpers to prevent unnecessarily repeating report entries for unchanged items.
    _last_board_updated: schema.BoardUpdated | None = None
    _last_placement_updated: schema.PlacementUpdated | None = None

    def __post_init__(self):
        # TODO: Should we delay this until start() is called? Does it matter? (they're usually called one after another)
        self._storage = Storage(destination=self.destination)

    def lifespan(self):
        self.start()

        try:
            yield
        finally:
            self.finish()

    def start(self):
        self._record_system_info()
        self._record_version_info()
        self._record_initial()
        # self.store.on_saved.add_listener(self._handle_datastore_saved)

    def finish(self):
        # self.store.on_saved.remove_listener(self._handle_datastore_saved)
        self._storage.finish()

    def _record_system_info(self):
        self._add_file(system_info(), dest="system_info.json")

    def _record_version_info(self):
        self._add_file(
            schema.VersionInfo(
                version=__about__.VERSION,
                revision=git.describe(always=True, all=True, dirty=True, abbrev=7, long=True),
            ),
            "version_info.json",
        )

    def _record_configuration(self):
        # TODO: Copy over configuration files.
        pass

    def _record_initial(self):
        with self.datastore.ro() as ds:
            calibration = ds.calibration.get()
            job = ds.job.get()
            flight = ds.flight.get()

            if calibration is not None:
                calibration_toml = calpkg.toml.encoder.encode(calibration)
                self._add_file(calibration_toml, dest="calibration.initial.toml")

            job_toml = jobpkg.toml.create_encoder().encode(job)
            self._add_file(job_toml, dest="job.initial.toml")

            self._record_flight_updated(flight)

    # TODO: Re-wire flight events
    def _handle_datastore_saved(self, event):
        if not isinstance((flight := event.value), flightpkg.Flight):
            return

        self._record_flight_updated(flight)

    def _record_flight_updated(self, flight: flightpkg.Flight):
        flight_updated = schema.FlightUpdated.from_model(flight)
        self._add_entry(flight_updated)

        if not flight.current_board:
            return

        board_updated = schema.BoardUpdated.from_model(flight.current_board)

        if board_updated != self._last_board_updated:
            self._add_entry(board_updated)
            self._last_board_updated = board_updated

        if not (placement := flight.current_placement):
            return

        placement_updated = schema.PlacementUpdated.from_model(placement)

        if placement_updated != self._last_placement_updated:
            self._add_entry(placement_updated)
            self._last_placement_updated = placement_updated

            # Add images
            match placement_updated.machine_align_result:
                case Ok(value) | Err(value):
                    self._add_image_ref(value.original_image)
                    self._add_image_ref(value.annotated_image)
                case None:
                    pass
            match placement_updated.operator_align_result:
                case Ok(value) | Err(value):
                    self._add_image_ref(value.original_image)
                    self._add_image_ref(value.annotated_image)
                case None:
                    pass

    # TODO: All methods below are blocking and interact with the filesystem, which could lead to some slowness when
    # ever the flight is updated. It might make sense to use a scheduler here to push the IO into the background, but
    # generally every operation on flight is also interacting with machine IO so it might not be a significant issue.

    def _add_image_ref(self, ref: managed_images.ImageRefLike | None):
        if ref is None:
            return

        with self.datastore.ro() as ds:
            ref = ds.images.ref(ref)

        dst = Path(f"images/{ref.ulid!s}").with_suffix(ref.path.suffix)
        self._add_file(ref.path, dst)

    def _add_file(self, src: FileSource, dest: Path | str, *, eager: bool = False):
        self._storage.add_file(src, dest, eager=eager)

    def _add_entry(self, entry: schema.EntryValue):
        self._storage.add_entry(schema.Entry(value=entry))
