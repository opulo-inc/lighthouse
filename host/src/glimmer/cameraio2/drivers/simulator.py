# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.cameraio2.driver import BaseDriver
from glimmer.common.result import Ok

from . import _http_snapshot


@dataclass(slots=True, kw_only=True)
class Driver(BaseDriver):
    """A driver that interfaces with simulated cameras provided by `glimmer.simulator`, used for testing and development
    without real cameras."""

    base_url: str

    @property
    @override
    def supports_streaming(self) -> bool:
        return True

    @property
    @override
    def supports_controls(self) -> bool:
        # TODO: We should eventually be able to support controls through the simulator as well.
        return False

    @property
    @override
    def stream_url(self):
        return f"{self.base_url}/stream"

    @override
    def start_stream(self):
        return Ok(self.stream_url)

    @override
    def snapshot(self):
        return _http_snapshot.snapshot(f"{self.base_url}/snapshot")
