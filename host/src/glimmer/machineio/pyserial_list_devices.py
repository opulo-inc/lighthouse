# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Implementation of SerialTextIO using PySerial"""

from pathlib import Path

import pydantic
from rich import print

from glimmer.common import system_info


class SerialDeviceInfo(pydantic.BaseModel):
    path: str = ""
    name: str = ""
    description: str = ""
    usb_id: str = ""
    paths: list[str] = pydantic.Field(default_factory=list)


def list_devices() -> list[SerialDeviceInfo]:
    # Specialized implementation over serial.tools.list_ports since we can make some assumptions about the ports we're
    # looking for. Users can still manually specify a full port path if needed.
    if system_info.is_linux():
        return list_devices_linux()
    return []


def list_devices_linux() -> list[SerialDeviceInfo]:
    devices: list[SerialDeviceInfo] = []
    devices_by_id = Path("/dev/serial/by-id").glob("*")

    for by_id_path in devices_by_id:
        # Note: we could use `udevadm info --json=short`, but it requires systemd > 255. Currently, Debian bookworm
        # (and thus Raspberry Pi OS) is on 247, so we have to do this a little bit more annoyingly. We could also
        # use libudev/libsystemd directly, but I don't want to write a ctypes wrapper if don't have to.

        dev_path = by_id_path.resolve()
        tty_name = dev_path.name
        sysinfo_dev_path = Path(f"/sys/class/tty/{tty_name}/device").resolve()
        sysinfo_usb_path = sysinfo_dev_path.parent
        usb_vendor_id = _try_read_text(sysinfo_usb_path / "idVendor", "Unknown")
        usb_product_id = _try_read_text(sysinfo_usb_path / "idProduct", "Unknown")
        usb_manufacturer = _try_read_text(sysinfo_usb_path / "manufacturer", "Unknown")
        usb_product = _try_read_text(sysinfo_usb_path / "product", "Unknown")

        by_path_path = None
        for by_path_path in Path("/dev/serial/by-path").glob("*"):
            if by_path_path.resolve() == dev_path:
                break

        info = SerialDeviceInfo(
            path=str(dev_path),
            name=f"{usb_product}",
            description=f"{usb_manufacturer} {usb_product} ({usb_vendor_id}:{usb_product_id})",
            usb_id=f"{usb_vendor_id}:{usb_product_id}",
            paths=[str(p) for p in (by_id_path, by_path_path, dev_path) if p is not None],
        )

        devices.append(info)

    return devices


def _try_read_text(path: Path, default: str = "") -> str:
    try:
        return path.read_text().strip()
    except OSError:
        return default


if __name__ == "__main__":
    for device in list_devices():
        print(device)
