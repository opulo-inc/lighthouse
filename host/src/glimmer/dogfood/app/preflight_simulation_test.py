# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest

from glimmer.common import resources
from glimmer.common.geometry.vec3 import Vec3
from glimmer.dogfood.app.preflight import (
    boards,
    bottom_camera,
    feeders,
    fiducial,
    mechanical_home,
    primary_nozzle,
    review,
    secondary_nozzle,
    visual_home,
)
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.lifespan import lifespan
from glimmer.pnp import PickAndPlace
from glimmer.pnp.pnp_simulation import create_settings_from_simulator
from glimmer.simulator import CameraIOShell, Simulator
from glimmer.simulator.shells.background_shell import BackgroundShell
from glimmer.simulator.shells.machineio_shell import MachineIOShell

from . import preflight
from .app import App
from .rpc import setup
from .settings import Settings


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
def config_path(tmp_path: Path) -> Path:
    return resources.copy(
        resources.path("configs/ring-light-two"),
        tmp_path,
    )


@pytest.fixture
def app(simulator: Simulator, machineio: MachineIOShell, pnp: PickAndPlace, config_path: Path) -> Generator[App]:
    app = App.create_with_services(
        settings=Settings(
            config_path=config_path,
        ),
        machineio=machineio,
        cameraio=CameraIOShell(simulator_=simulator),
        pnp=pnp,
    )

    with lifespan(app):
        yield app


@pytest.fixture
def client(app: App) -> Generator[rpc.LiveTestClient]:
    rpc_service = rpc.Service()

    with lifespan(rpc_service):
        setup(app, rpc_service)
        yield rpc.LiveTestClient(rpc_service)


