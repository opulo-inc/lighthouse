# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Types designed to match ustreamer's response for /state and command-line options

See:
- https://github.com/pikvm/ustreamer/blob/79bbafdc98a65bfac6551505c8d20313dfa0b785/src/ustreamer/http/server.c#L455
- https://github.com/pikvm/ustreamer/blob/79bbafdc98a65bfac6551505c8d20313dfa0b785/src/ustreamer/options.c
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field


class Encoder(BaseModel):
    quality: int = 0
    type: str = "HW"


class Resolution(BaseModel):
    height: int = 640
    width: int = 480


class Source(BaseModel):
    captured_fps: int = 0
    desired_fps: int = 0
    online: bool = True
    resolution: Resolution = Field(default_factory=Resolution)


class Stream(BaseModel):
    clients: int = 0
    clients_stat: dict[str, Any] = Field(default_factory=dict)
    queued_fps: int = 0


class StateResult(BaseModel):
    encoder: Encoder = Field(default_factory=Encoder)
    instance_id: str = ""
    source: Source = Field(default_factory=Source)
    stream: Stream = Field(default_factory=Stream)

    @classmethod
    def from_options(cls, options: Options):
        resolution = options.resolution or DEFAULT_OPTIONS.resolution or "640x480"
        width, height = resolution.split("x")

        result = cls(
            encoder=Encoder(
                quality=options.quality or DEFAULT_OPTIONS.quality or 0,
                type=options.encoder or DEFAULT_OPTIONS.encoder or "SW",
            ),
            instance_id=options.instance_id or DEFAULT_OPTIONS.instance_id or "",
            source=Source(
                resolution=Resolution(width=int(width), height=int(height)),
            ),
            stream=Stream(),
        )
        return result


class StateResponse(BaseModel):
    """ustreamer's /state response"""

    ok: bool = True
    result: StateResult = Field(default_factory=StateResult)


class Options(BaseModel):
    """A subset of ustreamer's command-line options, mostly limited to the ones we actually use."""

    # Capturing options
    device: str | None  # /dev/video0
    resolution: str | None = None  # 640x480
    format: Literal["YUYV", "UYVY", "RGB565", "RGB24", "MJPEG", "JPEG"] | None = None  # yvuv
    io_method: Literal["MMAP", "USERPTR"] | None = None  # MMAP
    desired_fps: int | None = None
    min_frame_size: int | None = None  # 128 bytes
    persistent: bool | None = None  # False
    buffers: int | None = None  # max(num_cpus, 4) + 1
    workers: int | None = None  # max(num_cpus, 4)
    quality: int | None = None  # 80
    encoder: Literal["CPU", "HW", "M2M-VIDEO", "M2M-IMAGE", "NOOP"] | None = None  # "CPU"
    blank: Path | None = None  # None
    last_as_blank: int | None = None  # None
    slowdown: bool | None = None  # False
    device_timeout: int | None = None  # 1s
    device_error_delay: int | None = None  # 1s

    # Image control options
    image_default: bool | None = None  # False
    # ... others elided

    # HTTP server options
    host: str | None = None  # 127.0.0.1
    port: int | None = None  # 8080
    tcp_nodelay: bool | None = None  # False
    allow_origin: str | None = None  # None
    instance_id: str | None = None  # ""
    server_timeout: int | None = None  # 10s

    # JPEG sink options
    sink: str | None = None
    sink_mode: str | None = None
    sink_rm: bool | None = None
    sink_client_ttl: int | None = None  # 10s
    sink_timeout: int | None = None  # 1s

    # Process options
    exit_on_parent_death: bool | None = None  # False
    process_name_prefix: str | None = None  # None

    # Logging options
    log_level: Literal[0, 1, 2, 3] | None = None  # 0 (info)
    perf: bool | None = None  # same as log_level=1
    verbose: bool | None = None  # same as log_level=2
    debug: bool | None = None  # same as log_level=3
    force_log_colors: bool | None = None
    no_log_colors: bool | None = None


DEFAULT_OPTIONS = Options(
    device="/dev/video0",
    resolution="640x480",
    format="YUYV",
    io_method="MMAP",
    min_frame_size=128,
    persistent=False,
    buffers=5,
    workers=4,
    quality=89,
    encoder="CPU",
    slowdown=False,
    device_timeout=1,
    device_error_delay=1,
    image_default=False,
    host="127.0.0.1",
    port=8080,
    tcp_nodelay=False,
    instance_id="",
    server_timeout=10,
    sink_client_ttl=10,
    sink_mode="660",
    sink_rm=False,
    sink_timeout=1,
    exit_on_parent_death=False,
    log_level=0,
)


