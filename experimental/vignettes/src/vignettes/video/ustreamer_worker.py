# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
ustreamer background worker

This module handles spawning a `ustreamer` process and enables grabbing frames
from ustreamer via its POSIX shared memory sink.
"""

import asyncio
import asyncio.subprocess
import contextlib
import dataclasses
import pathlib

import cv2
import numpy as np

from vignettes.common import Process, log

from .ustreamer_options import UstreamerOptions

try:
    import ustreamer

    HAS_USTREAMER = True
except ImportError:
    HAS_USTREAMER = False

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


# TODO: Rename this
class UstreamerWorker:
    """ustreamer process worker"""

    def __init__(self, options=DEFAULT_OPTIONS):
        self.options = options
        self._process = None
        self._sink = None

    @classmethod
    def create(cls, camera_device: str, resolution="1280x720", fps=10, port=9001):
        """Creates and starts a ustreamer process using default options"""
        device_name = pathlib.Path(camera_device).name
        sink_name = f"ustreamer::jpeg::{device_name}"
        options = dataclasses.replace(
            DEFAULT_OPTIONS,
            device=camera_device,
            resolution=resolution,
            desired_fps=fps,
            sink=sink_name,
            port=port,
        )

        worker = UstreamerWorker(options=options)

        return worker

    async def start(self, startup_time=1):
        """Starts the ustreamer process and opens its shared memory sink for
        snapshotting."""
        assert self._process is None

        logfile = pathlib.Path(f"./{self.options.sink}.log")
        self._process = Process("ustreamer", self.options.to_command_line(), stderr=logfile)

        await self._process.start()

        log(f"streaming {self.options.device} to http://{self.options.host}:{self.options.port}")

        await asyncio.sleep(startup_time)

        if self.options.sink:
            self._sink = ustreamer.Memsink(
                obj=self.options.sink,
                lock_timeout=self.options.sink_timeout or 1,
                wait_timeout=self.options.sink_timeout or 1,
                drop_same_frames=self.options.drop_same_frames or 0,
            )
            log(f"sink {self.options.sink} ready")

    async def run(self):
        """Runs the ustreamer process. This long-running task should be added
        to the event loop to keep track of the ustreamer process."""
        if self._process is None:
            await self.start()

        assert self._process is not None

        try:
            result = await self._process.run()

            if result != 0:
                msg = "ustreamer process unexpectedly ended"
                raise RuntimeError(msg)

        except asyncio.CancelledError:
            pass

        finally:
            await self.stop()

    @property
    def running(self):
        return self._process and self._process.running

    async def stop(self, timeout=5):
        """Stop the ustreamer process.

        Attempts to gracefully shut down the process before forcibly killing it.
        """
        if not self.running:
            return

        assert self._process is not None

        log(f"stopping stream for {self.options.device}")

        proc = self._process
        sink = self._sink
        self._process = None
        self._sink = None

        if sink is not None:
            with contextlib.suppress(IOError):
                sink.close()

        await proc.stop()

    def snapshot(self):
        """Capture snapshot from ustreamer's shared memory."""
        # TODO: This is blocking, move it to a worker thread
        if self._sink is None:
            return None

        frame_data = self._sink.wait_frame()

        if frame_data is None:
            return None

        frame = SnapshotFrame(**frame_data)
        return frame

    @property
    def stream_url(self):
        return f"http://{self.options.host}:{self.options.port}/stream?advance_headers=1"


class MockUstreamerWorker(UstreamerWorker):
    def __init__(self, options=DEFAULT_OPTIONS):
        self.options = options

    @property
    def running(self):
        return True

    async def start(self):
        pass

    async def stop(self):
        pass

    async def run(self):
        try:
            await asyncio.sleep(60)
        except asyncio.CancelledError:
            pass

        finally:
            await self.stop()

    def snapshot(self):
        return None

    @property
    def stream_url(self):
        return f"http://{self.options.host}:{self.options.port}/stream?advance_headers=1"


if not HAS_USTREAMER:
    UstreamerWorker = MockUstreamerWorker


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

    def decode(self):
        return cv2.imdecode(np.asarray(bytearray(self.data), dtype=np.uint8), cv2.IMREAD_COLOR)
