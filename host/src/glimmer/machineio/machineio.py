# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Protocol, override

from .gcodeio import IGCodeIO
from .i2cio import II2CIO
from .motion_controller import IMotionController
from .rs485io import IRS485IO

if TYPE_CHECKING:
    from glimmer.photonio.photonio import PhotonIO


class IMachineIO(Protocol):
    """A simple container for machine-related IO instances."""

    # NOTE: getters are used instead of plain attributes since pyright limits how subclasses can override mutable
    # attributes, making it impossible to have more specific types for these on subclasses. Using getters lets pyright
    # see this as readonly, allowing them to be covariant.
    # See: https://github.com/microsoft/pyright/issues/7840

    def gcodeio(self) -> IGCodeIO: ...
    def i2cio(self) -> II2CIO: ...
    def rs485io(self) -> IRS485IO: ...
    def photonio(self) -> PhotonIO: ...
    def motion(self) -> IMotionController: ...

    def startup(self): ...
    def shutdown(self): ...

    def connect(self, port: str | None = None): ...
    def disconnect(self): ...


@dataclass(kw_only=True)
class MachineIOStub(IMachineIO):
    gcodeio_: IGCodeIO
    i2cio_: II2CIO
    rs485io_: IRS485IO
    photonio_: PhotonIO
    motion_: IMotionController

    @override
    def gcodeio(self) -> IGCodeIO:
        return self.gcodeio_

    @override
    def i2cio(self) -> II2CIO:
        return self.i2cio_

    @override
    def rs485io(self) -> IRS485IO:
        return self.rs485io_

    @override
    def photonio(self) -> PhotonIO:
        return self.photonio_

    @override
    def motion(self) -> IMotionController:
        return self.motion_

    @override
    def startup(self):
        pass

    @override
    def shutdown(self):
        pass

    @override
    def connect(self, port: str | None = None):
        pass

    @override
    def disconnect(self):
        pass
