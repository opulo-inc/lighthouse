# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest
import pytest_asyncio

from glimmer.common.geometry import Vec3
from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.result import is_ok
from glimmer.dogfood.app import settings, setup_wizard
from glimmer.dogfood.app.checks import bottom_camera, primary_nozzle, secondary_nozzle
from glimmer.dogfood.app.flows import mechanical_home, visual_home
from glimmer.dogfood.app.rpc.app import AppState
from glimmer.dogfood.app.setup_wizard import basic_settings, camera_connection, machine_connection

from .conftest import Context, ContextFixtureReturn


@pytest_asyncio.fixture
async def context(context: Context) -> ContextFixtureReturn:
    context.load_config("ring-light-two")
    # Start disconnected
    context.machineio.gcodeio().disconnect()
    yield context


@pytest.mark.asyncio
async def test_full_flow(context: Context):
    client = context.client
    datum_xy = context.simulator.lumen.datum_xy()

    result = await client.call("app.get", result_type=AppState)
    assert result.mode == "manage_projects", "app should start in manage projects mode"

    await client.call("app.start_setup_wizard")

    result = await client.call("app.get", result_type=AppState)
    assert result.mode == "setup_wizard", "app should now be in setup_wizard mode"

    #
    # MACHINE CONNECTION
    #

    result = await client.call("setup_wizard.get", result_type=setup_wizard.rpc.Wizard)
    assert result.current_step == "machine_connection", "should have started with machine connection"

    result = await client.call("setup_wizard.machine_connection.get", result_type=machine_connection.rpc.Check)
    assert result.state == "not_connected", "should start in the not_connected state"

    result = await client.call(
        "setup_wizard.machine_connection.connect", params=dict(port=None), result_type=machine_connection.rpc.Check
    )
    assert result.state == "connected", "should now be in the connected state"
    assert result.port is None, "should be 'automatic'"
    assert is_ok(result.result)

    await client.call("setup_wizard.machine_connection.confirm")

    #
    # CAMERA CONNECTION
    #

    result = await client.call("setup_wizard.get", result_type=setup_wizard.rpc.Wizard)
    assert result.current_step == "camera_connection", "should have moved on to camera connection step"

    # TODO: We would eventually want to test this with disconnected cameras, but at the moment this isn't even hitting
    # the real cameraio, it's hitting the CameraIOShell/Stub, so it wouldn't exercise those things anyway.
    result = await client.call("setup_wizard.camera_connection.get", result_type=camera_connection.rpc.Check)
    print(result)
    assert result.state == "connected", "should be in the connected state since simulator cameras are available"

    await client.call("setup_wizard.camera_connection.confirm")

    #
    # BASIC SETTINGS
    #

    result = await client.call("setup_wizard.get", result_type=setup_wizard.rpc.Wizard)
    assert result.current_step == "basic_settings"

    result = await client.call("setup_wizard.basic_settings.get", result_type=basic_settings.rpc.Check)
    assert result.state == "pending"

    await client.call("setup_wizard.basic_settings.select_version", params=dict(version="latest"))

    ss = await client.call("settings.get", result_type=settings.rpc.SettingsState)
    settings_ = ss.settings
    settings_.nominal_homing_fiducial_position = datum_xy
    settings_.left_nozzle_offset = Vec2(context.simulator.lumen.left_nozzle.offset)
    settings_.right_nozzle_offset = Vec2(context.simulator.lumen.right_nozzle.offset)
    settings_.bottom_camera_position = context.simulator.lumen.bottom_camera.xy()
    settings_.bottom_camera_pixels_per_mm = context.simulator.lumen.bottom_camera.pixels_per_mm
    settings_.top_camera_pixels_per_mm = context.simulator.lumen.top_camera.pixels_per_mm
    await client.call("settings.save_and_apply", params=dict(settings=settings_))

    result = await client.call("setup_wizard.basic_settings.get", result_type=basic_settings.rpc.Check)
    assert result.state == "pending"

    await client.call("setup_wizard.basic_settings.confirm")

    result = await client.call("setup_wizard.basic_settings.get", result_type=basic_settings.rpc.Check)
    assert result.state == "done", "should now be done"

    #
    # MECHANICAL HOME
    #

    result = await client.call("setup_wizard.get", result_type=setup_wizard.rpc.Wizard)
    assert result.current_step == "mechanical_home"

    result = await client.call("flows.mechanical_home.get", result_type=mechanical_home.rpc.Flow)
    assert result.is_optional is False, "mechanical home should not be optional"
    assert result.state == "prepared", "mechanical home step should have already disabled steppers"

    await client.call("flows.mechanical_home.home")

    result = await client.call("flows.mechanical_home.get", result_type=mechanical_home.rpc.Flow)
    assert result.state == "homed", "should now be homed"
    assert context.pnp.is_homed(), "PNP should be homed after mechanical home step"

    await client.call("flows.mechanical_home.confirm")

    assert context.pnp.is_homed(), "PNP should be homed after mechanical home step"

    #
    # VISUAL HOME
    #

    result = await client.call("setup_wizard.get", result_type=setup_wizard.rpc.Wizard)
    assert result.current_step == "visual_home", "should have moved on to visual home step"

    result = await client.call("flows.visual_home.get", result_type=visual_home.rpc.Flow)
    assert result.is_optional is False, "visual home should not be optional"
    assert result.state == "started", "should be at 'started', waiting for the operator to start the step"

    await client.call("flows.visual_home.measure")

    result = await client.call("flows.visual_home.get", result_type=visual_home.rpc.Flow)
    assert result.state == "measured", "should be at 'measured', waiting for the operator to confirm the measurement"

    await client.call("flows.visual_home.confirm_measured")

    result = await client.call("setup_wizard.get", result_type=setup_wizard.rpc.Wizard)
    assert result.current_step != "visual_home", "should no longer be the current step"
    assert result.steps[1].state == "done", "should be completed"
    assert result.steps[1].outcome == "completed", "should be completed"

    assert context.pnp.is_xy_calibrated(), "PNP should be visually homed after visual home step"
    assert context.pnp.head_position() == datum_xy, "should be at the true position"
    assert context.pnp.state().xy_offset == (0, 0), "should have no x,y offset"

    #
    # PRIMARY NOZZLE
    #

    result = await client.call("setup_wizard.get", result_type=setup_wizard.rpc.Wizard)
    assert result.current_step == "primary_nozzle", "should have moved on to primary nozzle step"

    true_offset = Vec3(context.simulator.lumen.left_nozzle.offset, 0)

    result = await client.call("setup_wizard.primary_nozzle.get", result_type=primary_nozzle.rpc.Check)
    assert result.state == "started", "should have been started"
    assert result.name == "left", "should be for the left nozzle"

    await client.call("setup_wizard.primary_nozzle.move_to_reference")

    result = await client.call("setup_wizard.primary_nozzle.get", result_type=primary_nozzle.rpc.Check)
    assert result.state == "pending", "should be at reference point"
    assert result.offset == true_offset, "should be at the true offset"

    await client.call("setup_wizard.primary_nozzle.confirm")

    result = await client.call("setup_wizard.get", result_type=setup_wizard.rpc.Wizard)
    assert result.current_step != "primary_nozzle", "should no longer be the current step"
    assert result.steps[2].state == "done"

    saved_offset = context.pnp.settings.nozzles["left"].offset
    assert saved_offset == true_offset.xy, "should have set the offset to the true offset"

    #
    # BOTTOM CAMERA
    #

    result = await client.call("setup_wizard.get", result_type=setup_wizard.rpc.Wizard)
    assert result.current_step == "bottom_camera", "should have moved on to bottom camera step"

    true_position = context.simulator.lumen.bottom_camera_xyz().xy
    true_pixels_per_mm = context.simulator.lumen.bottom_camera.pixels_per_mm

    result = await client.call("setup_wizard.bottom_camera.get", result_type=bottom_camera.rpc.Check)
    assert result.state == "started", "should have been started"

    await client.call("setup_wizard.bottom_camera.measure_position")

    result = await client.call("setup_wizard.bottom_camera.get", result_type=bottom_camera.rpc.Check)
    assert result.state == "position_measured"
    assert result.position.xy == true_position, "should have measured the correct position"

    await client.call("setup_wizard.bottom_camera.confirm_measured_position")

    result = await client.call("setup_wizard.bottom_camera.get", result_type=bottom_camera.rpc.Check)
    assert result.state == "position_confirmed"

    await client.call("setup_wizard.bottom_camera.measure_pixels_per_mm")

    result = await client.call("setup_wizard.bottom_camera.get", result_type=bottom_camera.rpc.Check)
    assert result.state == "pixels_per_mm_measured"
    assert result.pixels_per_mm == true_pixels_per_mm, "should have measured the correct pixels_per_mm"

    await client.call("setup_wizard.bottom_camera.confirm_measured_pixels_per_mm")

    result = await client.call("setup_wizard.get", result_type=setup_wizard.rpc.Wizard)
    assert result.current_step != "bottom_camera", "should no longer be the current step"
    assert result.steps[3].state == "done"

    assert context.pnp.settings.bottom_camera.position == true_position, (
        "should have set the bottom camera position correctly"
    )
    assert context.pnp.settings.bottom_camera.pixels_per_mm == true_pixels_per_mm, (
        "should have set the bottom camera pixels_per_mm correctly"
    )

    #
    # SECONDARY NOZZLE
    #

    result = await client.call("setup_wizard.get", result_type=setup_wizard.rpc.Wizard)
    assert result.current_step == "secondary_nozzle", "should have moved on to secondary nozzle step"

    true_offset = Vec3(context.simulator.lumen.right_nozzle.offset, 0)

    result = await client.call("setup_wizard.secondary_nozzle.get", result_type=secondary_nozzle.rpc.Check)
    assert result.state == "started", "should have been started"
    assert result.name == "right", "should be for the right nozzle"

    await client.call("setup_wizard.secondary_nozzle.measure")

    result = await client.call("setup_wizard.secondary_nozzle.get", result_type=secondary_nozzle.rpc.Check)
    assert result.state == "measured"
    assert result.offset == true_offset, "should have measured the correct offset"

    await client.call("setup_wizard.secondary_nozzle.confirm_measured")

    result = await client.call("setup_wizard.get", result_type=setup_wizard.rpc.Wizard)
    assert result.current_step != "secondary_nozzle", "should no longer be the current step"
    assert result.steps[4].state == "done"

    saved_offset = context.pnp.settings.nozzles["right"].offset
    assert saved_offset == true_offset.xy, "should have set the offset to the true offset"
