# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import InitVar, dataclass, field
from typing import Literal

import pytest

from glimmer.common import resources
from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app.config.job_config import JobConfig
from glimmer.dogfood.app.feeders.adapters import ConfigAdapter as FeederConfigAdapter
from glimmer.dogfood.app.feeders.photon_feeders import PhotonFeeders
from glimmer.dogfood.framework import ActivityScenarioProxy, ApplicationScenario
from glimmer.dogfood.framework.result import is_ok
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.pnp_simulation import create_settings_from_simulator
from glimmer.simulator import BackgroundShell, CameraIOShell, Simulator

from .flight import Flight
from .flight_activity import FlightActivity
from .pnp_provider import Provider
from .repository import Repository
from .review_align_activity import ReviewAlignActivity
from .review_feed_activity import ReviewFeedActivity
from .review_pick_activity import ReviewPickActivity
from .simulator_placement_checker import CheckBoardResult, SimulatorPlacementChecker
from .types.placement import (
    AlignedPlacement,
    AlignFailedPlacement,
    CancelledPlacement,
    DetectionOptions,
    DiscardedPlacement,
    FeedFailedPlacement,
    InitialPlacement,
    PickedPlacement,
    Placement,
)


@pytest.fixture
def simulator(virtual_serial_simulator_shell: BackgroundShell) -> Simulator:
    simulator = virtual_serial_simulator_shell.simulator
    simulator.reset()
    return virtual_serial_simulator_shell.simulator


@pytest.fixture
def provider(simulator: Simulator, virtual_serial_simulator_machineio) -> Provider:
    machineio = virtual_serial_simulator_machineio

    cameraio = CameraIOShell(simulator_=simulator)

    pnp = PickAndPlace(
        motion=machineio.motion(),
        cameraio=cameraio,
        settings=create_settings_from_simulator(simulator),
    )

    assert pnp.settings.top_camera.settle_time == 0
    assert pnp.settings.bottom_camera.settle_time == 0

    feeders = PhotonFeeders(photonio=machineio.photonio())

    pnp.set_homed()
    pnp.set_xy_calibrated()

    return Provider(pnp_=pnp, feeders_=feeders)


@dataclass(kw_only=True)
class Helper:
    name: InitVar[str] = "ring-light-two"
    simulator: Simulator
    provider: Provider
    debug_image_name: str | None = None

    checker: SimulatorPlacementChecker = field(init=False)
    config: JobConfig = field(init=False)
    repository: Repository = field(init=False)
    flight: Flight = field(init=False)
    scenario: ApplicationScenario = field(init=False, default_factory=ApplicationScenario)
    activity: ActivityScenarioProxy[FlightActivity] = field(init=False)
    check_placements_result: CheckBoardResult | None = field(init=False, default=None)

    def __post_init__(self, name: str):
        self.checker = SimulatorPlacementChecker.load(
            simulator=self.simulator,
            path=resources.path(f"configs/{name}/simulator.toml"),
        )
        self.config = JobConfig.load(resources.path(f"configs/{name}"))

        FeederConfigAdapter(config=self.config, photon_feeders=self.provider.feeders_).update_photon_feeders()
        self.provider.feeders_.initialize_feeders()

        self.repository = Repository.create(job_config=self.config)
        self.flight = Flight.create(provider=self.provider, repository=self.repository)

        self.activity = self.scenario.launch(FlightActivity(flight=self.flight))

    @property
    def checkable_placements(self):
        for board in self.repository.boards.values():
            for placement in board.placements.values():
                yield (placement.info.pose, placement.info.part.name)

    @property
    def review_feed_activity(self) -> ActivityScenarioProxy[ReviewFeedActivity]:
        return self.scenario.activity(ReviewFeedActivity)

    @property
    def review_pick_activity(self) -> ActivityScenarioProxy[ReviewPickActivity]:
        return self.scenario.activity(ReviewPickActivity)

    @property
    def review_align_activity(self) -> ActivityScenarioProxy[ReviewAlignActivity]:
        return self.scenario.activity(ReviewAlignActivity)

    def simulator_feeder(self, index: int):
        return self.simulator.lumen.photon.feeders[index]

    def setup_feeder_error(self, index: int = 1):
        feeder = self.simulator.lumen.photon.feeders[index]
        feeder.last_feed_status = "unknown_error"

    def clear_feeder_error(self, index: int = 1):
        feeder = self.simulator.lumen.photon.feeders[index]
        feeder.last_feed_status = "success"

    def setup_align_error(self):
        # Modify the detection parameters for R1 so that part detection fails.
        r1 = self.repository.get_placement("ring-light", "R1")
        good_options = r1.info.part.detection_options
        self.repository.save_detection_options(
            r1.info.part.name,
            DetectionOptions(
                size=0,
                light_sensitivity=100,
            ),
        )
        return good_options

    def run_until_paused(self):
        self.flight.runner.run_until_paused(timeout=3)

    def run_until_complete(self):
        self.flight.runner.run_until_completed(timeout=3)

    def wait_until_step_is_done(self):
        self.flight.runner.wait_until_step_is_done(timeout=3)

    def check_placements(self, *, exclude: Iterable[str] | None = None) -> CheckBoardResult:
        result = self.checker.check_board(placements=self.checkable_placements, exclude=exclude)

        if self.debug_image_name:
            result.save_images(self.debug_image_name)

        return result

    def assert_placement[P: Placement](self, type_: type[P], board_name: str, placement_name: str, msg: str) -> P:
        placement = self.repository.get_placement(board_name, placement_name)
        assert isinstance(placement, type_), msg
        return placement

    def assert_current_placement[P: Placement](self, type_: type[P], name: str, msg: str) -> P:
        current_placement = self.repository.current_placement
        assert isinstance(current_placement, type_), msg
        assert current_placement.info.name == name, msg
        return current_placement

    def simulator_nozzle(self, nozzle: Literal["left", "right"] = "left"):
        return self.simulator.lumen.left_nozzle if nozzle == "left" else self.simulator.lumen.right_nozzle

    def assert_nozzle_has_part(self, nozzle: Literal["left", "right"], part: str | None):
        simulator_nozzle = self.simulator_nozzle(nozzle)

        simulator_part = simulator_nozzle.part()

        if part is None:
            assert simulator_part is None, f"{nozzle} nozzle should not have a part"
            return

        part_name = self.checker.parts[part].name

        assert simulator_part is not None, f"{nozzle} nozzle should have part {part_name}"
        assert simulator_part.definition.name == part_name, f"{nozzle} nozzle should have part {part_name}"


