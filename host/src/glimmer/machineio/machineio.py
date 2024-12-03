# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import Protocol, override

from glimmer.photonio.photonio import PhotonIO

from .gcodeio import IGCodeIO
from .i2cio import II2CIO
from .motion_controller import IMotionController
from .rs485io import IRS485IO


class IMachineIO(Protocol):
    """A simple container for machine-related IO instances."""

    # NOTE: getters are used instead of plain attributes since pyright limits how subclassees can override mutable
    # attributes, making it impossible to have more specific types for these on subclasses. Using getters lets pyright
    # see this as readonly, allowing them to be covariant.
    # See: https://github.com/microsoft/pyright/issues/7840

    def gcodeio(self) -> IGCodeIO: ...
    def i2cio(self) -> II2CIO: ...
    def rs485io(self) -> IRS485IO: ...
    def photonio(self) -> PhotonIO: ...
    def motion(self) -> IMotionController: ...


class MachineIOStub(IMachineIO):
    def __init__(
        self, *, gcodeio: IGCodeIO, i2cio: II2CIO, rs485io: IRS485IO, photonio: PhotonIO, motion: IMotionController
    ) -> None:
        super().__init__()
        self._gcodeio: IGCodeIO = gcodeio
        self._i2cio: II2CIO = i2cio
        self._rs485io: IRS485IO = rs485io
        self._photonio: PhotonIO = photonio
        self._motion: IMotionController = motion

    @override
    def gcodeio(self) -> IGCodeIO:
        return self._gcodeio

    @override
    def i2cio(self) -> II2CIO:
        return self._i2cio

    @override
    def rs485io(self) -> IRS485IO:
        return self._rs485io

    @override
    def photonio(self) -> PhotonIO:
        return self._photonio

    @override
    def motion(self) -> IMotionController:
        return self._motion
