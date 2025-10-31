# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""
This tests a full, simulated run through preflight and each of its steps.
"""

from __future__ import annotations

from collections.abc import Generator
from dataclasses import dataclass, field, replace

import pytest

from glimmer.common import resources
from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.itertools_ext import first
from glimmer.dogfood.app.config import JobConfig
from glimmer.dogfood.app.feeders.photon_feeders import PhotonFeeders
from glimmer.dogfood.app.provider import AppProvider
from glimmer.dogfood.app.settings import Settings
from glimmer.dogfood.framework import ApplicationScenario, is_err, is_ok
from glimmer.dogfood.framework.state_recorder import StateRecorder
from glimmer.pnp import PickAndPlace
from glimmer.pnp.pnp_simulation import create_settings_from_simulator
from glimmer.simulator import CameraIOShell, Simulator
from glimmer.simulator.shells.background_shell import BackgroundShell

from .pnp_provider import Provider
from .preflight import Preflight
from .preflight_activity import PreflightActivity
from .preflight_sequence import CompletedStep, InProgressStep, PreflightSequence, SkippedStep, StepName
from .steps import (
    CheckBoardActivity,
    CheckBoardFiducialActivity,
    CheckBoards,
    CheckBoardsActivity,
    CheckBottomCamera,
    CheckBottomCameraActivity,
    CheckFeederActivity,
    CheckFeeders,
    CheckFeedersActivity,
    CheckMechanicalHome,
    CheckMechanicalHomeActivity,
    CheckPrimaryNozzle,
    CheckPrimaryNozzleActivity,
    CheckSecondaryNozzle,
    CheckSecondaryNozzleActivity,
    CheckVisualHome,
    CheckVisualHomeActivity,
    ReviewPreflight,
    ReviewPreflightActivity,
)
from .types import MeasureFiducialOptions


@pytest.fixture
def simulator(virtual_serial_simulator_shell: BackgroundShell) -> Simulator:
    simulator = virtual_serial_simulator_shell.simulator
    simulator.reset()
    simulator.lumen.add_board(definition="ring-light", position=(300, 200), rotation=0)
    return virtual_serial_simulator_shell.simulator


@pytest.fixture
def app_provider(simulator, virtual_serial_simulator_machineio) -> AppProvider:
    machineio = virtual_serial_simulator_machineio

    cameraio = CameraIOShell(simulator_=simulator)

    pnp = PickAndPlace(
        motion=machineio.motion(),
        cameraio=cameraio,
        settings=create_settings_from_simulator(simulator),
    )

    assert pnp.settings.top_camera.settle_time == 0
    assert pnp.settings.bottom_camera.settle_time == 0

    provider = AppProvider.create(
        settings=Settings(),
        pnp=pnp,
        cameraio=cameraio,
        machineio=machineio,
    )

    return provider


@pytest.fixture
def pnp(app_provider: AppProvider) -> PickAndPlace:
    return app_provider.pnp


@pytest.fixture
def homed_pnp(pnp: PickAndPlace) -> PickAndPlace:
    pnp.set_homed()
    pnp.set_xy_calibrated()
    return pnp


@pytest.fixture
def job_config() -> JobConfig:
    return JobConfig.load(resources.path("configs/ring-light"))


@pytest.fixture
def feeders(app_provider: AppProvider, job_config: JobConfig) -> PhotonFeeders:
    app_provider.update_photon_feeders(config=job_config)
    return app_provider.photon_feeders


@pytest.fixture
def provider(app_provider: AppProvider, feeders: PhotonFeeders) -> Provider:
    return Provider(pnp=app_provider.pnp, feeders=feeders)


@pytest.fixture
def preflight(pnp: PickAndPlace, job_config: JobConfig) -> Preflight:
    return Preflight.create_from_job_config_and_pnp(pnp=pnp, job_config=job_config)


@pytest.fixture
def app() -> Generator[ApplicationScenario]:
    app = ApplicationScenario()
    try:
        yield app
    finally:
        app.shutdown()


@dataclass
class Helper:
    pnp: PickAndPlace
    preflight: Preflight
    provider: Provider
    sequence: PreflightSequence = field(init=False)

    def __post_init__(self):
        self.sequence = PreflightSequence(provider=self.provider, preflight=self.preflight)

    def create_activity(self) -> PreflightActivity:
        return PreflightActivity(preflight=self.sequence)

    def make_all_steps_optional(self):
        pnp = self.pnp

        pnp.set_homed()
        pnp.set_xy_calibrated()

        preflight = self.preflight

        # Set pre-calculated pose for boards
        boards = []
        for board in preflight.boards.boards.values():
            boards.append(replace(board, pose=board.rough_pose))

        preflight.boards = preflight.boards.with_boards(boards)

    def assert_in_progress(self, name: StepName):
        step = self.sequence.current_step
        assert step is not None
        assert isinstance(step, InProgressStep)
        assert step.name == name

    def assert_handler[T](self, name: StepName, handler_type: type[T]) -> T:
        step = self.sequence.current_step
        assert step is not None
        assert step.name == name
        assert isinstance(step, InProgressStep | SkippedStep | CompletedStep)
        assert isinstance(step.handler, handler_type)
        return step.handler

    def assert_completed[T](self, name: StepName, handler_type: type[T]) -> T:
        step = self.sequence.steps[name]
        assert isinstance(step, CompletedStep)
        assert isinstance(step.handler, handler_type)

        assert step.handler.completed is True

        return step.handler


@pytest.fixture
def helper(preflight: Preflight, provider: Provider, pnp: PickAndPlace) -> Helper:
    return Helper(preflight=preflight, provider=provider, pnp=pnp)


def test_happy_path(
    app: ApplicationScenario,
    simulator: Simulator,
    provider: Provider,
    preflight: Preflight,
    pnp: PickAndPlace,
    helper: Helper,
):
    # Launch app
    preflight_activity = app.launch(helper.create_activity())

    #
    # Mechanical home
    #
    # This step is required, so the expected flow should be:
    #
    #   [initial -> prepare()] -> prepared -> home() -> homed -> confirm() -> confirmed
    #

    helper.assert_in_progress(StepName.MECHANICAL_HOME)

    activity = app.activity(CheckMechanicalHomeActivity)
    assert activity.state().state == "prepared"

    activity.actions.home()
    assert activity.state().state == "homed"
    assert pnp.is_homed(), "the pnp should have been homed"

    activity.actions.confirm()
    assert activity.state().state == "confirmed"

    helper.assert_completed(StepName.MECHANICAL_HOME, CheckMechanicalHome)

    #
    # Visual home
    #
    # This step is required, so the expected flow should be:
    #
    #   [initial -> start() -> measuring] -> measured -> confirm() -> confirmed
    #

    activity = app.activity(CheckVisualHomeActivity)

    helper.assert_in_progress(StepName.VISUAL_HOME)

    assert activity.state().state == "measured", "the activity should automatically start measuring when required"
    assert is_ok(activity.state().result)
    assert activity.state().pending.position == simulator.lumen.datum_xy(), "should have moved over the homing fiducial"

    activity.actions.confirm()
    assert activity.state().state == "confirmed"

    handler = helper.assert_completed(StepName.VISUAL_HOME, CheckVisualHome)
    assert handler.confirmed is not None

    assert pnp.is_xy_calibrated(), "the pnp should have been visually homed"

    #
    # Primary nozzle
    #
    # Again, required, so the expected flow is:
    #
    #   [initial -> start()] -> pending -> adjust_position() -> pending -> confirm() -> confirmed
    #

    true_reference_position = simulator.lumen.datum_xy()
    true_offset = simulator.lumen.left_nozzle.offset
    perfect_position = true_reference_position - true_offset

    activity = app.activity(CheckPrimaryNozzleActivity)

    helper.assert_in_progress(StepName.PRIMARY_NOZZLE)

    assert activity.state().state == "pending"
    assert pnp.head_position().is_close(perfect_position, rel=1e-3), "should have moved nozzle to the datum board"

    # Jog the position so it's actually perfectly aligned
    activity.actions.adjust_position(xyz=Vec3(perfect_position, 0))

    activity.actions.confirm()
    assert activity.state().state == "confirmed"

    handler = helper.assert_completed(StepName.PRIMARY_NOZZLE, CheckPrimaryNozzle)
    assert handler.confirmed is not None
    assert handler.confirmed.offset.xy == true_offset, "offset should be the same as the simulator"

    saved_offset = pnp.settings.nozzles["left"].offset
    assert saved_offset == true_offset, "pnp offset should be the same as the simulator"

    #
    # Bottom camera
    #
    # If required, expected flow is:
    #
    #   [initial -> start() -> calibrate()] -> calibrated -> confirm() -> confirmed
    #

    true_position = simulator.lumen.bottom_camera_xyz().xy
    true_pixels_per_mm = simulator.lumen.bottom_camera.pixels_per_mm

    activity = app.activity(CheckBottomCameraActivity)

    helper.assert_in_progress(StepName.BOTTOM_CAMERA)

    # For now, bottom camera calibration isn't required.
    assert activity.state().state == "initial"
    activity.actions.start()

    assert activity.state().state == "calibrated"

    result = activity.state().result
    assert is_ok(result)
    assert result.value.position.is_close(true_position, rel=1e-6, abs=1e-6), (
        "calibrated position should be the same as the simulator"
    )
    assert result.value.pixels_per_mm == pytest.approx(true_pixels_per_mm), (
        "calibrated pixels/mm should be the same as the simulator"
    )

    activity.actions.confirm()
    assert activity.state().state == "confirmed"

    handler = helper.assert_completed(StepName.BOTTOM_CAMERA, CheckBottomCamera)
    assert handler.confirmed is True

    saved_position = pnp.settings.bottom_camera.position
    assert saved_position == result.value.position
    assert saved_position.is_close(true_position, rel=1e-6, abs=1e-6), (
        "pnp bottom camera position should be the same as the simulator"
    )
    saved_pixels_per_mm = pnp.settings.bottom_camera.pixels_per_mm
    assert saved_pixels_per_mm == result.value.pixels_per_mm
    assert saved_pixels_per_mm == pytest.approx(true_pixels_per_mm), (
        "pnp bottom camera pixels/mm should be the same as the simulator"
    )

    #
    # Secondary nozzle
    #
    # If required, expected flow is:
    #
    #   [initial -> start() -> measure()] -> measured -> confirm() -> confirmed
    #

    true_offset = simulator.lumen.right_nozzle.offset
    perfect_position = simulator.lumen.bottom_camera_xyz().xy - true_offset

    activity = app.activity(CheckSecondaryNozzleActivity)

    helper.assert_in_progress(StepName.SECONDARY_NOZZLE)

    # For now, secondary nozzle calibration isn't required.
    assert activity.state().state == "initial"
    activity.actions.start()

    assert activity.state().state == "measured"
    assert is_ok(activity.state().result)

    pending = activity.state().pending
    assert pending.position.is_close(perfect_position, rel=1e-3), "measured position should match the simulator"
    assert pending.offset.is_close(true_offset, rel=1e-3), "measured offset should match the simulator"

    activity.actions.confirm()
    assert activity.state().state == "confirmed"

    handler = helper.assert_completed(StepName.SECONDARY_NOZZLE, CheckSecondaryNozzle)
    assert handler.confirmed is not None
    assert handler.confirmed.offset == pending.offset

    saved_offset = pnp.settings.nozzles["right"].offset
    assert saved_offset == pending.offset, "saved offset should match the measured offset"
    assert saved_offset.is_close(true_offset, rel=1e-3), "saved offset should match the simulator"

    #
    # Feeders
    #
    # This is the first step that has substeps, so the activity stack should look like this:
    #
    #   Preflight > CheckFeeders > [CheckFeeder, ...]
    #
    helper.assert_in_progress(StepName.FEEDERS)
    check_feeders = helper.assert_handler(StepName.FEEDERS, CheckFeeders)

    # There's four feeders, so it should step through all of them.
    # Each is optional since they have pick locations and are present, so the expected flow is:
    #
    #   [initial -> start() -> present -> confirm_present()] -> pending -> confirm_position() -> confirmed
    #
    for n in range(1, 5):
        activity = app.activity(CheckFeederActivity)

        feeder_name = activity.state().feeder.name
        assert feeder_name == f"photon:{n}"
        assert activity.state().state == "initial"

        activity.actions.start()

        assert activity.state().state == "pending"

        check_feeder = check_feeders.checks[feeder_name]
        nozzle_position = pnp.nozzle_position(activity.state().feeder.nozzle)
        assert nozzle_position == check_feeder.initial.position, "should have moved to the feeder's pick location"

        # move each feeder's pick location slightly so we can check that it saves back correctly.
        expected_position = nozzle_position + Vec3(1, 1, 1)
        activity.actions.adjust_position(expected_position)

        activity.actions.confirm_position()
        assert activity.state().state == "confirmed"
        assert check_feeder.confirmed is not None
        assert check_feeder.completed is True

        assert check_feeder.confirmed.position == expected_position, "should have confirmed the adjusted position"
        photon_feeder = provider.feeders.feeders[feeder_name]
        assert photon_feeder.pick_xyz == expected_position, (
            "should have set the pick position on the photon feeder instance"
        )

    helper.assert_completed(StepName.FEEDERS, CheckFeeders)

    #
    # Boards
    #
    # This step takes the nesting even further- each board has a set of fiducials to check, so the activity stack
    # should look like:
    #
    #   Preflight > CheckBoards > CheckBoard > CheckBoardFiducial
    #
    # There's only one board and it must be checked to calculate its position.
    #

    # The board has four fiducials and measuring fiducials is non-optional (they can never be skipped), so the flow
    # should be:
    #
    #   [initial -> start() -> measure()] -> measured -> confirm() -> confirmed
    #

    helper.assert_in_progress(StepName.BOARDS)
    check_boards = helper.assert_handler(StepName.BOARDS, CheckBoards)

    for n in range(1, 4):
        activity = app.activity(CheckBoardFiducialActivity)
        assert activity.state().pending.initial.name == f"FID{n}", f"should be on fiducial {n}"
        assert activity.state().state == "measured", "should have automatically measured the fiducial"

        assert pnp.head_position() == activity.state().pending.position, "should be over the target fiducial"

        activity.actions.confirm()

    # Once all of the board's fiducials have been measured, it should return the CheckBoard activity, which should
    # be awaiting confirmation.

    activity = app.activity(CheckBoardActivity)
    assert activity.state().state == "posed"

    activity.actions.confirm()
    assert activity.state().state == "confirmed"

    check_board = check_boards.checks["ring-light"]
    assert check_board.confirmed is not None

    # Check that the pose is correct.
    pose = check_board.confirmed.posed.pose
    true_pose = first(simulator.lumen.boards.values()).pose()
    assert pose.world_position.is_close(true_pose.world_position, 1e-4)

    # Since there's only one board and it's been confirmed, the check boards step should be completed.
    assert check_boards.completed is True

    #
    # Final review
    #
    # After all that, it should be at the end of the preflight, pending confirmation to start flight.
    #

    activity = app.activity(ReviewPreflightActivity)

    helper.assert_in_progress(StepName.REVIEW)

    # Check preflight job's state and make sure everything was saved back to it.
    assert preflight.confirmed_visual_home is not None
    assert preflight.confirmed_primary_nozzle is not None
    # assert preflight.confirmed_bottom_camera is not None
    assert preflight.confirmed_secondary_nozzle is not None
    assert preflight.confirmed_feeders is not None
    assert preflight.confirmed_boards is not None

    # Check the activity data
    assert activity.state().feeders
    boards = activity.state().boards

    assert boards
    assert boards["ring-light"].placements

    #
    # Confirming should unwind the activity stack and signal for flight to start.
    #

    activity.actions.confirm()

    helper.assert_completed(StepName.REVIEW, ReviewPreflight)
    assert activity.is_current is False

    assert helper.sequence.completed is True

    assert preflight_activity.is_current is False
    assert preflight_activity.meta.value == "completed"


def test_optional_homing(
    app: ApplicationScenario,
    helper: Helper,
) -> None:
    helper.make_all_steps_optional()

    # Checks that mechanical and visual homing are optional if the pnp has already been homed.
    app.launch(helper.create_activity())

    # Should go directly to mechanical home
    helper.assert_in_progress(StepName.MECHANICAL_HOME)

    # Since it's optional, it should be at the "optional" screen.
    activity = app.activity(CheckMechanicalHomeActivity)

    assert activity.state().state == "initial"

    # Skipping should mark the handler and step as skipped
    activity.actions.skip()

    handler = helper.assert_completed(StepName.MECHANICAL_HOME, CheckMechanicalHome)
    assert handler.skipped is True
    assert handler.completed is True

    # And should move to the visual home step
    helper.assert_in_progress(StepName.VISUAL_HOME)

    # Since it's optional, it should be at the "optional" screen.
    activity = app.activity(CheckVisualHomeActivity)
    assert activity.state().state == "initial"

    # Skipping should move to the next step
    activity.actions.skip()

    handler = helper.assert_completed(StepName.VISUAL_HOME, CheckVisualHome)


def test_dependent_homing(
    app: ApplicationScenario,
    helper: Helper,
):
    # Checks that mechanical homing will cause visual homing to be required.
    #
    # This tests the following scenario:
    #
    #  - Before entering preflight the machine has already been both mechanically and visually homed.
    #  - Therefore these steps should be optional.
    #  - However, if the user runs mechanical homing, the visual home step should now become *required*.
    #
    helper.make_all_steps_optional()

    app.launch(helper.create_activity())

    # Should go directly to mechanical home
    helper.assert_in_progress(StepName.MECHANICAL_HOME)

    # Since it's optional, it should be at the "optional" screen.
    activity = app.activity(CheckMechanicalHomeActivity)
    assert activity.state().state == "initial"

    # Preparing, homing, and confirming should complete the step.
    activity.actions.prepare()
    activity.actions.home()
    activity.actions.confirm()

    # Should move to the visual home step, which should now be *required* since mechanical home was run.
    helper.assert_in_progress(StepName.VISUAL_HOME)

    # Since it's required, it should proceed through initial -> start -> measure.
    activity = app.activity(CheckVisualHomeActivity)
    assert activity.state().state == "measured"


def test_cancel(
    app: ApplicationScenario,
    pnp: PickAndPlace,
    helper: Helper,
):
    # Tests that cancelling any step will properly tear down the preflight.
    assert not pnp.is_homed()

    app.launch(helper.create_activity())

    # Should go directly to mechanical home step and activity
    helper.assert_in_progress(StepName.MECHANICAL_HOME)

    activity = app.activity(CheckMechanicalHomeActivity)
    assert activity.state().state == "prepared"

    # Cancelling should work even after a step has been started
    activity.actions.cancel()

    assert app.state.current_activity is None, (
        "cancelling should pop activities up to and including preflight off the stack"
    )


def test_cancel_deep(
    app: ApplicationScenario,
    provider: Provider,
    preflight: Preflight,
):
    # Tests that cancelling during a "deep" step will still tear down the entire preflight.

    app.launch(
        CheckFeedersActivity(
            check_feeders=CheckFeeders(
                provider=provider,
                initial=preflight.feeders,
            )
        )
    )

    # We should now be at preflight > check_feeders > check_feeder
    activity = app.activity(CheckFeederActivity)

    activity.actions.cancel()

    assert app.state.current_activity is None, (
        "cancelling should pop activities up to and including preflight off the stack"
    )


def test_homing_screens(
    app: ApplicationScenario,
    provider: Provider,
    preflight: Preflight,
    pnp: PickAndPlace,
):
    # Tests that visual home goes through the expected sequence of screens when starting up, so that the client can
    # show the proper information to the user.
    pnp.set_homed()

    check_visual_home = CheckVisualHome(
        provider=provider,
        initial=preflight.visual_home,
        required=provider.must_visual_home(),
    )
    activity = CheckVisualHomeActivity(check_home=check_visual_home)
    recorder = StateRecorder(activity)

    app.launch(activity)

    state_history = recorder.unique_history_of("state")
    assert state_history == ("initial", "preparing", "pending", "measuring", "measured")


def test_manual_visual_home(
    app: ApplicationScenario,
    provider: Provider,
    preflight: Preflight,
    helper: Helper,
    pnp: PickAndPlace,
):
    helper.make_all_steps_optional()

    check_visual_home = CheckVisualHome(
        provider=provider,
        initial=preflight.visual_home,
        required=provider.must_visual_home(),
    )
    app.launch(CheckVisualHomeActivity(check_home=check_visual_home))

    activity = app.activity(CheckVisualHomeActivity)
    assert activity.state().state == "initial", "should be initial since it's optional"

    # Start the measurement
    activity.actions.prepare()
    assert activity.state().state == "measured"

    # Adjust the options so that detection fails
    activity.actions.adjust_options(MeasureFiducialOptions(light_sensitivity=0.1, diameter=20))
    assert activity.state().state == "pending", "should move to the pending screen after adjusting options"

    # Retry
    activity.actions.measure()
    assert is_err(activity.state().result), "should have failed to detect fiducials"
    assert activity.state().state == "pending", "should still be at pending after failing a measurement"

    # Adjust the position and save
    activity.actions.adjust_position((101, 120))
    assert activity.state().state == "pending", "should still be at pending after adjusting position"
    assert activity.state().pending.position == (101, 120), "pending position should reflect the adjusted position"

    axes = pnp.motion.state().position
    assert axes["x"] == 101, "machine should physically be at manually set position"
    assert axes["y"] == 120, "machine should physically be at manually set position"

    activity.actions.confirm()
    assert activity.state().state == "confirmed"

    assert pnp.state().xy_offset == Vec2((101, 120)) - pnp.settings.homing_fiducial_position, (
        "pnp's xy_offset should reflect the manually set offset"
    )
    assert pnp.head_position() == pnp.settings.homing_fiducial_position, (
        "pnp's (virtual) head position should be over the manually set fiducial location"
    )
    assert pnp.state().machine_position == (101, 120), "pnp's real position should be the manually set position"


def test_skip_feeder(
    app: ApplicationScenario,
    provider: Provider,
    preflight: Preflight,
    helper: Helper,
):
    # Tests that skipping non-required feeders still completes the feeder step.
    helper.make_all_steps_optional()

    check_feeders = CheckFeeders(
        provider=provider,
        initial=preflight.feeders,
    )
    app.launch(CheckFeedersActivity(check_feeders=check_feeders))

    # The check feeders step should be required since initialize_feeders() has not been called yet, so it should do
    # that and advance to the first feeder.

    # Skip each of the four feeders
    for _ in range(1, 5):
        activity = app.activity(CheckFeederActivity)
        assert activity.state().state == "initial"
        activity.actions.skip()

    # Skipping all feeders should still complete the feeders check step.
    assert check_feeders.completed is True

    # All activities should be popped now.
    assert app.state.current_activity is None


def test_skip_board(
    app: ApplicationScenario,
    provider: Provider,
    preflight: Preflight,
    helper: Helper,
):
    # Tests that skipping non-required boards still completes the boards step.
    helper.make_all_steps_optional()

    # Set pre-calculated pose for boards
    boards = []
    for board in preflight.boards.boards.values():
        boards.append(replace(board, pose=board.rough_pose))

    preflight.boards = preflight.boards.with_boards(boards)

    # Create check boards and make sure it picked up that board poses are already set
    check_boards = CheckBoards(
        provider=provider,
        initial=preflight.boards,
    )
    assert check_boards.required is False
    assert check_boards.initial.boards["ring-light"].pose is not None

    activity = app.launch(CheckBoardsActivity(check_boards=check_boards))

    # Should be optional since all boards have calculated poses.
    assert activity.state().state == "initial"
    activity.actions.start()

    # Should move to the board check activity, which again will be optional
    activity = app.activity(CheckBoardActivity)
    assert activity.state().state == "initial"

    # Since it's the only board, skipping should pop all activities and should complete the check boards step.
    activity.actions.skip()

    assert check_boards.completed is True
    assert app.state.current_activity is None
