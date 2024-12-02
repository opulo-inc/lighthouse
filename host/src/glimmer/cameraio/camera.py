# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import override

from glimmer.common import canvas2d, logging
from glimmer.common.events import Event
from glimmer.common.simple_observable_state import SimpleObservableState

from .errors import ControlsNotSupportedError, SnapshotNotSupportedError, StreamingNotSupportedError
from .types import (
    CameraConfig,
    CameraControls,
    CameraControlValues,
    CameraState,
    CameraTransforms,
    ICamera,
    ICameraController,
    ICameraSnapshotter,
    ICameraStreamer,
)


class Camera(ICamera):
    name: str
    on_state_changed: Event[CameraState]

    def __init__(
        self,
        name: str,
        *,
        config: CameraConfig,
        streamer: ICameraStreamer | None = None,
        snapshotter: ICameraSnapshotter | None = None,
        controller: ICameraController | None = None,
    ):
        super().__init__()
        self.name = name
        self._streamer = streamer
        self._snapshotter = snapshotter
        self._controller = controller
        self._log = logging.bind(prefix=f"camera:{self.name}")
        self.state, self._set_state, self._update_state, self.on_state_changed = SimpleObservableState.create(
            CameraState(
                config=config,
                stream_error=self._streamer.error() if self._streamer is not None else None,
                stream_url=self._streamer.stream_url() if self._streamer is not None else None,
                is_streaming=self._streamer.is_streaming() if self._streamer is not None else False,
                supports_streaming=self.supports_streaming(),
                supports_controls=self.supports_controls(),
            )
        )

    @override
    def supports_streaming(self):
        return self._streamer is not None

    @override
    def supports_controls(self):
        return self._controller is not None

    @override
    def is_streaming(self):
        return self._streamer is not None and self._streamer.is_streaming()

    @override
    def start_streaming(self):
        if self._streamer is None:
            raise StreamingNotSupportedError()

        if self._streamer.is_streaming():
            return

        self._streamer.on_stream_stopped(
            lambda err: self._update_state(
                is_streaming=False,
                stream_error=err,
            )
        )

        try:
            self._streamer.start()
            self._log.success(f"streaming started at {self._streamer.stream_url()}")

        except Exception as err:
            self._log.error("failed to start stream", err=err)
            self._update_state(stream_error=err)
            raise

        finally:
            self._update_state(is_streaming=self._streamer.is_streaming())

    @override
    def stop_streaming(self):
        if self._streamer is None:
            return

        self._streamer.stop()
        self._log.info("streaming stopped")
        self._update_state(is_streaming=self._streamer.is_streaming())

    @override
    def list_controls(self) -> CameraControls:
        if not self._controller:
            raise ControlsNotSupportedError()

        controls = self._controller.list_controls()
        self._update_state(controls=controls)
        return controls

    @override
    def set_controls(self, values: CameraControlValues, *, force_all: bool = False) -> CameraControls:
        if not self._controller:
            raise ControlsNotSupportedError()

        state = self.state()

        if not force_all and state.controls is not None:
            current_values = CameraControlValues.from_controls(state.controls)
            values = current_values.changed_only(values)
            self._log.debug("writing only changed controls", changed=values.model_fields_set)

        controls = self._controller.set_controls(values)

        self._log.debug("wrote camera controls")
        self._update_state(controls=controls)
        return controls

    @override
    def set_transforms(self, transforms: CameraTransforms):
        self._update_state(transforms=transforms)

    @override
    def take_snapshot(self) -> bytes:
        if not self._snapshotter:
            raise SnapshotNotSupportedError()

        snapshot = self._snapshotter.take_snapshot()
        snapshot = self._apply_image_transforms(snapshot)

        self._log.success("took snapshot")
        return snapshot

    def _apply_image_transforms(self, snapshot: bytes) -> bytes:
        transforms = self.state().transforms
        if transforms.is_default:
            return snapshot

        img = canvas2d.ImageBitmap.load(snapshot)
        img = canvas2d.transform_image(img, transforms.to_image_transforms())
        return img.encode("jpg")
