# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Lumen motherboard simulator used for testing and such.
"""

import os
import pty

from glimmer.cameraio.mjpeg import MJPEGMultiStream
from glimmer.common import logging

from .dotrun import set_running_instance
from .lumen_simulator import LumenSimulator
from .visualizer import Visualizer


def _main():
    server_fd, client_fd = pty.openpty()
    client_fn = os.ttyname(client_fd)

    set_running_instance(client_fn)

    simulator = LumenSimulator(fd=server_fd)
    visualizer = Visualizer()
    mjpeg_streams = MJPEGMultiStream(starting_port=9200)

    mjpeg_streams.add("overview")
    mjpeg_streams.add("top")

    logging.success(f"Simulator listening on {client_fn}")

    mjpeg_streams.start()

    try:
        for did_change in simulator.run_generator():
            if did_change:
                visualizer.update(simulator.state)
                overview = visualizer.render_overview()
                mjpeg_streams.send_frame("overview", overview.encode("jpg"), copy=True)

                top = visualizer.render_top()
                mjpeg_streams.send_frame("top", top.encode("jpg"), copy=True)

                top = visualizer.render_top()
                mjpeg_streams.send_frame("bottom", top.encode("jpg"), copy=True)

                logging.info("visualizer updated")

    except KeyboardInterrupt:
        logging.info("Interrupted, shutting down.")

    os.close(server_fd)
    mjpeg_streams.stop()


if __name__ == "__main__":
    _main()
