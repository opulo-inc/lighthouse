# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""
This tests a full, simulated run through preflight and each of its steps.
"""

from __future__ import annotations

import pytest

from glimmer.common import resources
from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app.job.config_repository import ConfigRepository
from glimmer.dogfood.app.job.job_repository import JobRepository
from glimmer.dogfood.app.providers import AppProvider, PreflightProvider
from glimmer.dogfood.app.settings import Settings
from glimmer.dogfood.framework import ApplicationScenario, is_err, is_ok
from glimmer.dogfood.framework.state_recorder import StateRecorder
from glimmer.pnp import PickAndPlace
from glimmer.pnp.pnp_simulation import create_settings_from_simulator
from glimmer.simulator import CameraIOShell, Simulator

from .check_board_activity import CheckBoardActivity
from .check_board_fiducial_activity import CheckBoardFiducialActivity
from .check_boards_activity import CheckBoardsActivity
from .check_bottom_camera_activity import CheckBottomCameraActivity
from .check_feeders_activity import CheckFeederActivity, CheckFeedersActivity
from .check_mechanical_home import CheckMechanicalHome
from .check_mechanical_home_activity import CheckMechanicalHomeActivity
from .check_primary_nozzle_activity import CheckPrimaryNozzleActivity
from .check_secondary_nozzle_activity import CheckSecondaryNozzleActivity
from .check_visual_home import CheckVisualHome
from .check_visual_home_activity import CheckVisualHomeActivity
from .preflight import Preflight
from .preflight_activity import PreflightActivity
from .review_preflight_activity import ReviewPreflightActivity
from .workflows.measure_fiducial_workflow import MeasureOptions as FiducialMeasurementOptions


@pytest.fixture
def simulator(virtual_serial_simulator_shell) -> Simulator:
    simulator = virtual_serial_simulator_shell.simulator
    simulator.reset()
    simulator.lumen.add_board("ring-light", position=(300, 200), rotation=0)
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

    assert pnp.settings.bottom_camera.settle_time == 0

    return AppProvider(
        pnp=pnp,
        cameraio=cameraio,
        machineio=machineio,
        settings=Settings(),
    )


@pytest.fixture
def config_repository() -> ConfigRepository:
    repo = ConfigRepository(resources.path("configs/ring-light"))
    repo.load()
    return repo


@pytest.fixture
def job_repository(config_repository: ConfigRepository, app_provider: AppProvider) -> JobRepository:
    job_repo = JobRepository(
        config=config_repository.get(),
        photonio=app_provider.photonio,
    )
    job_repo.create_job()
    job_repo.create_feeders()
    return job_repo


@pytest.fixture(scope="function")
def preflight_provider(app_provider: AppProvider, job_repository: JobRepository) -> PreflightProvider:
    return PreflightProvider(
        pnp_=app_provider.pnp,
        job_=job_repository.get_job(),
        feeders_=job_repository.get_feeders(),
    )


@pytest.fixture
def homed_pnp(app_provider: AppProvider) -> PickAndPlace:
    pnp = app_provider.pnp
    pnp.set_homed()
    pnp.set_xy_calibrated()
    return pnp


def test_happy_path(
    simulator: Simulator,
    preflight_provider: PreflightProvider,
    app_provider: AppProvider,
):
    pnp = app_provider.pnp
    app = ApplicationScenario()

    preflight = Preflight(provider=preflight_provider)

    app.launch(PreflightActivity(preflight=preflight))

    #
    # Mechanical home
    #
    # This step is required, so the expected flow should be:
    #
    #   [initial -> prepare()] -> prepared -> home() -> homed -> confirm() -> confirmed
    #

    step = preflight.current_step
    assert isinstance(step, CheckMechanicalHome)

    activity = app.activity(CheckMechanicalHomeActivity)
    assert activity.state.state == "prepared"

    activity.home()
    assert activity.state.state == "homed"
    assert pnp.is_homed(), "the pnp should have been homed"

    activity.confirm()
    assert activity.state.state == "confirmed"
    assert preflight.mechanical_home.completed is True
    assert preflight.mechanical_home.completed is True

    #
    # Visual home
    #
    # This step is required, so the expected flow should be:
    #
    #   [initial -> start() -> measuring] -> measured -> confirm() -> confirmed
    #

    activity = app.activity(CheckVisualHomeActivity)

    assert activity.state.state == "measured", "the activity should automatically start measuring when required"
    assert is_ok(activity.state.result)
    assert activity.state.pending.position == simulator.lumen.datum_xy(), "should have moved over the homing fiducial"

    activity.confirm()
    assert activity.state.state == "confirmed"
    assert preflight.visual_home.confirmed is not None
    assert preflight.visual_home.completed is True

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

    assert activity.state.state == "pending"
    assert pnp.head_position().is_close(perfect_position, rel=1e-3), "should have moved nozzle to the datum board"

    # Jog the position so it's actually perfectly aligned
    activity.adjust_position(Vec3(perfect_position, 0))

    activity.confirm()
    assert activity.state.state == "confirmed"
    assert preflight.primary_nozzle.confirmed is not None
    assert preflight.primary_nozzle.completed is True

    saved_offset = pnp.settings.nozzles["left"].offset
    assert saved_offset == true_offset, "pnp offset should be the same as the simulator"

    #
    # Bottom camera
    #
    # Required, expected flow is:
    #
    #   [initial -> start() -> calibrate()] -> calibrated -> confirm() -> confirmed
    #

    true_position = simulator.lumen.bottom_camera_xyz().xy

    activity = app.activity(CheckBottomCameraActivity)

    assert activity.state.state == "calibrated"

    result = activity.state.result
    assert is_ok(result)
    assert result.value.position.is_close(true_position, rel=1e-3), (
        "calibrated position should be the same as the simulator"
    )

    activity.confirm()
    assert activity.state.state == "confirmed"
    assert preflight.bottom_camera.confirmed is True

    saved_position = pnp.settings.bottom_camera.position
    assert saved_position == result.value.position
    assert saved_position.is_close(true_position, rel=1e-3), (
        "pnp bottom camera position should be the same as the simulator"
    )

    #
    # Secondary nozzle
    #
    # Required, expected flow is:
    #
    #   [initial -> start() -> measure()] -> measured -> confirm() -> confirmed
    #

    true_offset = simulator.lumen.right_nozzle.offset
    perfect_position = simulator.lumen.bottom_camera_xyz().xy - true_offset

    activity = app.activity(CheckSecondaryNozzleActivity)

    assert activity.state.state == "measured"
    assert is_ok(activity.state.result)

    pending = activity.state.pending
    assert pending.position.is_close(perfect_position, rel=1e-3), "measured position should match the simulator"
    assert pending.offset.is_close(true_offset, rel=1e-3), "measured offset should match the simulator"

    activity.confirm()
    assert activity.state.state == "confirmed"
    assert preflight.secondary_nozzle.confirmed is not None
    assert preflight.secondary_nozzle.completed is True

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

    # There's four feeders, so it should step through all of them.
    # Each is optional since they have pick locations and are present, so the expected flow is:
    #
    #   initial -> start() -> present -> confirm_present() -> pending -> confirm_position() -> confirmed
    #
    for n in range(1, 5):
        activity = app.activity(CheckFeederActivity)
        assert activity.state.pending.name == f"photon:{n}"
        assert activity.state.state == "initial"

        activity.start()
        assert activity.state.state == "present"

        activity.confirm_present()
        assert activity.state.state == "pending"
        feeder_check = preflight.feeders.check_feeder_steps[f"photon:{n}"]
        assert pnp.nozzle_position(activity.state.pending.nozzle) == feeder_check.initial.position, (
            "should have moved to the feeder's pick location"
        )

        activity.confirm_position()
        assert activity.state.state == "confirmed"
        assert feeder_check.confirmed is not None
        assert feeder_check.completed is True

    assert preflight.feeders.completed is True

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
    for n in range(1, 4):
        activity = app.activity(CheckBoardFiducialActivity)
        assert activity.state.pending.name == f"FID{n}", f"should be on fiducial {n}"
        assert activity.state.state == "measured", "should have automatically measured the fiducial"

        assert pnp.head_position() == activity.state.pending.position, "should be over the target fiducial"

        activity.confirm()

    # Once all of the board's fiducials have been measured, it should return the CheckBoard activity, which should
    # be awaiting confirmation.

    activity = app.activity(CheckBoardActivity)
    assert activity.state.state == "pending"

    activity.confirm()
    assert activity.state.state == "confirmed"

    check_board = preflight.boards.check_board_steps["ring-light"]
    assert check_board.confirmed is not None
    assert check_board.confirmed.measured_pose is not None

    # Since there's only one board and it's been confirmed, the check boards step should be completed.
    assert preflight.boards.completed is True

    #
    # Final review
    #
    # After all that, it should be at the end of the preflight, pending confirmation to start flight.
    #

    activity = app.activity(ReviewPreflightActivity)


def test_optional_homing(
    preflight_provider: PreflightProvider,
    app_provider: AppProvider,
    homed_pnp: PickAndPlace,
) -> None:
    # Checks that mechanical and visual homing are optional if the pnp has already been homed.
    app = ApplicationScenario()
    preflight = Preflight(provider=preflight_provider)
    app.launch(PreflightActivity(preflight=preflight))

    # Should go directly to mechanical home
    assert isinstance(preflight.current_step, CheckMechanicalHome)

    # Since it's optional, it should be at the "optional" screen.
    activity = app.activity(CheckMechanicalHomeActivity)
    assert activity.state.state == "initial"

    # Skipping should move to the visual home step
    activity.skip()

    assert preflight.mechanical_home.skipped is True
    assert preflight.mechanical_home.completed is True

    assert isinstance(preflight.current_step, CheckVisualHome)

    # Since it's optional, it should be at the "optional" screen.
    activity = app.activity(CheckVisualHomeActivity)
    assert activity.state.state == "initial"

    # Skipping should move to the next step
    activity.skip()

    assert preflight.visual_home.skipped is True


def test_dependent_homing(
    preflight_provider: PreflightProvider,
    app_provider: AppProvider,
    homed_pnp: PickAndPlace,
):
    # Checks that mechanical homing will cause visual homing to be required.
    #
    # This tests the following scenario:
    #
    #  - Before entering preflight the machine has already been both mechanically and visually homed.
    #  - Therefore these steps should be optional.
    #  - However, if the user runs mechanical homing, the visual home step should now become *required*.
    #
    app = ApplicationScenario()
    preflight = Preflight(provider=preflight_provider)
    app.launch(PreflightActivity(preflight=preflight))

    # Mechanical and visual home should be optional at this point
    assert preflight.mechanical_home.required is False
    assert preflight.visual_home.required is False

    # Should go directly to mechanical home
    assert isinstance(preflight.current_step, CheckMechanicalHome)

    # Since it's optional, it should be at the "optional" screen.
    activity = app.activity(CheckMechanicalHomeActivity)
    assert activity.state.state == "initial"

    # Preparing, homing, and confirming should complete the step.
    activity.prepare()
    activity.home()
    activity.confirm()

    # Should move to the visual home step, which should now be *required* since mechanical home was run.
    assert isinstance(preflight.current_step, CheckVisualHome)

    assert preflight.visual_home.required is True

    # Since it's required, it should proceed through initial -> start -> measure.
    activity = app.activity(CheckVisualHomeActivity)
    assert activity.state.state == "measured"


def test_cancel(preflight_provider: PreflightProvider, app_provider: AppProvider):
    # Tests that cancelling any step will properly tear down the preflight.

    pnp = app_provider.pnp
    assert not pnp.is_homed()

    app = ApplicationScenario()
    preflight = Preflight(provider=preflight_provider)
    app.launch(PreflightActivity(preflight=preflight))

    # Should go directly to mechanical home step and activity
    assert isinstance(preflight.current_step, CheckMechanicalHome)

    activity = app.activity(CheckMechanicalHomeActivity)
    assert activity.state.state == "prepared"

    # Cancelling should work even after a step has been started
    activity.cancel()

    assert app.state.current_activity is None, (
        "cancelling should pop activities up to and including preflight off the stack"
    )


def test_cancel_deep(preflight_provider: PreflightProvider, homed_pnp):
    # Tests that cancelling during a "deep" step will still tear down the entire preflight.
    app = ApplicationScenario()
    preflight = Preflight(provider=preflight_provider)

    app.launch(CheckFeedersActivity(check_feeders=preflight.feeders))

    # We should now be at preflight > check_feeders > check_feeder
    activity = app.activity(CheckFeederActivity)

    activity.cancel()

    assert app.state.current_activity is None, (
        "cancelling should pop activities up to and including preflight off the stack"
    )


def test_homing_screens(preflight_provider: PreflightProvider, app_provider: AppProvider):
    # Tests that visual home goes through the expected sequence of screens when starting up, so that the client can
    # show the proper information to the user.
    pnp = app_provider.pnp
    pnp.set_homed()

    app = ApplicationScenario()

    preflight = Preflight(provider=preflight_provider)

    activity = CheckVisualHomeActivity(check_home=preflight.visual_home)
    recorder = StateRecorder(activity)

    app.launch(activity)

    state_history = recorder.unique_history_of("state")
    assert state_history == ("initial", "preparing", "pending", "measuring", "measured")


def test_manual_visual_home(preflight_provider: PreflightProvider, homed_pnp: PickAndPlace):
    app = ApplicationScenario()
    preflight = Preflight(provider=preflight_provider)

    app.launch(CheckVisualHomeActivity(check_home=preflight.visual_home))

    activity = app.activity(CheckVisualHomeActivity)
    assert activity.state.state == "initial", "should be initial since it's optional"

    # Start the measurement
    activity.prepare()
    assert activity.state.state == "measured"

    # Adjust the options so that detection fails
    activity.adjust_options(FiducialMeasurementOptions(light_sensitivity=0.1, diameter=20))
    assert activity.state.state == "pending", "should move to the pending screen after adjusting options"

    # Retry
    activity.measure()
    assert is_err(activity.state.result), "should have failed to detect fiducials"
    assert activity.state.state == "pending", "should still be at pending after failing a measurement"

    # Adjust the position and save
    activity.adjust_position((101, 120))
    assert activity.state.state == "pending", "should still be at pending after adjusting position"
    assert activity.state.pending.position == (101, 120), "pending position should reflect the adjusted position"

    axes = homed_pnp.motion.state().position
    assert axes["x"] == 101, "machine should physically be at manually set position"
    assert axes["y"] == 120, "machine should physically be at manually set position"

    activity.confirm()
    assert activity.state.state == "confirmed"

    assert homed_pnp.state().xy_offset == Vec2((101, 120)) - homed_pnp.settings.homing_fiducial_position, (
        "pnp's xy_offset should reflect the manually set offset"
    )
    assert homed_pnp.head_position() == homed_pnp.settings.homing_fiducial_position, (
        "pnp's (virtual) head position should be over the manually set fiducial location"
    )
    assert homed_pnp.state().machine_position == (101, 120), "pnp's real position should be the manually set position"


def test_skip_feeder(preflight_provider: PreflightProvider, homed_pnp):
    # Tests that skipping non-required feeders still completes the feeder step.
    app = ApplicationScenario()
    preflight = Preflight(provider=preflight_provider)

    app.launch(CheckFeedersActivity(check_feeders=preflight.feeders))

    # The check feeders step should be required since initialize_feeders() has not been called yet, so it should do
    # that and advance to the first feeder.

    # Skip each of the four feeders
    for _ in range(1, 5):
        activity = app.activity(CheckFeederActivity)
        assert activity.state.state == "initial"
        activity.skip()

    # Skipping all feeders should still complete the feeders check step.
    assert preflight.feeders.completed is True

    # All activities should be popped now.
    assert app.state.current_activity is None


def test_skip_board(preflight_provider: PreflightProvider, homed_pnp):
    # Tests that skipping non-required boards still completes the boards step.
    app = ApplicationScenario()

    # Preset calculated poses
    job = preflight_provider.job_
    job_board = job.boards["ring-light"]
    job_board.measured_pose = job_board.rough_pose

    # Create preflight and make sure it picked up that board poses are already set
    preflight = Preflight(provider=preflight_provider)
    check_boards = preflight.boards
    assert check_boards.required is False

    activity = app.launch(CheckBoardsActivity(check_boards=check_boards))

    # Should be optional since all boards have calculated poses.
    assert activity.state.state == "initial"
    activity.start()

    # Should move to the board check activity, which again will be optional
    activity = app.activity(CheckBoardActivity)
    assert activity.state.state == "initial"

    # Since it's the only board, skipping should pop all activities and should complete the check boards step.
    activity.skip()

    assert preflight.boards.completed is True
    assert app.state.current_activity is None
