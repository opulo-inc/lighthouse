# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations


class Error(Exception):
    """Base class for all camera-related errors"""

    def __init__(self, msg: str | None = None, *args):
        if msg is None:
            msg = self.__doc__
        super().__init__(msg, *args)


class DeviceError(Error):
    """Error related to the camera device, such as it being disconnected or inaccessible."""


class SnapshotError(Error):
    """Error occurred during snapshot()"""


class ControlError(Error):
    """Error occurred while reading or writing controls"""


class ControlsNotSupportedError(ControlError):
    """The camera doesn't support controls"""


class StreamingError(Error):
    """Error while streaming camera"""


class StreamingNotSupportedError(StreamingError):
    """The camera does not support streaming."""
