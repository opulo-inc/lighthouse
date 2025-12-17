# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable

import pytest

from glimmer.common.geometry import Vec3
from glimmer.common.itertools_ext import first
from glimmer.common.result import is_ok
from glimmer.dogfood.app.feeders.job_adapter import JobPhotonFeedersAdapter
from glimmer.dogfood.app.feeders.photon_feeders import PhotonFeeders
from glimmer.dogfood.app.job import RepositoryStub as JobRepositoryStub
from glimmer.dogfood.app.job.models import Job
from glimmer.dogfood.app.preflight.review.activity import ReviewActivity
from glimmer.dogfood.framework import ApplicationScenario
from glimmer.pnp import PickAndPlace
from glimmer.pnp.pnp_simulation import create_settings_from_simulator
from glimmer.simulator import CameraIOShell, Simulator
from glimmer.simulator.shells.background_shell import BackgroundShell
from glimmer.simulator.shells.machineio_shell import MachineIOShell

from .adapters.machine_services import PreflightMachineServices
from .check_board import CheckBoardActivity
from .check_boards import CheckBoardsActivity
from .check_bottom_camera import CheckBottomCameraActivity
from .check_feeder import CheckFeederActivity
from .check_feeders import CheckFeedersActivity
from .check_fiducial import CheckFiducialActivity
from .check_mechanical_home import CheckMechanicalHomeActivity
from .check_primary_nozzle import CheckPrimaryNozzleActivity
from .check_secondary_nozzle import CheckSecondaryNozzleActivity
from .check_visual_home import CheckVisualHomeActivity
from .preflight import PreflightActivity, PreflightService


@pytest.fixture
def simulator(virtual_serial_simulator_shell: BackgroundShell) -> Simulator:
    simulator = virtual_serial_simulator_shell.simulator
    simulator.reset()
    simulator.lumen.add_board(definition="ring-light", position=(300, 200), rotation=0)
    return virtual_serial_simulator_shell.simulator


@pytest.fixture
def machineio(virtual_serial_simulator_machineio: MachineIOShell) -> MachineIOShell:
    return virtual_serial_simulator_machineio


@pytest.fixture
def pnp(simulator: Simulator, machineio: MachineIOShell) -> PickAndPlace:
    cameraio = CameraIOShell(simulator_=simulator)

    pnp = PickAndPlace(
        motion=machineio.motion(),
        cameraio=cameraio,
        settings=create_settings_from_simulator(simulator),
    )

    assert pnp.settings.top_camera.settle_time == 0
    assert pnp.settings.bottom_camera.settle_time == 0
    return pnp


@pytest.fixture
def photon_feeders(machineio: MachineIOShell) -> PhotonFeeders:
    return PhotonFeeders(photonio=machineio.photonio())


@pytest.fixture
def machine_services(
    job_repository, machineio: MachineIOShell, photon_feeders: PhotonFeeders, pnp: PickAndPlace
) -> PreflightMachineServices:
    feeder_adapter = JobPhotonFeedersAdapter(
        repository=job_repository,
        photon_feeders=photon_feeders,
    )

    feeder_adapter.update_feeders()

    machine_services = PreflightMachineServices(
        pnp=pnp,
        feeders=photon_feeders,
    )

    return machine_services


type PreflightServiceFactory = Callable[[], PreflightService]


@pytest.fixture
def preflight_service_factory(machine_services: PreflightMachineServices, job_repository) -> PreflightServiceFactory:
    def factory():
        return PreflightService.create_with_persistence(
            job_repository=job_repository,
            machine=machine_services,
        )

    return factory


