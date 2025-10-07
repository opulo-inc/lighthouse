# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import InitVar, dataclass, field

import pytest

from glimmer.common import resources
from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app.config.job_config import JobConfig
from glimmer.dogfood.app.feeders.adapters import ConfigAdapter as FeederConfigAdapter
from glimmer.dogfood.app.feeders.photon_feeders import PhotonFeeder, PhotonFeeders
from glimmer.dogfood.app.flight.review_align_activity import ReviewAlignActivity
from glimmer.dogfood.app.flight.review_feed_activity import ReviewFeedActivity
from glimmer.dogfood.app.flight.review_pick_activity import ReviewPickActivity
from glimmer.dogfood.framework import ApplicationScenario
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.pnp_simulation import create_settings_from_simulator
from glimmer.simulator import CameraIOShell, Simulator
from glimmer.simulator.shells.background_shell import BackgroundShell

from .flight import Flight
from .flight_activity import FlightActivity
from .flight_test import BOARD
from .pnp_provider import Provider
from .repository import Repository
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
    PlacedPlacement,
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


def test_basic_single_placement(simulator: Simulator, provider: Provider):
    PhotonFeeder(
        parent=provider.feeders_,
        name="part-one:feeder",
        address=1,
        part_name="part-one",
        pick_xyz=Vec3(0, 0, 0),
        nozzle="left",
        feed_distance_mm=4,
    )
    provider.feeders_.initialize_feeders()

    repository = Repository(boards={BOARD.name: BOARD})
    flight = Flight.create(repository=repository, provider=provider)

    scenario = ApplicationScenario()
    activity = scenario.launch(
        FlightActivity(
            flight=flight,
        )
    )

    assert activity.state.sequencer_state == "not_started"
    activity.step()

    assert activity.state.sequencer_state == "running"
    assert activity.state.current_board_name == BOARD.name

    while True:
        activity.step()

        placement = activity.state.current_placement_name
        if placement is None:
            break

    placement = flight.repository.get_placement(BOARD.name, "one")

    assert isinstance(placement, PlacedPlacement)


@dataclass(kw_only=True)
class Context:
    name: InitVar[str]
    simulator: Simulator
    provider: Provider

    checker: SimulatorPlacementChecker = field(init=False)
    config: JobConfig = field(init=False)
    repository: Repository = field(init=False)
    flight: Flight = field(init=False)
    scenario: ApplicationScenario = field(init=False, default_factory=ApplicationScenario)
    activity: FlightActivity = field(init=False)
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

    def simulator_feeder(self, index: int):
        return self.simulator.lumen.photon.feeders[index]

    def run_until_complete(self):
        while not self.flight.sequencer.completed:
            self.activity.step()

    def run_until_paused(self):
        while not self.flight.sequencer.paused:
            self.activity.step()

    def run_until_complete_and_check_placements(self):
        self.run_until_complete()
        result = self.check_placements()
        return result

    def run_until_complete_and_assert_placements(self):
        result = self.run_until_complete_and_check_placements()
        result.assert_self()
        return result

    def check_placements(self, *, exclude: Iterable[str] | None = None) -> CheckBoardResult:
        result = self.checker.check_board(placements=self.checkable_placements, exclude=exclude)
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


type ContextFactory = Callable[..., Context]


@pytest.fixture
def context_factory(simulator: Simulator, provider: Provider) -> ContextFactory:
    def factory(name: str) -> Context:
        return Context(
            name=name,
            simulator=simulator,
            provider=provider,
        )

    return factory


@pytest.mark.slow
@pytest.mark.parametrize(
    "name",
    [
        "ftp",
        "ring-light",
        pytest.param("hydrogen", marks=pytest.mark.xfail(reason="diode alignment isn't quite right")),
    ],
)
def test_full_job(context_factory: ContextFactory, name: str, save_debug_image_name):
    context = context_factory(name)

    # Run until done
    context.run_until_complete()

    # Check placements
    result = context.check_placements()

    try:
        result.assert_self()

    except:
        if save_debug_image_name:
            result.save_images(save_debug_image_name)
        raise


def test_continue_if_feed_fails(context_factory: ContextFactory):
    context = context_factory("ring-light-two")

    # Disable the first feeder, which should be the one for the resistor R1
    context.simulator_feeder(1).present = False

    # Run flight as usual.
    context.run_until_complete()

    # Flight should have finished even though one feed failed.
    assert context.flight.sequencer.completed

    # Check that R1 failed
    r1 = context.assert_placement(
        CancelledPlacement,
        "ring-light",
        "R1",
        "R1 should have been cancelled",
    )
    assert isinstance(r1.previous, FeedFailedPlacement), "R1 should have been cancelled due to feed failing"

    # All other placements should have succeeded
    result = context.check_placements(exclude=["R1"])
    result.assert_self()


