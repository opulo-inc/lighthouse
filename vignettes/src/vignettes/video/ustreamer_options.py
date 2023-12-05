# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import dataclasses
from pathlib import Path


@dataclasses.dataclass(kw_only=True, slots=True)
class UstreamerOptions:
    # Capturing options
    device: str
    resolution: str | None = None  # 640x480
    format: str | None = None  # yvuv  # noqa: A003
    desired_fps: int | None = None
    min_frame_size: int | None = None  # 128 bytes
    persistent: bool | None = True
    dv_timings: bool | None = None
    buffers: int | None = None
    workers: int | None = None
    quality: int | None = None  # 80
    encoder: str | None = None  # CPU, HW, M2M-VIDEO, M2M-IMAGE, or NOOP
    blank: Path | None = None
    last_as_blank: int | None = None
    slowdown: bool | None = None
    device_timeout: int | None = None  # 1s
    device_error_delay: int | None = None  # 1s
    m2m_device: str | None = None

    # Image control options
    image_default: bool | None = None
    # ... others elided

    # HTTP server options
    host: str | None = None  # 127.0.0.1
    port: str | None = None  # 8080
    unix: str | None = None
    unix_rm: bool | None = None
    user: str | None = None
    passwd: str | None = None
    static: Path | None = None
    drop_same_frames: int | None = None
    fake_resolution: str | None = None
    tcp_nodelay: bool | None = None
    allow_origin: str | None = None
    instance_id: str | None = None
    server_timeout: int | None = None  # 10s

    # JPEG sink options
    sink: str | None = None
    sink_mode: str | None = None
    sink_rm: bool | None = None
    sink_client_ttl: int | None = None  # 10s
    sink_timeout: int | None = None  # 1s

    # H264 sink options
    h264_sink: str | None = None
    h264_sink_mode: str | None = None
    h264_sink_rm: bool | None = None
    h264_sink_client_ttl: int | None = None  # 10s
    h264_sink_timeout: int | None = None  # 1s
    h264_bitrate: int | None = None  # 5000kbs
    h264_gop: int | None = None  # 30
    h264_m2m_device: str | None = None

    # Process options
    exit_on_parent_death: bool | None = None
    exit_on_no_clients: int | None = None
    process_name_prefix: str | None = None
    notify_parent: bool | None = None

    # Logging options
    log_level: int | None = None  # 0 (info)
    perf: bool | None = None  # same as log_level=1
    verbose: bool | None = None  # same as log_level=2
    debug: bool | None = None  # same as log_level=3
    force_log_colors: bool | None = None
    no_log_colors: bool | None = None

    LOG_LEVEL_INFO = 0
    LOG_LEVEL_PERF = 1
    LOG_LEVEL_VERBOSE = 2
    LOG_LEVEL_DEBUG = 3

    def to_command_line(self):
        out = []
        for field in dataclasses.fields(self):
            v = getattr(self, field.name)
            k = field.name.replace("_", "-")
            if v is None:
                continue

            if v is True:
                out.append(f"--{k}")
            elif isinstance(v, int):
                out.append(f"--{k}={v}")
            else:
                out.append(f"--{k}={v}")

        return out
