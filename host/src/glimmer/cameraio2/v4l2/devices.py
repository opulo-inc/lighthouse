# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from glimmer.common.result import Err, Ok, Result

from ._linuxpy import v4l2
from .errors import DeviceError


@dataclass(slots=True, kw_only=True, frozen=True)
class DeviceInfo:
    """Basic information about a v4l2 device capable of video capture."""

    path: str
    driver: str
    name: str
    formats: Sequence[FormatInfo] = field(default_factory=list)


@dataclass(slots=True, kw_only=True, frozen=True)
class FormatInfo:
    """Information about a v4l2 video capture frame format"""

    format: str
    width: int
    height: int
    fps: int


def list_devices() -> list[DeviceInfo]:
    results = []

    device_paths = sorted(Path("/dev/v4l/by-path").glob("*"))
    seen_targets = set()

    for path in device_paths:
        resolved = path.resolve()
        if resolved in seen_targets:
            continue
        seen_targets.add(resolved)

        match read_device_info(path):
            case Ok(info):
                results.append(info)
            case _:
                continue

    return results


def read_device_info(path: Path) -> Result[DeviceInfo, DeviceError]:
    dev = v4l2.Device(path, read_write=False)

    try:
        with dev:
            if dev.info is None:
                return Err(DeviceError(str(path), "unable to read device info"))

            if len(dev.info.inputs) == 0:
                return Err(DeviceError(str(path), "device has no info"))

            formats = list(_read_device_formats(dev.info))
            info = DeviceInfo(
                path=str(path),
                driver=dev.info.driver,
                name=dev.info.card,
                formats=formats,
            )

            return Ok(info)

    except OSError as err:
        return Err(DeviceError(str(path), err.strerror or "unknown os error"))


def _read_device_formats(dev_info: v4l2.InfoEx) -> Generator[FormatInfo]:
    for frame in dev_info.frame_types:
        frame_info = FormatInfo(
            width=frame.width,
            height=frame.height,
            format=frame.pixel_format.name,
            fps=int(frame.max_fps),
        )
        yield frame_info


if __name__ == "__main__":
    from rich import print

    print("[green]Available video streaming devices:[/]")

    for device in list_devices():
        print(device)
