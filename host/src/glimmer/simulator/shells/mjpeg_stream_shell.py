# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass

from glimmer.cameraio.mjpeg import MJPEGMultiStream
from glimmer.simulator.simulator import Simulator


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
        starting_port: int = 9200,
    ) -> Generator[MJPEGStreamShell]:
        if simulator is None:
            simulator = Simulator()

        mjpeg_streams = MJPEGMultiStream(starting_port=starting_port)
        mjpeg_streams.add("overview")
        mjpeg_streams.add("top")
        mjpeg_streams.add("bottom")
        mjpeg_streams.add("boardview")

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
