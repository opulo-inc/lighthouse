# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import override

from glimmer.cameraio.types import ICameraStreamer
from glimmer.common.events import Emitter


class ExternalStreamer(ICameraStreamer):
    """A streamer that uses an existing, already running external streamer.

    The streamer should use the same HTTP API as ustreamer. This is useful if the camera stream is managed by a
    completely separate process or for running against the simulator.
    """

    def __init__(self, name: str, url: str):
        super().__init__()
        self.name = name
        self.url = url
        self.on_stream_stopped, _ = Emitter[Exception | None].pair()

    @override
    def is_streaming(self):
        return True

    @override
    def stream_url(self):
        return f"{self.url}/stream"

    @override
    def snapshot_url(self):
        return f"{self.url}/snapshot"

    @override
    def start(self) -> None:
        pass

    @override
    def stop(self) -> None:
        pass

    @override
    def error(self) -> Exception | None:
        return None