BAD_DETECTION_OPTIONS = DetectionOptions(
    size=0,
    light_sensitivity=100,
)


def test_continue_if_align_fails(context_factory: ContextFactory):
    context = context_factory("ring-light-two")

    # Modify the detection parameters for R1 so that part detection fails.
    r1 = context.repository.get_placement("ring-light", "R1")
    context.repository.save_detection_options(
        r1.info.part.name,
        BAD_DETECTION_OPTIONS,
    )

    # Run flight as usual.
    context.run_until_complete()

    # Flight should have finished even though one align failed.
    assert context.flight.sequencer.completed

    # Check that R1 failed
    r1 = context.assert_placement(
        CancelledPlacement,
        "ring-light",
        "R1",
        "R1 should have been cancelled",
    )
    assert isinstance(r1.previous, DiscardedPlacement), "R1 should have been discarded"
    assert isinstance(r1.previous.previous, AlignFailedPlacement), "R1 should have been cancelled due to align failing"

    # All other placements should have succeeded
    result = context.check_placements(exclude=["R1"])
    result.assert_self()


def test_skip_placement_before_starting(context_factory: ContextFactory):
    context = context_factory("ring-light-two")

    # Cancel R1 before even starting the job
    context.activity.skip_placement(board_name="ring-light", placement_name="R1")

    # Run flight as usual.
    context.run_until_complete()

    # Flight should have finished
    assert context.flight.sequencer.completed

    # Check that R1 was skipped
    r1 = context.assert_placement(
        CancelledPlacement,
        "ring-light",
        "R1",
        "R1 should have been cancelled",
    )
    assert isinstance(r1.previous, InitialPlacement), "R1 should have not been started"

    # All other placements should have succeeded
    result = context.check_placements(exclude=["R1"])
    result.assert_self()


def test_skip_placement_after_pick(context_factory: ContextFactory):
    context = context_factory("ring-light-two")

    # Cancel R1 after it's been picked
    context.activity.set_placement_pause_point(
        board_name="ring-light",
        placement_name="R1",
        phase="pick",
        enabled=True,
    )
    context.run_until_paused()
    context.activity.skip_placement(board_name="ring-light", placement_name="R1")
    context.activity.resume()

    # Finish flight as usual.
    context.run_until_complete()

    # Flight should have finished
    assert context.flight.sequencer.completed

    # Check that R1 was skipped
    r1 = context.assert_placement(
        CancelledPlacement,
        "ring-light",
        "R1",
        "R1 should have been cancelled",
    )
    assert isinstance(r1.previous, DiscardedPlacement), "R1 should have been discarded"

    # All other placements should have succeeded
    result = context.check_placements(exclude=["R1"])
    result.assert_self()


def test_operator_in_the_loop_retry_feed(context_factory: ContextFactory):
    context = context_factory("ring-light-two")

    # Disable the first feeder, which should be the one for the resistor R1
    context.simulator_feeder(1).present = False

    # Set pause point
    flight_activity = context.activity
    flight_activity.set_pause_after_failure(enabled=True)

    context.run_until_paused()

    # Should now be paused due to FeedFailed
    context.assert_current_placement(
        FeedFailedPlacement,
        "R1",
        "should have paused on feed failed for R1",
    )

    # Should have pushed a `ReviewFeedActivity``
    review_activity = context.scenario.activity(ReviewFeedActivity)

    # Re-enable the feeder so the next feed attempt will succeed
    context.simulator_feeder(1).present = True

    # Retry the feed
    review_activity.retry_feed()

    # It should now run and pause again after feeding
    context.run_until_paused()

    review_activity = context.scenario.activity(ReviewFeedActivity)

    # Resume and let it finish the job
    review_activity.resume()

    # It should now run until complete and should have placed everything correctly!
    context.run_until_complete_and_assert_placements()


