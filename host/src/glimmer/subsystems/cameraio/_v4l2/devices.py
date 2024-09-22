# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Generator
from pathlib import Path

import linuxpy.video.device as v4l2

from glimmer.common.result import Err, Ok, Result, is_err

from .types import DeviceInfo, FormatInfo, V4L2Error

_V4L_BY_PATH = Path("/dev/v4l/by-path")


def list_devices() -> list[DeviceInfo]:
    results = []

    device_paths = _V4L_BY_PATH.glob("*")

    for path in device_paths:
        result = get_device_info(path)

        if is_err(result):
            continue

        results.append(result.unwrap())

    return results


def get_device_info(path: Path) -> Result[DeviceInfo, V4L2Error]:
    dev = v4l2.Device(path, read_write=False)

    try:
        with dev:
            if dev.info is None:
                return Err(V4L2Error(f"no info available for {path}"))

            if len(dev.info.inputs) == 0:
                return Err(V4L2Error(f"no inputs for {path}"))

            formats = list(_iter_device_formats(dev))
            info = DeviceInfo(
                path=str(path),
                driver=dev.info.driver,
                name=dev.info.card,
                formats=formats,
            )

            return Ok(info)

    except OSError as err:
        return Err(V4L2Error.wrap(f"couldn't read device info for {path}", err))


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