def test_full_flow(client: rpc.LiveTestClient, pnp: PickAndPlace, simulator: Simulator, app: App):
    client.call("app.start_preflight")

    result = client.call("preflight.get", result_type=preflight.rpc.Preflight)

    #
    # MECHANICAL HOME
    #

    assert result.current_step == "mechanical_home", "should have immediately started mechanical home step"

    result = client.call("preflight.mechanical_home.get", result_type=mechanical_home.rpc.Check)
    assert result.is_optional is False, "mechanical home should not be optional"
    assert result.state == "prepared", "mechanical home step should have already disabled steppers"

    client.call("preflight.mechanical_home.home")

    result = client.call("preflight.mechanical_home.get", result_type=mechanical_home.rpc.Check)
    assert result.state == "homed", "should now be homed"

    client.call("preflight.mechanical_home.confirm")

    result = client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step != "mechanical_home", "should no longer be the current step"
    assert result.steps[0].state == "completed", "should be completed"

    assert pnp.is_homed(), "PNP should be homed after mechanical home step"

    #
    # VISUAL HOME
    #

    result = client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step == "visual_home", "should have moved on to visual home step"

    result = client.call("preflight.visual_home.get", result_type=visual_home.rpc.Check)
    assert result.is_optional is False, "visual home should not be optional"
    assert result.state == "started", "should be at 'started', waiting for the operator to start the step"

    client.call("preflight.visual_home.measure")

    result = client.call("preflight.visual_home.get", result_type=visual_home.rpc.Check)
    assert result.state == "measured", "should be at 'measured', waiting for the operator to confirm the measurement"

    client.call("preflight.visual_home.confirm_measured")

    result = client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step != "visual_home", "should no longer be the current step"
    assert result.steps[1].state == "completed", "should be completed"

    datum_xy = simulator.lumen.datum_xy()
    assert pnp.is_xy_calibrated(), "PNP should be visually homed after visual home step"
    assert pnp.head_position() == datum_xy, "should be at the true position"
    assert pnp.state().xy_offset == (0, 0), "should have no x,y offset"

    #
    # PRIMARY NOZZLE
    #

    result = client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step == "primary_nozzle", "should have moved on to primary nozzle step"

    true_offset = Vec3(simulator.lumen.left_nozzle.offset, 0)

    result = client.call("preflight.primary_nozzle.get", result_type=primary_nozzle.rpc.Check)
    assert result.state == "started", "should have been started"
    assert result.name == "left", "should be for the left nozzle"

    client.call("preflight.primary_nozzle.move_to_reference")

    result = client.call("preflight.primary_nozzle.get", result_type=primary_nozzle.rpc.Check)
    assert result.state == "pending", "should be at reference point"
    assert result.offset == true_offset, "should be at the true offset"

    client.call("preflight.primary_nozzle.confirm")

    result = client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step != "primary_nozzle", "should no longer be the current step"
    assert result.steps[2].state == "completed", "should be completed"

    saved_offset = pnp.settings.nozzles["left"].offset
    assert saved_offset == true_offset.xy, "should have set the offset to the true offset"

    #
    # BOTTOM CAMERA
    #

    result = client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step == "bottom_camera", "should have moved on to bottom camera step"

    true_position = simulator.lumen.bottom_camera_xyz().xy
    true_pixels_per_mm = simulator.lumen.bottom_camera.pixels_per_mm

    result = client.call("preflight.bottom_camera.get", result_type=bottom_camera.rpc.Check)
    assert result.state == "started", "should have been started"

    client.call("preflight.bottom_camera.measure_position")

    result = client.call("preflight.bottom_camera.get", result_type=bottom_camera.rpc.Check)
    assert result.state == "position_measured"
    assert result.position.xy == true_position, "should have measured the correct position"

    client.call("preflight.bottom_camera.confirm_measured_position")

    result = client.call("preflight.bottom_camera.get", result_type=bottom_camera.rpc.Check)
    assert result.state == "position_confirmed"

    client.call("preflight.bottom_camera.measure_pixels_per_mm")

    result = client.call("preflight.bottom_camera.get", result_type=bottom_camera.rpc.Check)
    assert result.state == "pixels_per_mm_measured"
    assert result.pixels_per_mm == true_pixels_per_mm, "should have measured the correct pixels_per_mm"

    client.call("preflight.bottom_camera.confirm_measured_pixels_per_mm")

    result = client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step != "bottom_camera", "should no longer be the current step"
    assert result.steps[3].state == "completed", "should be completed"

    assert pnp.settings.bottom_camera.position == true_position, "should have set the bottom camera position correctly"
    assert pnp.settings.bottom_camera.pixels_per_mm == true_pixels_per_mm, (
        "should have set the bottom camera pixels_per_mm correctly"
    )

    #
    # SECONDARY NOZZLE
    #

    result = client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step == "secondary_nozzle", "should have moved on to secondary nozzle step"

    true_offset = Vec3(simulator.lumen.right_nozzle.offset, 0)

    result = client.call("preflight.secondary_nozzle.get", result_type=secondary_nozzle.rpc.Check)
    assert result.state == "started", "should have been started"
    assert result.name == "right", "should be for the right nozzle"

    client.call("preflight.secondary_nozzle.measure")

    result = client.call("preflight.secondary_nozzle.get", result_type=secondary_nozzle.rpc.Check)
    assert result.state == "measured"
    assert result.offset == true_offset, "should have measured the correct offset"

    client.call("preflight.secondary_nozzle.confirm_measured")

    result = client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step != "secondary_nozzle", "should no longer be the current step"
    assert result.steps[4].state == "completed", "should be completed"

    saved_offset = pnp.settings.nozzles["right"].offset
    assert saved_offset == true_offset.xy, "should have set the offset to the true offset"

    #
    # FEEDERS
    #

    result = client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step == "feeders", "should have moved on to feeders step"

    result = client.call("preflight.feeders.get", result_type=feeders.rpc.Check)
    assert result.state == "checking_feeders", (
        "should have gone through initial -> checking_presence -> checking_feeders"
    )
    assert result.current_feeder == "photon:1", "should be at the first feeder"
    feeder_names = [feeder.name for feeder in result.feeders]

    for name in feeder_names:
        result = client.call("preflight.feeder.get", result_type=feeders.rpc.FeederCheck)
        assert result.name == name, "should be at the correct feeder"
        assert result.state == "present", (
            "should have already checked presence and all feeders are present in the simulator"
        )

        client.call("preflight.feeder.check_pick_position")
        client.call("preflight.feeder.adjust_pick_position", dict(position=(1, 2, 3)))
        client.call("preflight.feeder.confirm_pick_position")

        assert app.datastore.job.get().feeders[name].pick_position == (1, 2, 3), (
            "should have saved the pick position adjustment"
        )

    result = client.call("preflight.feeders.get", result_type=feeders.rpc.Check)
    assert result.state == "ready", "should now be ready after checking all feeders"

    client.call("preflight.feeders.confirm")

    result = client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step != "feeders", "should no longer be the current step"
    assert result.steps[5].state == "completed", "should be completed"

    #
    # BOARDS
    #

    result = client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step == "boards", "should have moved on to boards step"

    result = client.call("preflight.boards.get", result_type=boards.rpc.Check)
    assert result.state == "checking_boards", "should have advanced to checking boards"
    assert result.current_board == "ring-light", "should be at the first board"

    # NOTE: There's only one board
    board_names = [board.name for board in result.boards]

    for board_name in board_names:
        result = client.call("preflight.board.get", result_type=boards.rpc.BoardCheck)
        assert result.name == board_name, "should be at the correct board"
        assert result.state == "checking_fiducials", "should have advanced to checking fiducials"

        fiducial_names = [fiducial.name for fiducial in result.fiducials]

        for fiducial_name in fiducial_names:
            result = client.call("preflight.fiducial.get", result_type=fiducial.rpc.Check)
            assert result.name == fiducial_name, "should be at the correct fiducial"
            assert result.state == "initial"

            client.call("preflight.fiducial.measure")
            client.call("preflight.fiducial.confirm_measured")

        result = client.call("preflight.board.get", result_type=boards.rpc.BoardCheck)
        assert result.state == "ready", "should be ready after measuring all fiducials"

        client.call("preflight.board.confirm")

        result = client.call("preflight.boards.get", result_type=boards.rpc.Check)
        assert result.current_board != board_name, "should have advanced to the next board"

    result = client.call("preflight.boards.get", result_type=boards.rpc.Check)
    assert result.state == "ready", "should be ready after checking all boards"

    client.call("preflight.boards.confirm")

    result = client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step != "boards", "should no longer be the current step"
    assert result.steps[6].state == "completed", "should be completed"

    #
    # REVIEW
    #

    result = client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step == "review", "should have moved on to review step"

    result = client.call("preflight.review.get", result_type=review.rpc.Check)
    assert result.state == "ready", "review should start in ready state"

    client.call("preflight.review.confirm")

    result = client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step is None, "preflight should be complete"
    assert result.is_cancelled is False, "preflight should not have been cancelled"
    assert result.is_done is True, "preflight should be done"
    assert result.outcome == "completed", "preflight should be completed"