def create_options_parser():
    parser = argparse.ArgumentParser(formatter_class=argparse.ArgumentDefaultsHelpFormatter)
    _ = parser.add_argument("--device", "-d", type=str, default=DEFAULT_OPTIONS.device)
    _ = parser.add_argument("--resolution", "-r", type=str, default=DEFAULT_OPTIONS.resolution)
    _ = parser.add_argument(
        "--format",
        "-m",
        type=str,
        choices=["YUYV", "UYVY", "RGB565", "RGB24", "MJPEG", "JPEG"],
        default=DEFAULT_OPTIONS.format,
    )
    _ = parser.add_argument("--desired-fps", "-f", type=int, default=DEFAULT_OPTIONS.desired_fps)
    _ = parser.add_argument("--min-frame-size", "-z", type=int, default=DEFAULT_OPTIONS.min_frame_size)
    _ = parser.add_argument("--persistent", "-n", action="store_true", default=DEFAULT_OPTIONS.persistent)
    _ = parser.add_argument("--buffers", "-b", type=int, default=DEFAULT_OPTIONS.buffers)
    _ = parser.add_argument("--workers", "-w", type=int, default=DEFAULT_OPTIONS.workers)
    _ = parser.add_argument("--quality", "-q", type=int, default=DEFAULT_OPTIONS.quality)
    _ = parser.add_argument(
        "--encoder",
        "-c",
        type=str,
        choices=["CPU", "HW", "M2M-VIDEO", "M2M-IMAGE", "NOOP"],
        default=DEFAULT_OPTIONS.encoder,
    )
    _ = parser.add_argument("--blank", "-k", type=str, default=DEFAULT_OPTIONS.blank)
    _ = parser.add_argument("--last-as-blank", "-K", type=int, default=DEFAULT_OPTIONS.last_as_blank)
    _ = parser.add_argument("--slowdown", "-l", action="store_true", default=DEFAULT_OPTIONS.slowdown)
    _ = parser.add_argument("--device-timeout", type=int, default=DEFAULT_OPTIONS.device_timeout)
    _ = parser.add_argument("--device-error-delay", type=int, default=DEFAULT_OPTIONS.device_error_delay)
    _ = parser.add_argument("--image-default", action="store_true", default=DEFAULT_OPTIONS.image_default)
    _ = parser.add_argument("--host", "-s", type=str, default=DEFAULT_OPTIONS.host)
    _ = parser.add_argument("--port", "-p", type=str, default=DEFAULT_OPTIONS.port)
    _ = parser.add_argument("--tcp-nodelay", action="store_true", default=DEFAULT_OPTIONS.tcp_nodelay)
    _ = parser.add_argument("--allow-origin", type=str, default=DEFAULT_OPTIONS.allow_origin)
    _ = parser.add_argument("--instance-id", type=str, default=DEFAULT_OPTIONS.instance_id)
    _ = parser.add_argument("--server-timeout", type=int, default=DEFAULT_OPTIONS.server_timeout)
    _ = parser.add_argument("--sink", type=str, default=DEFAULT_OPTIONS.sink)
    _ = parser.add_argument("--sink-mode", type=str, default=DEFAULT_OPTIONS.sink_mode)
    _ = parser.add_argument("--sink-rm", action="store_true", default=DEFAULT_OPTIONS.sink_rm)
    _ = parser.add_argument("--sink-client-ttl", type=int, default=DEFAULT_OPTIONS.sink_client_ttl)
    _ = parser.add_argument("--sink-timeout", type=int, default=DEFAULT_OPTIONS.sink_timeout)
    _ = parser.add_argument("--exit-on-parent-death", action="store_true", default=DEFAULT_OPTIONS.exit_on_parent_death)
    _ = parser.add_argument("--process-name-prefix", type=str, default=DEFAULT_OPTIONS.process_name_prefix)
    _ = parser.add_argument("--log-level", type=int, default=DEFAULT_OPTIONS.log_level)
    _ = parser.add_argument("--perf", action="store_true")
    _ = parser.add_argument("--verbose", action="store_true")
    _ = parser.add_argument("--debug", action="store_true")
    _ = parser.add_argument("--force-log-colors", action="store_true")
    _ = parser.add_argument("--no-log-colors", action="store_true")
    _ = parser.add_argument("--version", "-v", action="store_true")
    _ = parser.add_argument("--features", action="store_true")

    return parser