type HelperFactory = Callable[..., Helper]


@pytest.fixture
def helper_factory(simulator: Simulator, provider: Provider, save_debug_image_name: str | None) -> HelperFactory:
    print(f"{save_debug_image_name=}")

    def factory(name: str = "ring-light-two") -> Helper:
        return Helper(
            name=name,
            simulator=simulator,
            provider=provider,
            debug_image_name=save_debug_image_name,
        )

    return factory


@pytest.fixture
def helper(helper_factory):
    helper = helper_factory()

    try:
        yield helper
    finally:
        helper.flight.runner.stop()


@pytest.mark.slow
@pytest.mark.parametrize(
    "name",
    [
        "ftp",
        "ring-light",
        pytest.param("hydrogen", marks=pytest.mark.xfail(reason="diode alignment isn't quite right")),
    ],
)
def test_full_job(helper_factory: HelperFactory, name: str):
    helper = helper_factory(name)
    helper.run_until_complete()
    helper.check_placements().assert_succeeded()


def test_step_through_basic_job(helper: Helper):
    activity = helper.activity

    assert activity.state().runner_state == "paused", "should start paused"
    activity.actions.step_once()

    assert activity.state().runner_state == "paused", "should still be paused"
    assert activity.state().current_board_name == "ring-light", "should be on the first board"

    while activity.state().runner_state != "completed":
        activity.actions.step_once()

    helper.check_placements().assert_succeeded()


def test_continue_if_feed_fails(helper: Helper):
    # Disable the first feeder, which should be the one for the resistor R1
    helper.setup_feeder_error(1)

    # Run flight as usual.
    helper.run_until_complete()

    # Check that R1 failed
    r1 = helper.assert_placement(
        CancelledPlacement,
        "ring-light",
        "R1",
        "R1 should have been cancelled",
    )
    assert isinstance(r1.previous, FeedFailedPlacement), "R1 should have been cancelled due to feed failing"

    # All other placements should have succeeded
    helper.check_placements(exclude=["R1"]).assert_succeeded()


def test_continue_if_align_fails(helper: Helper):
    # Modify the detection parameters for R1 so that part detection fails.
    helper.setup_align_error()

    # Run flight as usual, it should complete even though one placement failed.
    helper.run_until_complete()

    # Check that R1 failed
    r1 = helper.assert_placement(
        CancelledPlacement,
        "ring-light",
        "R1",
        "R1 should have been cancelled",
    )
    assert isinstance(r1.previous, DiscardedPlacement), "R1 should have been discarded"
    assert isinstance(r1.previous.previous, AlignFailedPlacement), "R1 should have been cancelled due to align failing"

    # All other placements should have succeeded
    helper.check_placements(exclude=["R1"]).assert_succeeded()


