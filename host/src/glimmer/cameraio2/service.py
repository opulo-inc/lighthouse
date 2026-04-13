# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Final

from glimmer.common import canvas2d
from glimmer.common.result import Err, Ok, Result
from glimmer.dogfood.common.datastore import IDatastore

from .driver import BaseDriver, IDriver
from .model import Camera, Snapshot
from .model.controls import Control, ControlValuesMap
from .model.errors import (
    ControlError,
    Error,
    SnapshotError,
)


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[IDatastore]

    driver: IDriver = field(init=False, default_factory=BaseDriver)

    def get(self) -> Camera:
        with self.store.reader() as s:
            return s.get(Camera)

    def configure(self, driver: IDriver) -> Result[Camera, Error]:
        # TODO: This should take a driver configuration and construct the driver itself.
        # For testing we might want to use a separate method for changing the driver?

        with self.store.writer() as s:
            camera = s.get(Camera)

            self.teardown()

            self.driver = driver

            # TODO: driver details
            camera.driver_details = f"{driver!r}"

            camera.supports_streaming = driver.supports_streaming
            camera.supports_controls = driver.supports_controls

            s.save(camera)

            # TODO: Apply controls.

            self.start_stream()

        return Ok(camera)

    def start_stream(self) -> Result[str, Error]:
        with self.store.writer() as s:
            camera = s.get(Camera)

            result = self.driver.start_stream()

            camera.stream_status = result
            s.save(camera)

        return result

    def teardown(self):
        with self.store.writer() as s:
            camera = s.get(Camera)

            self.driver.stop_stream()

            camera.stream_status = None
            s.save(camera)

    def set_transforms(self, transforms: canvas2d.ImageTransforms):
        with self.store.writer() as s:
            camera = s.get(Camera)
            camera.transforms = transforms
            s.save(camera)

    def read_controls(self) -> Result[Sequence[Control], Error]:
        with self.store.writer() as s:
            camera = s.get(Camera)

            read_result = self.driver.read_controls()

            match read_result:
                case Ok(controls):
                    camera.controls = controls
                case Err():
                    camera.controls = ()

            s.save(camera)

        return read_result

    def write_controls(self, controls: ControlValuesMap) -> Result[Sequence[Control], ControlError]:
        with self.store.writer() as s:
            camera = s.get(Camera)

            write_result = self.driver.write_controls(controls)

            match write_result:
                case Ok(new_controls):
                    camera.controls = new_controls
                case Err():
                    camera.controls = ()

            s.save(camera)

        return write_result

    def take_snapshot(self) -> Result[Snapshot, SnapshotError]:
        with self.store.writer() as s:
            camera = s.get(Camera)

            snapshot_result = self.driver.snapshot()

            match snapshot_result:
                case Ok(snapshot):
                    camera.last_snapshot = snapshot
                case Err():
                    camera.last_snapshot = None

            s.save(camera)

        return snapshot_result
