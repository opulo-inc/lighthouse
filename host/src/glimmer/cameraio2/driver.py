# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, override

from glimmer.common.result import Err, Result

from .model import Snapshot
from .model.controls import ControlList, ControlValuesMap
from .model.errors import ControlsNotSupportedError, Error, SnapshotError, StreamingNotSupportedError


class IDriver(Protocol):
    @property
    def supports_streaming(self) -> bool: ...
    @property
    def supports_controls(self) -> bool: ...
    @property
    def stream_url(self) -> str | None: ...

    def start_stream(self) -> Result[str, Error]: ...
    def stop_stream(self) -> None: ...

    def read_controls(self) -> Result[ControlList, Error]: ...

    def write_controls(self, controls: ControlValuesMap) -> Result[ControlList, Error]: ...

    def snapshot(self) -> Result[Snapshot, Error]:
        """Grabs a single frame from the camera"""
        ...

    # TODO: Wire up dynamic error events, since ustreamer can die in the middle of streaming.


@dataclass(slots=True, kw_only=True)
class BaseDriver(IDriver):
    """A driver that does not support any functionality, used as a default or placeholder when no camera is configured
    and as a base class for other drivers."""

    @property
    @override
    def supports_streaming(self) -> bool:
        return False

    @property
    @override
    def supports_controls(self) -> bool:
        return False

    @property
    @override
    def stream_url(self) -> str | None:
        return None

    @override
    def start_stream(self) -> Result[str, Error]:
        return Err(StreamingNotSupportedError())

    @override
    def stop_stream(self):
        pass

    @override
    def read_controls(self) -> Result[ControlList, Error]:
        return Err(ControlsNotSupportedError())

    @override
    def write_controls(self, controls) -> Result[ControlList, Error]:
        return Err(ControlsNotSupportedError())

    @override
    def snapshot(self) -> Result[Snapshot, Error]:
        return Err(SnapshotError("empty driver can not take snapshot"))
