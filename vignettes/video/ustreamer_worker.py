# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
ustreamer background worker

This module handles spawning a `ustreamer` process and enables grabbing frames
from ustreamer via its POSIX shared memory sink.
"""

import pathlib
import dataclasses
import asyncio
import asyncio.subprocess

import ustreamer

from ustreamer_options import UstreamerOptions
from helpers import log

DEFAULT_OPTIONS = UstreamerOptions(
    device="/dev/video0",
    resolution="1280x720",
    desired_fps=10,
    format="MJPEG",
    persistent=True,
    host="0.0.0.0",
    exit_on_parent_death=True,
    process_name_prefix="glimmer-",
    log_level=UstreamerOptions.LOG_LEVEL_INFO,
)


class UstreamerWorker:
    """ustreamer process worker"""

    def __init__(self, options=DEFAULT_OPTIONS):
        self.options = options
        self._process = None
        self._sink = None

    @classmethod
    async def create(cls, camera_device: str, resolution="1280x720", fps=10):
        """Creates and starts a ustreamer process using default options"""
        device_name = pathlib.Path(camera_device).name
        sink_name = f"ustreamer::jpeg::{device_name}"
        options = dataclasses.replace(
            DEFAULT_OPTIONS,
            device=camera_device,
            resolution=resolution,
            desired_fps=fps,
            sink=sink_name,
        )

        worker = UstreamerWorker(options=options)
        await worker.start()

        return worker

    async def start(self, startup_time=1):
        """Starts the ustreamer process and opens its shared memory sink for
        snapshotting."""
        assert self._process is None

        self._process = await asyncio.create_subprocess_exec(
            *["ustreamer"] + self.options.to_command_line(),
        )

        log(
            f"ustreamer process started for {self.options.device} serving on http://{self.options.host}:{self.options.port}"
        )

        await asyncio.sleep(startup_time)

        if self.options.sink:
            self._sink = ustreamer.Memsink(
                obj=self.options.sink,
                lock_timeout=self.options.sink_timeout or 1,
                wait_timeout=self.options.sink_timeout or 1,
                drop_same_frames=self.options.drop_same_frames or 0,
            )
            log(f"opened {self.options.sink}")

    async def run(self):
        """Runs the ustreamer process. This long-running task should be added
        to the event loop to keep track of the ustreamer process."""
        assert self._process is not None

        proc = self._process

        log(f"process task running for {self.options.device}")
        try:
            await proc.wait()
        except asyncio.CancelledError:
            log(f"process task cancelled for {self.options.device}")

        await self.stop()
        log(
            f"process task complete for {self.options.device} returncode={proc.returncode}"
        )

    @property
    def running(self):
        return self._process is not None

    async def stop(self, timeout=5):
        """Stop the ustreamer process.

        Attempts to gracefully shut down the process before forcibly killing it.
        """
        if not self.running:
            return

        assert self._process is not None

        log(f"stopping ustreamer process for {self.options.device}")

        proc = self._process
        sink = self._sink
        self._process = None
        self._sink = None

        if sink is not None:
            sink.close()

        try:
            async with asyncio.timeout(timeout):
                proc.terminate()
                await proc.communicate()
        except TimeoutError:
            log(f"process did not exit gracefully with {timeout}s, killing")
            proc.kill()

    def snapshot(self):
        """Capture snapshot from ustreamer's shared memory."""
        # TODO: This is blocking, move it to a worker thread
        assert self._sink is not None
        frame_data = self._sink.wait_frame()
        return SnapshotFrame(**frame_data)


@dataclasses.dataclass(kw_only=True, slots=True)
class SnapshotFrame:
    """Frame data from ustreamer.

    See us_frame_s in ustreamer/src/libs/frame.h
    """

    width: int
    height: int
    format: int
    stride: int
    online: bool
    key: bool
    gop: int
    grab_ts: int
    encode_begin_ts: int
    encode_end_ts: int
    data: bytes
