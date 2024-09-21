# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Generator
from pathlib import Path

import linuxpy.video.device as v4l2

from .types import DeviceInfo, FormatInfo

_V4L_BY_PATH = Path("/dev/v4l/by-path")


def list_devices() -> list[DeviceInfo]:
    results = []

    device_paths = _V4L_BY_PATH.glob("*")

    for path in device_paths:
        info = get_device_info(path)

        if info is None:
            continue

        results.append(info)

    return results


def get_device_info(path: Path) -> DeviceInfo | None:
    dev = v4l2.Device(path, read_write=False)

    with dev:
        if dev.info is None:
            return None

        if len(dev.info.inputs) == 0:
            return None

        formats = list(_iter_device_formats(dev))
        info = DeviceInfo(
            path=str(path),
            driver=dev.info.driver,
            name=dev.info.card,
            formats=formats,
        )

    return info


def _iter_device_formats(dev: v4l2.Device) -> Generator[FormatInfo]:
    assert dev.info is not None
    for frame in dev.info.frame_sizes:
        frame_info = FormatInfo(
            width=frame.width,
            height=frame.height,
            format=frame.pixel_format.name,
            min_fps=int(frame.min_fps),
            max_fps=int(frame.max_fps),
        )
        yield frame_info


if __name__ == "__main__":
    from rich import print

    print("[green]Available video streaming devices:[/]")

    for device in list_devices():
        print(device)
