# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable

from glimmer.common import canvas2d
from glimmer.vision import ImageGridChart, VisionImage


class PickAndPlaceError(Exception):
    """Base class for pick and place errors"""

    def __init__(self, msg: str | None = None, *args):
        if msg is None:
            msg = self.__doc__
        super().__init__(msg, *args)

    @property
    def message(self):
        return self.args[0]


class InvalidStateError(PickAndPlaceError):
    """Invalid state"""


class NotConnectedError(InvalidStateError):
    """Machine is not connected"""


class NotHomedError(InvalidStateError):
    """Machine has not been homed"""


class NotCalibratedError(InvalidStateError):
    """Machine has not been calibrated"""


class NotXYCalibratedError(NotCalibratedError):
    """Machine's X/Y axes have not been calibrated"""


class InvalidActionError(PickAndPlaceError):
    """Invalid action"""


class InvalidNozzleError(InvalidActionError):
    def __init__(self, actual: str, expected: Iterable[str], *args):
        super().__init__(f"Nozzle must be one of {', '.join(expected)}, got {actual}", *args)


class NozzleAlreadyHasPartError(InvalidActionError):
    def __init__(self, nozzle: str, *args):
        super().__init__(f"Can't pick, {nozzle} nozzle already has a part", *args)


class NozzleDoesntHavePartError(InvalidActionError):
    def __init__(self, nozzle: str, *args):
        super().__init__(f"Can't place, {nozzle} nozzle does not have a part", *args)


class NozzleDoesntHavePartPoseError(InvalidActionError):
    def __init__(self, nozzle: str, *args):
        super().__init__(f"Can't place, {nozzle} nozzle's part has not been aligned", *args)


class DetectionError(PickAndPlaceError):
    """Base class for detection errors"""

    image: VisionImage
    annotated_image: canvas2d.ImageLike | None

    def __init__(self, msg: str, *args, image: VisionImage, annotated_image: canvas2d.ImageLike | None = None):
        self.image = image
        self.annotated_image = annotated_image
        super().__init__(msg, *args)

    def create_chart(self) -> ImageGridChart:
        return self.image.timeline.create_chart()

    def save_chart(self, path: canvas2d.FSPathLike):
        return self.create_chart().save(path)
