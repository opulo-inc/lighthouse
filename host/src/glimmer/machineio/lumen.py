# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from .pyserial_list_devices import list_devices


def find_lumen_serial_port() -> str | None:
    """Attempts to find the Lumen motherboard's serial port."""

    for device in list_devices():
        if device.usb_id == "0483:5740":
            return device.path
    return None
