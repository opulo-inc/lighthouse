# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import os
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass

from glimmer.cameraio.mjpeg import MJPEGMultiStream
from glimmer.simulator.simulator import Simulator

_TOP_PORT = int(os.environ.get("GLIMMER_TOP_CAMERA_PORT", "8101"))
_BOTTOM_PORT = int(os.environ.get("GLIMMER_BOTTOM_CAMERA_PORT", "8102"))
_OVERVIEW_PORT = int(os.environ.get("GLIMMER_OVERVIEW_CAMERA_PORT", "8103"))
_BOARDVIEW_PORT = int(os.environ.get("GLIMMER_BOARDVIEW_CAMERA_PORT", "8104"))


@dataclass(kw_only=True)
class MJPEGStreamShell:
    """Creates three virtual MJPEG streams that display images rendered by the simulator's visualizer. This is
    essentially a full simulator for the `ustreamer` bits of `cameraio`."""

    simulator: Simulator
    mjpeg_streams: MJPEGMultiStream

    @classmethod
    @contextmanager
    def create(
        cls,
        *,
        simulator: Simulator | None,
    ) -> Generator[MJPEGStreamShell]:
        if simulator is None:
            simulator = Simulator()

        mjpeg_streams = MJPEGMultiStream()
        mjpeg_streams.add("top", port=_TOP_PORT)
        mjpeg_streams.add("bottom", port=_BOTTOM_PORT)
        mjpeg_streams.add("overview", port=_OVERVIEW_PORT)
        mjpeg_streams.add("boardview", port=_BOARDVIEW_PORT)

        mjpeg_streams.start()

        try:
            yield cls(simulator=simulator, mjpeg_streams=mjpeg_streams)
        finally:
            mjpeg_streams.stop()

    @property
    def top_camera_url(self) -> str:
        return self.mjpeg_streams.url("top")

    @property
    def bottom_camera_url(self) -> str:
        return self.mjpeg_streams.url("bottom")

    @property
    def overview_camera_url(self) -> str:
        return self.mjpeg_streams.url("overview")

    @property
    def boardview_camera_url(self) -> str:
        return self.mjpeg_streams.url("boardview")

    def update(self):
        overview = self.simulator.visualizer.render_overview()
        top = self.simulator.visualizer.render_top()
        bottom = self.simulator.visualizer.render_bottom()
        board = self.simulator.visualizer.render_board()
        self.mjpeg_streams.send_frame("overview", overview.encode("jpg"), copy=True)
        self.mjpeg_streams.send_frame("top", top.encode("jpg"), copy=True)
        self.mjpeg_streams.send_frame("bottom", bottom.encode("jpg"), copy=True)
        self.mjpeg_streams.send_frame("boardview", board.encode("jpg"), copy=True)
