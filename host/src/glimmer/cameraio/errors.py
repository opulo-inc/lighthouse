# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations


class CameraError(Exception):
    """Base class for all camera-related errors"""

    def __init__(self, msg: str | None = None, *args):
        if msg is None:
            msg = self.__doc__
        super().__init__(msg, *args)


class SnapshotError(CameraError):
    """Error occurred during snapshot()"""


class SnapshotNotSupportedError(SnapshotError):
    """The camera doesn't support snapshots or configuration is invalid."""


class ControlError(CameraError):
    """Error occurred while reading or writing controls"""


class ControlsNotSupportedError(ControlError):
    """The camera doesn't support controls"""


class ControlReadError(ControlError):
    """Error while reading device controls"""


class ControlWriteError(ControlError):
    """Error while writing device controls"""


class StreamingError(CameraError):
    """Error while streaming camera"""


class StreamingNotSupportedError(StreamingError):
    """The camera does not support streaming."""
