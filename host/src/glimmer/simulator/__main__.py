# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Lumen motherboard simulator used for testing and such.
"""

import os
import pty

from aiohttp import web

from glimmer.common import logging
from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.web.mjpeg_stream import MJPEGStreamManager
from glimmer.common.web.runner import WebAppRunner

from .lumen_simulator import LumenSimulator
from .visualizer import Config, Visualizer


class MJPEGStreamer:
    def __init__(self):
        super().__init__()
        log = logging.bind(prefix="mjpeg")

        self.app = web.Application()
        self.overview_stream_manager = MJPEGStreamManager()
        self.top_stream_manager = MJPEGStreamManager()

        _ = self.app.add_routes(
            [
                web.get("/overview", self.overview_stream_manager.handle_request),
                web.get("/top", self.top_stream_manager.handle_request),
            ]
        )

        self.runner = WebAppRunner(self.app, log=log, port=8090)
        self.thread = RunnerThread(self.runner)

    def start(self):
        self.thread.start()

    def stop(self):
        self.thread.stop()

    def send_overview_frame(self, frame):
        frame_copy = bytearray()
        frame_copy[:] = frame
        self.thread.run_in_loop(self.overview_stream_manager.send_frame(frame_copy))

    def send_top_frame(self, frame):
        frame_copy = bytearray()
        frame_copy[:] = frame
        self.thread.run_in_loop(self.top_stream_manager.send_frame(frame_copy))


def _main():
    server_fd, client_fd = pty.openpty()
    client_fn = os.ttyname(client_fd)

    simulator = LumenSimulator(fd=server_fd)
    visualizer = Visualizer(config=Config())
    streamer = MJPEGStreamer()

    logging.success(f"Simulator listening on {client_fn}")

    streamer.start()

    try:
        for did_change in simulator.run_generator():
            if did_change:
                overview = visualizer.render_overview(simulator.state)
                streamer.send_overview_frame(overview.as_jpeg())

                top = visualizer.render_top_camera(simulator.state)
                streamer.send_top_frame(top.as_jpeg())

                logging.info("visualizer updated")
    except KeyboardInterrupt:
        logging.info("Interrupted, shutting down.")

    streamer.stop()
    os.close(server_fd)


if __name__ == "__main__":
    _main()