def test_full_workflow(
    simulator: Simulator,
    machine_services: PreflightMachineServices,
    job_repository: JobRepositoryStub,
    preflight_service_factory: PreflightServiceFactory,
    scenario: ApplicationScenario,
):
    job = job_repository.get()
    preflight_service = preflight_service_factory()
    preflight_activity = scenario.launch(
        PreflightActivity(
            service=preflight_service,
        )
    )

    #
    # MECHANICAL HOME
    #

    step_activity = scenario.activity(CheckMechanicalHomeActivity)

    state = step_activity.state()
    assert state.is_optional is False, "should be required since the machine has never homed"
    assert state.state == "prepared", "should have automatically advanced to prepared since it's required"

    step_activity.actions.home()
    step_activity.actions.confirm()

    state = step_activity.state()
    assert state.state == "done", "should be done"

    assert machine_services.pnp.is_homed() is True, "should be homed"
    assert simulator.lumen.homed_axes.issuperset({"x", "y", "z"}), "should have homed all linear axes"

    #
    # VISUAL HOME
    #

    step_activity = scenario.activity(CheckVisualHomeActivity)

    state = step_activity.state()
    assert state.is_optional is False, "should be required since the machine hasn't been visually homed"
    assert state.state == "prepared", "should have advanced to prepared"

    step_activity.actions.measure()
    step_activity.actions.confirm_measured()

    state = step_activity.state()
    assert state.state == "done", "should be done"

    datum_xy = simulator.lumen.datum_xy()

    assert machine_services.pnp.is_xy_calibrated() is True, "should be visually homed"
    assert machine_services.pnp.head_position() == datum_xy, "should be at the true position"
    assert machine_services.pnp.state().xy_offset == (0, 0), "should have no x,y offset"

    #
    # PRIMARY NOZZLE
    #

    step_activity = scenario.activity(CheckPrimaryNozzleActivity)

    state = step_activity.state()
    assert state.name == "left", "should be the left nozzle"
    assert state.state == "prepared", "should have advanced to prepare"

    step_activity.actions.move_to_reference()
    step_activity.actions.confirm()

    state = step_activity.state()
    assert state.state == "done", "should be done"

    true_offset = simulator.lumen.left_nozzle.offset
    saved_offset = machine_services.pnp.settings.nozzles["left"].offset
    assert saved_offset == true_offset, "should have set the offset to the true offset"

    #
    # BOTTOM CAMERA
    #

    step_activity = scenario.activity(CheckBottomCameraActivity)

    state = step_activity.state()
    assert state.state == "prepared", "should have advanced to prepare"

    step_activity.actions.move_to_start()
    step_activity.actions.measure_position()

    state = step_activity.state()
    assert is_ok(state.position_result), "should have measured the nozzle"
    true_position = simulator.lumen.bottom_camera_xyz().xy
    assert state.position.xy == true_position, "should match the true bottom camera position"

    step_activity.actions.confirm_measured_position()

    state = step_activity.state()
    assert is_ok(state.pixels_per_mm_result), "should have measured pixels/mm"
    true_pixels_per_mm = simulator.lumen.bottom_camera.pixels_per_mm
    assert state.pixels_per_mm == true_pixels_per_mm, "should match the true pixels/mm"

    step_activity.actions.confirm_measured_pixels_per_mm()

    state = step_activity.state()
    assert state.state == "done", "should be done"

    #
    # SECONDARY NOZZLE
    #

    step_activity = scenario.activity(CheckSecondaryNozzleActivity)

    state = step_activity.state()
    assert state.name == "right", "should be the right nozzle"
    assert state.state == "prepared", "should have advanced to prepare"

    step_activity.actions.measure()
    step_activity.actions.confirm_measured()

    state = step_activity.state()
    assert state.state == "done"
    true_offset = Vec3(simulator.lumen.right_nozzle.offset, 0)
    assert state.offset == true_offset, "should match the true offset"

    #
    # FEEDERS
    #

    step_activity = scenario.activity(CheckFeedersActivity)

    state = step_activity.state()
    assert state.state == "checking_feeders", (
        "should have checked feeder presence and moved onto checking the first feeder"
    )
    assert state.current_check_feeder == "photon:1", "should be checking the first feeder"

    for _ in range(len(job.feeders)):
        feeder_activity = scenario.activity(CheckFeederActivity)

        state = feeder_activity.state()
        assert state.state == "present", "should be present, as all feeders are present in the simulator by default"

        feeder_activity.actions.check_pick_position()
        feeder_activity.actions.confirm_pick_position()

    state = step_activity.state()
    assert state.state == "ready", "should now be ready since all feeders are checked"

    step_activity.actions.confirm()

    state = step_activity.state()
    assert state.state == "done", "should be done"

    #
    # BOARDS
    #

    step_activity = scenario.activity(CheckBoardsActivity)

    state = step_activity.state()
    assert state.state == "checking_boards", "should proceed to checking boards"
    assert state.current_check_board == "ring-light", "should be checking the first board"

    # NOTE: There's only one board

    board_activity = scenario.activity(CheckBoardActivity)

    state = board_activity.state()
    assert state.state == "checking_fiducials", "should proceed to checking fiducials"
    assert state.name == "ring-light", "should be checking the first board"

    for _ in range(len(state.check_fiducials)):
        fid_activity = scenario.activity(CheckFiducialActivity)

        state = fid_activity.state()
        assert state.state == "prepared", "should be prepared"

        fid_activity.actions.measure()
        fid_activity.actions.confirm_measured()

    state = board_activity.state()
    assert state.state == "ready", "should be ready now that all fiducials are checked"

    board_activity.actions.confirm()

    state = board_activity.state()
    assert state.state == "done", "should now be done"

    state = step_activity.state()
    assert state.state == "ready", "should be ready now that all boards have been checked"

    step_activity.actions.confirm()

    state = step_activity.state()
    assert state.state == "done", "should now be done"

    #
    # Review
    #

    step_activity = scenario.activity(ReviewActivity)

    state = step_activity.state()
    assert state.state == "ready", "should be ready after starting"

    step_activity.actions.confirm()

    state = step_activity.state()
    assert state.state == "done", "should be done after confirming"

    #
    # Final state
    #
    state = preflight_activity.state()
    assert state.current_step is None, "all steps are completed, so the current step should be none"
    assert all(step.state == "completed" for step in state.steps), "all steps should be marked as completed"


