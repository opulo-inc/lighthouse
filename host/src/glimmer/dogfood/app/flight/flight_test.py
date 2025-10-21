# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import threading
from collections.abc import Generator
from typing import Final

import pytest

from glimmer.common.geometry import Angle, Vec2
from glimmer.dogfood.app.flight.repository import Repository
from glimmer.dogfood.framework import Err, is_err_type
from glimmer.pnp.placement_pose import PlacementPose

from .flight import Flight
from .provider_stub import ProviderStub, create_align_result
from .review_align import ReviewAlign
from .types import Board
from .types.placement import (
    AlignedPlacement,
    AlignFailedPlacement,
    CancelledPlacement,
    DetectionOptions,
    DiscardedPlacement,
    FedPlacement,
    InitialPlacement,
    PartInfo,
    PickedPlacement,
    PlacedPlacement,
    PlacementInfo,
)

PLACEMENT_ONE: Final = InitialPlacement(
    info=PlacementInfo(
        name="one",
        board_name="board",
        part=PartInfo(
            name="part-one",
            nozzle="left",
            thickness=1,
            rotation_in_tape=Angle(),
            detection_options=DetectionOptions(
                size=1,
                light_sensitivity=1,
            ),
        ),
        pose=PlacementPose(
            name="part-one",
            local_position=Vec2(10, 15),
            local_rotation=Angle(),
        ),
    )
)
PLACEMENT_TWO: Final = InitialPlacement(
    info=PlacementInfo(
        name="two",
        board_name="board",
        part=PartInfo(
            name="part-two",
            nozzle="right",
            thickness=1,
            rotation_in_tape=Angle(),
            detection_options=DetectionOptions(
                size=1,
                light_sensitivity=1,
            ),
        ),
        pose=PlacementPose(
            name="part-two",
            local_position=Vec2(20, 25),
            local_rotation=Angle(),
        ),
    )
)
BOARD: Final = Board(name="board").with_placement(PLACEMENT_ONE, PLACEMENT_TWO)


@pytest.fixture
def provider() -> ProviderStub:
    return ProviderStub()


@pytest.fixture
def flight(provider: ProviderStub) -> Generator[Flight]:
    repository = Repository(boards={BOARD.name: BOARD})
    flight = Flight.create(repository=repository, provider=provider)

    yield flight

    flight.runner.stop()


def test_basic_step_by_step(provider: ProviderStub, flight: Flight):
    board_one = lambda: flight.repository.get_board("board")
    placement_one = lambda: flight.repository.get_placement("board", "one")
    placement_two = lambda: flight.repository.get_placement("board", "two")

    # First step starts the first point
    flight.runner.step_once()
    assert board_one().state == Board.State.IN_PROGRESS

    flight.runner.step_once()

    assert isinstance(placement_one(), FedPlacement)
    assert placement_one().info.part.name in provider.fed_

    flight.runner.step_once()
    assert isinstance(placement_one(), PickedPlacement)
    assert placement_one().info.part.name in provider.picked_

    flight.runner.step_once()
    assert isinstance(placement_one(), AlignedPlacement)
    assert placement_one().info.part.name in provider.aligned_

    flight.runner.step_once()
    assert isinstance(placement_one(), PlacedPlacement)
    assert placement_one().info.part.name in provider.placed_

    assert isinstance(placement_two(), InitialPlacement)

    flight.runner.step_once()
    assert isinstance(placement_two(), FedPlacement)

    flight.runner.step_once()
    assert isinstance(placement_two(), PickedPlacement)

    flight.runner.step_once()
    assert isinstance(placement_two(), AlignedPlacement)

    flight.runner.step_once()
    assert isinstance(placement_two(), PlacedPlacement)

    assert board_one().state == Board.State.COMPLETED

    flight.runner.step_once()

    assert flight.runner.step_once() is None


def test_basic_run_in_background(provider: ProviderStub, flight: Flight):
    board_one = lambda: flight.repository.get_board("board")
    placement_one = lambda: flight.repository.get_placement("board", "one")
    placement_two = lambda: flight.repository.get_placement("board", "two")

    flight.runner.run_until_completed(timeout=1)

    assert board_one().is_completed is True
    assert isinstance(placement_one(), PlacedPlacement)
    assert isinstance(placement_two(), PlacedPlacement)


def test_pause_while_busy(provider: ProviderStub, flight: Flight):
    placement = lambda: flight.repository.get_placement("board", "one")

    feed_called = threading.Event()
    can_continue = threading.Event()
    original_feed = provider.feed

    def patched_feed(part_info):
        feed_called.set()
        can_continue.wait()
        original = original_feed(part_info)
        return original

    provider.feed = patched_feed

    flight.runner.resume()

    # Wait until it's in the middle of performing an action before calling pause
    assert feed_called.wait()
    assert flight.runner.state == "running"

    flight.runner.pause()
    assert flight.runner.state == "paused"

    can_continue.set()
    flight.runner.wait_until_step_is_done(timeout=1)

    # At this point, flight should be paused after feed
    assert flight.runner.state == "paused"

    assert flight.repository.current_placement is placement()
    assert isinstance(placement(), FedPlacement), "runner should have paused just after feed()"

    flight.runner.step_once()

    assert flight.repository.current_placement is placement()
    assert isinstance(placement(), PickedPlacement), "stepping once should pick the placement"

    flight.runner.run_until_completed(timeout=1)