def test_operator_in_the_loop_manual_pick(context_factory: ContextFactory):
    context = context_factory("ring-light-two")

    # Modify the feeder for R1 so that the real pick location doesn't match what's configured, this should cause it
    # to fail to pick the part.
    simulator_feeder = context.simulator_feeder(1)
    simulator_feeder.pick_xyz += Vec3(0, 2, 0)

    # Set pause point
    flight_activity = context.activity
    flight_activity.set_placement_pause_point(board_name="ring-light", placement_name="R1", phase="pick", enabled=True)

    context.run_until_paused()

    # Should now be paused after picking
    r1 = context.assert_current_placement(
        PickedPlacement,
        "R1",
        "should have paused after attempting to pick R1",
    )

    # Check the simulator to make sure the nozzle doesn't actually have a part
    simulator_nozzle = context.simulator.lumen.left_nozzle
    assert simulator_nozzle.part() is None

    # Should have pushed a `ReviewPickActivity`
    review_activity = context.scenario.activity(ReviewPickActivity)

    # Move the nozzle to the changed pick location, it should grab the part.

    # NOTE: We use disable/enable vacuum here because the simulator only retries vacuum grabbing when the vacuum state
    # changes, the operator wouldn't necessarily *have* to do that.
    review_activity.set_vacuum_enabled(enabled=False)
    review_activity.move_to_pick_location()

    position = review_activity.state.jogger.position
    new_position = position + Vec3(0, 2, 0)
    review_activity.adjust_position(new_position)

    review_activity.set_vacuum_enabled(enabled=True)

    # Check the simulator to make sure the nozzle has a part now and that it's the correct part
    simulator_part = simulator_nozzle.part()
    assert simulator_part is not None
    assert simulator_part.definition.name == context.checker.parts[r1.info.part.name].name

    # Resume flight
    review_activity.resume()

    # It should now run until complete and should have placed everything correctly!
    context.run_until_complete_and_assert_placements()


def _setup_align_failure(context_factory: ContextFactory):
    context = context_factory("ring-light-two")

    # Modify the detection parameters for R1 so that part detection fails.
    r1 = context.repository.get_placement("ring-light", "R1")
    good_options = r1.info.part.detection_options
    context.repository.save_detection_options(
        r1.info.part.name,
        BAD_DETECTION_OPTIONS,
    )

    # Set pause point
    flight_activity = context.activity
    flight_activity.set_pause_after_failure(enabled=True)

    context.run_until_paused()

    # Should now be paused due to AlignFailed
    context.assert_current_placement(
        AlignFailedPlacement,
        "R1",
        "should have paused on align failed for R1",
    )

    # Should have pushed a `ReviewAlignActivity`
    review_activity = context.scenario.activity(ReviewAlignActivity)

    return context, review_activity, good_options


def _finish_up_resolved_align_failure(context: Context):
    # Should pause again, but this time, it should be a successful alignment.
    context.run_until_paused()

    context.assert_current_placement(
        AlignedPlacement,
        "R1",
        "should have paused on align succeeded for R1",
    )

    # Resume
    review_activity = context.scenario.activity(ReviewAlignActivity)
    review_activity.resume()

    # It should now run until complete and should have placed everything correctly!
    context.run_until_complete_and_assert_placements()


def test_operator_in_the_loop_retry_align(context_factory: ContextFactory):
    context, review_activity, good_options = _setup_align_failure(context_factory)

    # Change the options back so that detection will succeed
    review_activity.adjust_detection_options(good_options)

    # Retry the alignment
    review_activity.retry_align()

    # Check results
    _finish_up_resolved_align_failure(context)


def test_operator_in_the_loop_fail_align_retry_feed(context_factory: ContextFactory):
    context, review_activity, good_options = _setup_align_failure(context_factory)

    # Change the parameters back so that detection will succeed
    review_activity.adjust_detection_options(good_options)

    # Instead of just retrying alignment, have it retry feeding, picking, and aligning.
    review_activity.retry_feed_and_pick()

    # Check results
    _finish_up_resolved_align_failure(context)


def test_operator_in_the_loop_manual_align(context_factory: ContextFactory):
    context, review_activity, _ = _setup_align_failure(context_factory)

    simulator_nozzle = context.simulator.lumen.left_nozzle

    starting_xy = simulator_nozzle.xy()
    starting_r = simulator_nozzle.r()

    # NOTE: Not moving this too far off so that the checker can still find the part!
    requested_xy = starting_xy + Vec2(0.2, 0.2)
    requested_r = starting_r.degrees + 90

    # Manually set the alignment
    review_activity.adjust_alignment(
        ((requested_xy), requested_r),
    )

    post_adjust_xy = simulator_nozzle.xy()
    post_adjust_r = simulator_nozzle.r()

    assert post_adjust_xy == requested_xy
    assert post_adjust_r.degrees == requested_r

    # Confirm the alignment, which should resume and complete the rest of the job
    review_activity.confirm_alignment()

    # Check results
    result = context.run_until_complete_and_check_placements()

    # R1 should be placed slightly off, since we messed with the alignment
    r1_result = result.items["R1"]
    assert r1_result.positional_difference is not None
    assert r1_result.positional_difference.is_close((-0.2, -0.2))
    assert r1_result.rotational_difference is not None
    assert r1_result.rotational_difference.degrees == -90
