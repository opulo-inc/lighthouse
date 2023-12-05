# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Webcam video capture & stream proof of concept.

Demonstrates both streaming the webcams to the client using MJPEG-HTTP *and*
grabbing a snapshot from webcam stream from within the application. This
satisfies Glimmer's need to stream both webcams to the user and capture
individual frames for processing using machine vision.

This is accomplished using [ustreamer], a highly optimized webcam MJPEG-HTTP
streamer. ustreamer is run as a separate process and the program makes use of
ustreamer's ability to expose frames via [POSIX shared memory]

Note: this must be run on the Raspberry Pi itself, and `ustreamer` needs to be
      available on `PATH`. Additionally, ustreamer's Python library (located
      in `./python` in the ustreamer source tree) must be installed.

To run:

    python3 -m pip install requirements.txt
    python3 main.py /dev/video0

[ustreamer]: https://github.com/pikvm/ustreamer
[POSIX shared memory]: https://manpages.ubuntu.com/manpages/trusty/en/man7/shm_overview.7.html
"""

import sys
import asyncio
import asyncio.subprocess
from pathlib import Path

from ustreamer_worker import UstreamerWorker
from common import log


async def take_snapshots(worker):
    snapshot_file = Path("./snapshot.jpeg")
    while True:
        log("taking snapshot")
        ss = worker.snapshot()

        if ss is None:
            log("camera not ready")
        else:
            snapshot_file.write_bytes(ss.data)
            log(f"snapshot saved to {snapshot_file}")

        await asyncio.sleep(5)


async def async_main(device_name, *args):
    if device_name is None:
        device_name = "/dev/video0"

    worker = UstreamerWorker.create(device_name)

    try:
        async with asyncio.TaskGroup() as tg:
            tg.create_task(worker.run())
            tg.create_task(take_snapshots(worker))
            log("worker and snapshot tasks started")

    except (KeyboardInterrupt, asyncio.CancelledError):
        log("interrupted, cleaning up")
        await worker.stop()

    log("gracefully shutdown")


def main(*args):
    asyncio.run(async_main(*args))


if __name__ == "__main__":
    main(*sys.argv[1:])
