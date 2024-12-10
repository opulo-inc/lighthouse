# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable


class PickAndPlaceError(Exception):
    """Base class for pick and place errors"""

    def __init__(self, msg: str | None = None, *args):
        if msg is None:
            msg = self.__doc__
        super().__init__(msg, *args)


class InvalidStateError(PickAndPlaceError):
    """Invalid state"""


class NotConnectedError(InvalidStateError):
    """Machine is not connected"""


class NotHomedError(InvalidStateError):
    """Machine has not been homed"""


class NotCalibratedError(InvalidStateError):
    """Machine has not been calibrated"""


class InvalidActionError(PickAndPlaceError):
    """Invalid action"""


class InvalidNozzleError(InvalidActionError):
    def __init__(self, actual: str, expected: Iterable[str], *args):
        super().__init__(f"Nozzle must be one of {', '.join(expected)}, got {actual}", *args)


class NozzleAlreadyHasPartError(InvalidActionError):
    def __init__(self, nozzle: str, *args):
        super().__init__(f"Can't pick, nozzle {nozzle} already has a part", *args)


class NozzleDoesntHavePartError(InvalidActionError):
    def __init__(self, nozzle: str, *args):
        super().__init__(f"Can't place, nozzle {nozzle} does not have a part", *args)


class CalibrationError(PickAndPlaceError):
    """Calibration failed"""


class InvalidStateCalibrationError(CalibrationError):
    """The machine isn't in the correct state to perform this calibration"""


class XYCalibrationError(CalibrationError):
    """Could not calibrate X/Y offset"""


class VisualSeekError(PickAndPlaceError):
    """Visually seeking to a target failed"""


class MeasurementError(PickAndPlaceError):
    """Measurement failed"""


class FiducialNotFoundError(MeasurementError):
    """Could not find fiducial"""


class MarkNotFoundError(MeasurementError):
    """Could not find mark"""