def test_skip_placement_before_starting(helper: Helper):
    # Cancel R1 before even starting the job
    helper.activity.actions.skip_placement(board_name="ring-light", placement_name="R1")

    # Run flight as usual.
    helper.run_until_complete()

    # Check that R1 was skipped
    r1 = helper.assert_placement(
        CancelledPlacement,
        "ring-light",
        "R1",
        "R1 should have been cancelled",
    )
    assert isinstance(r1.previous, InitialPlacement), "R1 should have not been started"

    # All other placements should have succeeded
    helper.check_placements(exclude=["R1"]).assert_succeeded()


def test_skip_placement_after_pick(helper: Helper):
    # Cancel R1 after it's been picked
    helper.activity.actions.set_placement_pause_point(
        board_name="ring-light",
        placement_name="R1",
        phase="pick",
        enabled=True,
    )
    helper.run_until_paused()

    helper.activity.actions.skip_placement(board_name="ring-light", placement_name="R1")
    helper.activity.actions.resume()

    # Finish flight as usual.
    helper.run_until_complete()

    # Check that R1 was skipped
    r1 = helper.assert_placement(
        CancelledPlacement,
        "ring-light",
        "R1",
        "R1 should have been cancelled",
    )
    assert isinstance(r1.previous, DiscardedPlacement), "R1 should have been discarded"

    # All other placements should have succeeded
    helper.check_placements(exclude=["R1"]).assert_succeeded()


def test_operator_in_the_loop_retry_feed(helper: Helper):
    # Disable the first feeder, which should be the one for the resistor R1
    helper.setup_feeder_error(1)

    # Set pause point and run until it hits it
    helper.activity.actions.set_failed_pause_point(enabled=True)

    helper.run_until_paused()

    # Should now be paused due to FeedFailed
    helper.assert_current_placement(
        FeedFailedPlacement,
        "R1",
        "should have paused on feed failed for R1",
    )

    # Should have pushed a `ReviewFeedActivity``
    review_activity = helper.review_feed_activity

    # Re-enable the feeder so the next feed attempt will succeed
    helper.clear_feeder_error(1)

    # Retry the feed
    review_activity.actions.retry_feed()

    # It should now run and pause again after feeding
    helper.run_until_paused()

    review_activity = helper.review_feed_activity

    # Resume and let it finish the job
    review_activity.actions.resume()

    # It should now run until complete and should have placed everything correctly!
    helper.run_until_complete()
    helper.check_placements().assert_succeeded()


def test_operator_in_the_loop_review_feed_step_out(helper: Helper):
    # Checks that using step_out from a review activity is handled well
    helper.setup_feeder_error(3)
    helper.activity.actions.set_failed_pause_point(enabled=True)
    helper.run_until_paused()

    flight_activity = helper.activity
    review_activity = helper.review_feed_activity

    assert review_activity.is_current is True, "should be paused on the review activity"

    review_activity.actions.step_out()

    helper.wait_until_step_is_done()

    assert review_activity.is_current is False, "should have exited the review activity"
    assert flight_activity.is_current is True, "should be back to the flight activity"

    assert flight_activity.state().runner_paused_reason == "step", "should be paused due to step, not due to failure"
    assert flight_activity.state().runner_state == "paused", "should still be paused"

    helper.assert_placement(CancelledPlacement, "ring-light", "D1", "should have cancelled D1")