def test_optional_homing_flow(client: rpc.LiveTestClient, pnp: PickAndPlace, simulator: Simulator):
    pnp.set_homed()
    pnp.set_xy_calibrated()

    client.call("app.start_preflight")

    result = client.call("preflight.mechanical_home.get", result_type=mechanical_home.rpc.Check)
    assert result.is_optional is True, "mechanical home should be optional when already homed"
    assert result.state == "homed", "should start at homed, since it was previously homed"

    client.call("preflight.mechanical_home.skip")

    result = client.call("preflight.visual_home.get", result_type=visual_home.rpc.Check)
    assert result.is_optional is True, "visual home should be optional when already visually homed"
    assert result.state == "started", "should start at started, since it was previously visually homed"

    client.call("preflight.visual_home.skip")
    client.call("preflight.cancel")


def test_dependent_homing_flow(client: rpc.LiveTestClient, pnp: PickAndPlace, simulator: Simulator):
    # Like the previous test, but mechanical homing is re-done, which should require visual homing to be repeated.

    pnp.set_homed()
    pnp.set_xy_calibrated()

    client.call("app.start_preflight")

    result = client.call("preflight.mechanical_home.get", result_type=mechanical_home.rpc.Check)
    assert result.state == "homed"

    client.call("preflight.mechanical_home.prepare")
    client.call("preflight.mechanical_home.home")
    client.call("preflight.mechanical_home.confirm")

    result = client.call("preflight.visual_home.get", result_type=visual_home.rpc.Check)
    assert result.is_optional is False, "visual home should not be optional after re-doing mechanical home"
    assert result.state == "started", "should be at started, waiting for the operator to begin measurement"
