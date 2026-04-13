# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path
from typing import Any

from glimmer.cameraio2.model import errors


class DeviceError(errors.DeviceError):
    def __init__(self, device: str | Path, message: str, *args) -> None:
        super().__init__(f"{device}: {message}", *args)


class ControlError(errors.ControlError):
    pass


class ControlReadError(ControlError):
    def __init__(self, device: str | Path, reason: str, *args) -> None:
        super().__init__(f"{device}: control read failed, {reason}", *args)


class ControlWriteError(ControlError):
    def __init__(self, device: str | Path, control: str, reason: str, *args) -> None:
        super().__init__(f"{device}: control {control} write failed, {reason}", *args)


class ControlNotFoundError(ControlError):
    def __init__(self, device: str | Path, control: str, message: str = "not found", *args) -> None:
        super().__init__(f"{device}: control {control} {message}", *args)


class ControlNotWritableError(ControlError):
    def __init__(self, device: str | Path, control: str, reason: str, *args) -> None:
        super().__init__(f"{device}: control {control} not writable, {reason}", *args)


class ControlValueError(ControlError):
    def __init__(self, device: str | Path, control: str, value: Any, *args) -> None:
        super().__init__(f"{device}: invalid value {value!r} for control {control}", *args)