def test_operator_in_the_loop_manual_pick(helper: Helper):
    # Modify the feeder for R1 so that the real pick location doesn't match what's configured, this should cause it
    # to fail to pick the part.
    simulator_feeder = helper.simulator_feeder(1)
    original_pick_xyz = simulator_feeder.pick_xyz
    simulator_feeder.pick_xyz += Vec3(0, 2, 0)

    # Set pause point
    helper.activity.actions.set_placement_pause_point(
        board_name="ring-light", placement_name="R1", phase="pick", enabled=True
    )

    helper.run_until_paused()

    # Should now be paused after picking
    r1 = helper.assert_current_placement(
        PickedPlacement,
        "R1",
        "should have paused after attempting to pick R1",
    )

    # Check the simulator to make sure the nozzle doesn't actually have a part
    helper.assert_nozzle_has_part("left", part=None)

    # Should have pushed a `ReviewPickActivity`
    review_activity = helper.review_pick_activity

    assert review_activity.state().placement.pick_xyz == original_pick_xyz

    # Move the nozzle to the changed pick location, it should grab the part.

    # NOTE: We use disable/enable vacuum here because the simulator only retries vacuum grabbing when the vacuum state
    # changes, the operator wouldn't necessarily *have* to do that.
    review_activity.actions.set_vacuum_enabled(enabled=False)
    review_activity.actions.move_to_pick_location()

    position = review_activity.state().jogger.position
    new_position = position + Vec3(0, 2, 0)

    review_activity.actions.adjust_position(new_position)
    review_activity.actions.set_vacuum_enabled(enabled=True)

    assert review_activity.state().did_adjust_position is True

    # Check the simulator to make sure the nozzle has a part now and that it's the correct part
    helper.assert_nozzle_has_part("left", part=r1.info.part.name)
    helper.simulator.lumen.left_nozzle.move_to_camera()
    helper.simulator.visualizer.render_bottom().save("bottom.png")

    # Confirm the new pick position
    review_activity.actions.confirm_pick()

    # Check that it got committed
    placement = review_activity.state().placement
    assert placement.pick_xyz == new_position
    assert is_ok(placement.feed_result)
    assert placement.feed_result.value.pick_xyz == original_pick_xyz

    assert review_activity.state().did_adjust_position is False

    # Resume flight
    review_activity.actions.resume()

    # It should now run until complete and should have placed everything correctly!
    helper.run_until_complete()
    helper.check_placements().assert_succeeded()
    helper.check_placements().save_images("pick.png")


def _setup_align_failure(helper: Helper):
    good_options = helper.setup_align_error()

    # Set pause point
    flight_activity = helper.activity
    flight_activity.actions.set_failed_pause_point(enabled=True)

    helper.run_until_paused()

    # Should now be paused due to AlignFailed
    helper.assert_current_placement(
        AlignFailedPlacement,
        "R1",
        "should have paused on align failed for R1",
    )

    # Should have pushed a `ReviewAlignActivity`
    review_activity = helper.review_align_activity

    return review_activity, good_options


def _finish_after_align_retry(helper: Helper):
    # Should pause again, but this time, it should be a successful alignment.
    helper.run_until_paused()

    helper.assert_current_placement(
        AlignedPlacement,
        "R1",
        "should have paused on align succeeded for R1",
    )

    # Resume
    review_activity = helper.review_align_activity
    review_activity.actions.resume()

    # It should now run until complete and should have placed everything correctly!
    helper.run_until_complete()
    helper.check_placements().assert_succeeded()


def test_operator_in_the_loop_retry_align(helper: Helper):
    review_activity, good_options = _setup_align_failure(helper)

    # Change the options back so that detection will succeed
    review_activity.actions.adjust_detection_options(good_options)

    # Retry the alignment
    review_activity.actions.retry_align()

    _finish_after_align_retry(helper)


def test_operator_in_the_loop_fail_align_retry_feed(helper: Helper):
    review_activity, good_options = _setup_align_failure(helper)

    # Change the parameters back so that detection will succeed
    review_activity.actions.adjust_detection_options(good_options)

    # Instead of just retrying alignment, have it retry feeding, picking, and aligning.
    review_activity.actions.retry_feed_and_pick()

    _finish_after_align_retry(helper)


def test_operator_in_the_loop_manual_align(helper: Helper):
    review_activity, _ = _setup_align_failure(helper)

    simulator_nozzle = helper.simulator_nozzle()

    starting_xy = simulator_nozzle.xy()
    starting_r = simulator_nozzle.r()

    # NOTE: Not moving this too far off so that the checker can still find the part!
    requested_xy = starting_xy + Vec2(0.2, 0.2)
    requested_r = starting_r.degrees + 90

    # Manually set the alignment
    review_activity.actions.adjust_alignment(
        ((requested_xy), requested_r),
    )

    post_adjust_xy = simulator_nozzle.xy()
    post_adjust_r = simulator_nozzle.r()

    assert post_adjust_xy == requested_xy
    assert post_adjust_r.degrees == requested_r

    # Confirm the alignment, which should update the placement
    review_activity.actions.confirm_alignment()

    result = review_activity.state().placement.align_result
    assert is_ok(result)
    assert result.value.method == "manual"

    # Now resume, which should return to the flight activity and finish the job.
    review_activity.actions.resume()

    assert review_activity.is_current is False

    # Check results
    helper.run_until_complete()
    result = helper.check_placements()

    # R1 should be placed slightly off, since we messed with the alignment
    r1_result = result.items["R1"]
    assert r1_result.positional_difference is not None
    assert r1_result.positional_difference.is_close((-0.2, -0.2))
    assert r1_result.rotational_difference is not None
    assert r1_result.rotational_difference.degrees == -90
