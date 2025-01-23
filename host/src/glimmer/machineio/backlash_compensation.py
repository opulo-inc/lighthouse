# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Generator
from typing import Protocol, override

import numpy as np

from glimmer.common.math import Vec2D


class IBacklashCompensation(Protocol):
    def apply(self, start: Vec2D, destination: Vec2D) -> Generator[Vec2D, None, None]: ...


class NoBacklashCompensation(IBacklashCompensation):
    @override
    def apply(self, start: Vec2D, destination: Vec2D):
        yield destination


class OneSidedBacklashCompensation(IBacklashCompensation):
    """Extremely basic backlash compensation using "one-sided approach".

    This compensates for backlash by making the machine always approach the destination from a specific direction. If
    the destination would cause the machine to approach from a different direction, and extra move is inserted to move
    the machine just past the destination and then move in the preferred direction to the destination. This is roughly
    the same as OpenPnP's `OneSidedOptimizedPositioning` [1].

    This tends to work out well enough for our purposes, though it can be a little jarring when jogging. More
    sophisticated compensation could be accomplished by actually measuring the real backlash per axis and applying
    it [2].

    NOTE: If we wanted to do more precise backlash compensation in glimmer, like OpenPnP's `DirectionalCompensation`,
    we'd need to "lie" about the machine position since `PickAndPlace` derives its `head_position` from the motion
    controller's position, which is in turn read from the reports from Marlin. In other words, we'd have to decouple
    the position reported by `MotionController` from the physical position reported by Marlin, and that does not sound
    fun or worth it at the moment. It might be better to look into Marlin's built-in functionality [3] or RepRapFirmware's
    approach [4].

    [1]: https://github.com/openpnp/openpnp/wiki/Backlash-Compensation
    [2]: https://reprap.org/wiki/Backlash
    [3]: https://marlinfw.org/docs/gcode/M425.html
    [4]: https://docs.duet3d.com/en/User_manual/Reference/Gcodes#m425-configure-backlash-compensation
    """

    def __init__(self, direction: Vec2D):
        super().__init__()
        self.direction = direction

    @override
    def apply(self, start: Vec2D, destination: Vec2D):
        # Check if the requested movement is in the preferred direction. If so, return it unchanged. If not,
        # yield a movement that position the machine just past the destination and another move to the destination
        # in the preferred direction.
        movement = destination - start

        dx, dy = 0, 0
        if movement.x != 0 and np.sign(movement.x) != np.sign(self.direction.x):
            dx = self.direction.x
        if movement.y != 0 and np.sign(movement.y) != np.sign(self.direction.y):
            dy = self.direction.y

        if dx != 0 or dy != 0:
            yield destination - Vec2D(dx, dy)
            yield destination
        else:
            yield destination
