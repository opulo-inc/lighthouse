# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass, field

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry import Vec2, Vec3

from .robot import IRobot, TupleXYR


@dataclass(kw_only=True)
class Jogger[PositionT](ChangeNotifier):
    """A jogger adds basic *history* tracking to a *robot* (something that can move).

    This is useful for scenarios where the operator is expected to move the machine to measure something or to set
    some item's position. The jogger can track whether the machine was moved at all and can also save the position
    set by the operator before the machine performs autonomous movement (like iteratively measuring) and restore it
    afterwards.
    """

    robot: IRobot[PositionT] = field(repr=False)
    name: str = field(default="", repr=True, compare=True)

    saved: PositionT = field(init=False)
    """The currently committed position."""

    target: PositionT = field(init=False)
    """The position that move() is attempting to go to."""

    was_moved: bool = field(init=False, default=False)
    """True if the jogger has been `moved()` since the last call to `save()`, even if it was manually moved back to the original position."""

    is_moving: bool = field(init=False, default=False, repr=True, compare=False)

    def __post_init__(self):
        self.saved = self.position
        self.target = self.position

    @property
    def summary(self) -> Summary[PositionT]:
        """Get a summary of the Jogger's state. This is useful for activity classes since it makes exposing jogger
        information to the client relatively straightforward."""
        return Summary(
            name=self.name,
            was_moved=self.was_moved,
            saved=self.saved,
            target=self.target,
            position=self.position,
            is_moving=self.is_moving,
        )

    @property
    def position(self) -> PositionT:
        return self.robot.position()

    def move_safe_z(self):
        """Moves the robot to safe Z. Does not modify history, but does affect `was_moved`."""
        self.was_moved = True
        with self._move_context():
            self.robot.move_safe_z()

    @notify_listeners
    def move(self, position: PositionT, *, save: bool = False):
        self.target = position
        self.was_moved = True

        with self._move_context():
            self.robot.move(position)

        if save:
            self.save()

    @notify_listeners
    def save(self) -> PositionT:
        """Sets the current saved position to the robot's position."""
        position = self.robot.position()
        self.saved = position
        self.target = position
        self.was_moved = False
        return position

    @notify_listeners
    def restore(self) -> PositionT:
        """Moves the robot back to the saved position."""
        self.move(self.saved)
        self.was_moved = False
        return self.saved

    type CommitPosition = Callable[[], None]

    @contextmanager
    def checkpoint(self) -> Generator[CommitPosition]:
        """A context manager for saving and restoring the position.

        Upon entry, it saves the current position and returns a `commit` callback. Upon exit it:

        - Restores the saved position if `commit()` was not called.
        - Saves the new position if `commit()` was called.

        This is useful when you want to attempt some series of movements but return back to where you started when
        you're done, or optionally save a new position if some condition is true.
        """
        self.save()
        committer = _Committer()

        try:
            yield committer

        finally:
            if committer.called:
                self.save()
            else:
                self.restore()

    @contextmanager
    def _move_context(self):
        self.is_moving = True

        self.notify_listeners()

        try:
            yield

        finally:
            self.is_moving = False
            self.notify_listeners()


@dataclass(slots=True)
class _Committer:
    called: bool = False

    def __call__(self):
        self.called = True


@dataclass(kw_only=True, slots=True, frozen=True)
class Summary[PositionT]:
    name: str
    was_moved: bool
    saved: PositionT
    target: PositionT
    position: PositionT
    is_moving: bool


# NOTE: These are concrete subclasses to allow easier use, it is not strictly necessary to use these over the generic
# jogger classes.


@dataclass(kw_only=True)
class JoggerXY(Jogger[Vec2]):
    Summary = Summary[Vec2]
    IRobot = IRobot[Vec2]


@dataclass(kw_only=True)
class JoggerXYZ(Jogger[Vec3]):
    Summary = Summary[Vec3]
    IRobot = IRobot[Vec3]


@dataclass(kw_only=True)
class JoggerXYR(Jogger[TupleXYR]):
    Summary = Summary[TupleXYR]
    IRobot = IRobot[TupleXYR]