def test_optional_homing(
    machine_services: PreflightMachineServices,
    preflight_service_factory: PreflightServiceFactory,
    scenario: ApplicationScenario,
):
    # Set pnp as both mechanically and visually homed.
    machine_services.pnp.set_homed()
    machine_services.pnp.set_xy_calibrated()

    preflight_service = preflight_service_factory()
    preflight_activity = scenario.launch(
        PreflightActivity(
            service=preflight_service,
        )
    )

    # MECHANICAL HOME

    step_activity = scenario.activity(CheckMechanicalHomeActivity)

    state = step_activity.state()
    assert state.is_optional is True, "should be optional since the pnp is already homed"
    assert state.state == "homed", "should be at homed since the pnp is already homed"

    step_activity.actions.skip()

    state = step_activity.state()
    assert state.state == "done", "should be done after calling skip()"
    assert state.was_skipped is True, "should have marked it as skipped"

    state = preflight_activity.state()
    assert state.steps[0].name == "check_mechanical_home"
    assert state.steps[0].state == "skipped", "should have marked the mechanical home step as skipped"

    # VISUAL HOME

    step_activity = scenario.activity(CheckVisualHomeActivity)

    state = step_activity.state()
    assert state.state == "prepared", "should start at prepared when pnp is already visually homed"
    assert state.is_optional is True, "should be optional since pnp is already visually homed"

    step_activity.actions.skip()

    state = step_activity.state()
    assert state.state == "done", "should be done after calling skip()"
    assert state.was_skipped is True, "should have marked it as skipped"


def test_dependent_homing(
    machine_services: PreflightMachineServices,
    preflight_service_factory: PreflightServiceFactory,
    scenario: ApplicationScenario,
):
    # Similar setup to `test_optional_homing` - set pnp as both mechanically and visually homed.
    machine_services.pnp.set_homed()
    machine_services.pnp.set_xy_calibrated()

    preflight_service = preflight_service_factory()
    scenario.launch(
        PreflightActivity(
            service=preflight_service,
        )
    )

    # Mechanical home will be optional but we'll do it anyway. This should force visual home to be required.
    step_activity = scenario.activity(CheckMechanicalHomeActivity)

    step_activity.actions.prepare()
    step_activity.actions.home()
    step_activity.actions.confirm()

    # Visual home should now be required since mechanical home was performed.
    step_activity = scenario.activity(CheckVisualHomeActivity)

    state = step_activity.state()
    assert state.state == "prepared", "should start at prepared"
    assert state.is_optional is False, "should be required after mechanical home"


def test_feeder_check_updates_photon_feeders(
    machine_services: PreflightMachineServices,
    preflight_service_factory: PreflightServiceFactory,
    scenario: ApplicationScenario,
    photon_feeders: PhotonFeeders,
    job: Job,
):
    machine_services.pnp.set_homed()
    machine_services.pnp.set_xy_calibrated()

    preflight_service = preflight_service_factory()
    scenario.launch(
        PreflightActivity(
            service=preflight_service,
        )
    )

    # Skip homing, nozzles, and camera and move to feeders
    scenario.activity(CheckMechanicalHomeActivity).actions.skip()
    scenario.activity(CheckVisualHomeActivity).actions.skip()
    scenario.activity(CheckPrimaryNozzleActivity).actions.skip()
    scenario.activity(CheckBottomCameraActivity).actions.skip()
    scenario.activity(CheckSecondaryNozzleActivity).actions.skip()

    # Change the pick position of the first feeder and check that it's updated on the job **and** in the underlying
    # photon feeders service.
    job_feeder = first(job.feeders.values())
    photon_feeder = photon_feeders.get_by_address(job_feeder.photon_address)

    activity = scenario.activity(CheckFeederActivity)

    state = activity.state()
    assert state.state == "present"
    assert state.name == photon_feeder.name == job_feeder.name
    assert state.photon_address == photon_feeder.address == job_feeder.photon_address
    assert state.pick_position == photon_feeder.pick_xyz == job_feeder.pick_position
    assert state.is_present == photon_feeder.is_present == job_feeder.is_initialized

    activity.actions.check_pick_position()
    activity.actions.adjust_pick_position((42, 24, 11))
    activity.actions.confirm_pick_position()

    state = activity.state()
    assert state.state == "done"
    assert state.pick_position == photon_feeder.pick_xyz == job_feeder.pick_position == (42, 24, 11)
