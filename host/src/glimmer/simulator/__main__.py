# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Lumen motherboard simulator used for testing and such.
"""

import os
import pty

from glimmer.common import logging

from .lumen_simulator import LumenSimulator
from .visualizer import Config, Visualizer


def _main():
    server_fd, client_fd = pty.openpty()
    client_fn = os.ttyname(client_fd)

    logging.success(f"Simulator listening on {client_fn}")

    simulator = LumenSimulator(fd=server_fd)

    visualizer = Visualizer(config=Config())

    try:
        for did_change in simulator.run_generator():
            if did_change:
                visualizer.render_overview(simulator.state)
                visualizer.render_top_camera(simulator.state)
                logging.info("visualizer updated")
    except KeyboardInterrupt:
        logging.info("Interrupted, shutting down.")

    os.close(server_fd)


if __name__ == "__main__":
    _main()
