# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec2

from .jogger import IRobot, Jogger


@dataclass(slots=True, kw_only=True)
class RobotStub(IRobot[Vec2]):
    position_: Vec2
    safe_z_called_: bool = False

    @override
    def position(self):
        return self.position_

    @override
    def move(self, position):
        self.position_ = position

    @override
    def move_safe_z(self):
        self.safe_z_called_ = True


def test_init():
    start = Vec2(10, 20)
    robot = RobotStub(position_=start)

    jogger = Jogger(robot=robot, name="test_jogger")

    assert jogger.position == start
    assert jogger.saved == start
    assert jogger.target == start
    assert not jogger.was_moved
    assert not jogger.is_moving


def test_move_save_restore():
    start = Vec2(0, 0)
    robot = RobotStub(position_=start)
    jogger = Jogger(robot=robot)

    # Move without saving
    p1 = Vec2(10, 10)
    jogger.move(p1)
    assert jogger.position == p1
    assert jogger.was_moved is True
    assert jogger.saved == start

    # Test saving
    jogger.save()
    assert jogger.position == p1
    assert jogger.was_moved is False
    assert jogger.saved == p1

    # Moving again should set the was_moved flag
    jogger.move(Vec2(20, 20))
    assert jogger.position != p1
    assert jogger.was_moved is True
    assert jogger.saved == p1

    # Restore should move back to the saved position and clear flags
    jogger.restore()
    assert jogger.position == p1
    assert jogger.was_moved is False
    assert jogger.saved == p1

    # Restoring again should have no observable effect
    jogger.restore()
    assert jogger.position == p1
    assert jogger.was_moved is False
    assert jogger.saved == p1

    # Move to another position and save.
    p2 = Vec2(20, 20)
    jogger.move(p2, save=True)
    assert jogger.position == p2
    assert jogger.was_moved is False
    assert jogger.saved == p2


def test_checkpoint():
    start = Vec2(0, 0)
    robot = RobotStub(position_=start)
    jogger = Jogger(robot=robot)

    # Test checkpoint without commit
    with jogger.checkpoint() as commit:
        jogger.move(Vec2(10, 20))
        jogger.move(Vec2(30, 40))

    assert jogger.position == start
    assert jogger.was_moved is False
    assert jogger.saved == start

    # Test checkpoint with commit
    p1 = Vec2(50, 60)
    with jogger.checkpoint() as commit:
        jogger.move(p1)
        commit()

    assert jogger.position == p1
    assert jogger.saved == p1
    assert jogger.was_moved is False