def test_cancel_on_align_error(provider: ProviderStub, flight: Flight):
    placement = lambda: flight.repository.get_placement("board", "one")

    provider.align_result_ = Err(ValueError())

    flight.runner.run_until_completed(timeout=1)

    p = placement()

    assert isinstance(p, CancelledPlacement)
    assert isinstance(p.previous, DiscardedPlacement)
    assert p.info.part.name in provider.discarded_

    assert isinstance(p.previous.previous, AlignFailedPlacement)
    assert is_err_type(p.previous.previous.align_result, ValueError)


def test_pause_on_align_error_and_retry_with_success(provider: ProviderStub, flight: Flight):
    placement_one = lambda: flight.repository.get_placement("board", "one")

    # Set the provider to return an err on the next align attempt
    provider.align_result_ = Err(ValueError("align error"))

    # Tell the runner to pause on the next failure
    flight.runner.pause_points.set_failed_pause_point(enabled=True)

    # Run through flight, which should advance through all steps until alignment, which should fail, which should cause
    # it to pause
    flight.runner.run_until_paused(timeout=1)

    p1 = placement_one()
    name = p1.info.part.name
    assert name in provider.fed_, "should have fed part"
    assert name in provider.picked_, "should have picked part"
    assert name in provider.aligned_, "should have attempted to align part"
    assert name not in provider.discarded_, "should not have been discarded"

    assert isinstance(p1, AlignFailedPlacement), "should have paused after align failed"

    align_result = p1.align_result
    assert is_err_type(align_result, ValueError), "align error should be set"
    assert align_result.error.args == ("align error",), "should be the error set in the provider"

    # This is where we'd expect to hand over control to the operator to review the alignment result and make
    # adjustments. For example, a `ReviewAlignActivity` would be spawned. If the operator wanted to retry the
    # alignment, the activity would call:

    flight.actions.clear_align(p1)

    # The activity can then hand control back to the runner. With the align result cleared, the runner should retry
    # aligning the part.

    # Set the provider to return ok on the next align attempt
    provider.align_result_ = create_align_result()

    # Resume flight, which should advance and finish everything successfully.
    flight.runner.run_until_completed(timeout=1)

    p1 = placement_one()
    assert isinstance(p1, PlacedPlacement), "should have completed the part"
    assert p1.info.part.name in provider.placed_, "should have placed part"
    assert p1.info.part.name not in provider.discarded_, "should not have been discarded"


def test_pause_on_align_error_and_retry_with_failure(provider: ProviderStub, flight: Flight):
    placement_one = lambda: flight.repository.get_placement("board", "one")

    provider.align_result_ = Err(ValueError("error one"))

    flight.runner.pause_points.set_failed_pause_point(enabled=True)
    flight.runner.run_until_paused(timeout=1)

    p1 = placement_one()
    assert isinstance(p1, AlignFailedPlacement), "should have paused after align failed"
    assert is_err_type(p1.align_result, ValueError)
    assert p1.align_result.error.args == ("error one",)

    # Clear the align, set the new error, and resume.
    flight.actions.clear_align(p1)
    provider.align_result_ = Err(ValueError("error two"))

    flight.runner.resume()
    flight.runner.run_until_paused(timeout=1)

    # It should retry alignment now and fail with the second error.
    p1 = placement_one()
    assert isinstance(p1, AlignFailedPlacement), "should have paused again after align failed"
    assert is_err_type(p1.align_result, ValueError)
    assert p1.align_result.error.args == ("error two",), "should have ended up with the second error"

    # Resume without clearing the failed align, which should mark the parts as cancelled and discard it.
    flight.runner.pause_points.set_failed_pause_point(enabled=False)
    flight.runner.run_until_completed(timeout=1)

    p1 = placement_one()
    assert isinstance(p1, CancelledPlacement), "should have been cancelled"
    assert p1.info.part.name in provider.discarded_, "should have been discarded"
    assert p1.info.part.name not in provider.placed_, "should not have been placed"


def test_pause_on_align_error_and_retry_with_failure_with_review_align(provider: ProviderStub, flight: Flight):
    # Same as test_pause_on_align_error_and_retry_with_failure() but using ReviewAlign helper
    placement_one = lambda: flight.repository.get_placement("board", "one")

    provider.align_result_ = Err(ValueError("error one"))

    flight.runner.pause_points.set_failed_pause_point(enabled=True)
    flight.runner.run_until_paused(timeout=1)

    p1 = placement_one()
    assert isinstance(p1, AlignFailedPlacement), "should have paused after align failed"

    assert flight.repository.current_placement is not None
    assert flight.repository.current_placement is placement_one()

    reviewer = ReviewAlign(
        flight=flight,
        placement=p1,
    )

    # Use the reviewer to start a re-attempt
    provider.align_result_ = Err(ValueError("error two"))
    reviewer.retry_align()

    flight.runner.run_until_paused(timeout=1)

    # It should retry alignment now and fail with the second error.
    p1 = placement_one()
    assert isinstance(p1, AlignFailedPlacement), "should have paused again on align failed"
    assert is_err_type(p1.align_result, ValueError)
    assert p1.align_result.error.args == ("error two",), "should have ended up with the second error"
    flight.runner.stop()
