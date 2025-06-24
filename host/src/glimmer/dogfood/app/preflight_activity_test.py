# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from types import EllipsisType

import pytest

from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.models import prompt
from glimmer.dogfood.models.preflight.types import PromptMessage as M

from ._test_helpers import ActivityFactoryFixture
from .preflight_activity import PreflightActivity


def assert_prompt(
    activity: PreflightActivity,
    match_message: str,
    match_options: tuple[M | str | EllipsisType, ...] = (),
):
    __tracebackhide__ = True
    state = activity.get_ui_state()
    return prompt.assert_prompt(
        state.prompt,
        match_message=match_message,
        match_options=match_options,
    )


def test_create(activity_factory: ActivityFactoryFixture):
    activity = activity_factory(PreflightActivity, config_path="ftp")

    uistate = activity.get_ui_state()
    assert uistate.action is not None
    assert uistate.action.name == "prompt:suspend"

    # entering the activity should start the workflow
    assert_prompt(activity, M.ask_mechanical_home)


def test_homing(activity_factory: ActivityFactoryFixture, cameraio_shell):
    activity = activity_factory(PreflightActivity, config_path="empty")
    pnp = activity.context.lumen.pnp

    assert pnp.is_homed() is False
    assert pnp.is_xy_calibrated() is False

    assert_prompt(activity, M.ask_mechanical_home, ("continue",))

    activity.answer_prompt("continue")

    assert pnp.is_homed() is True, "should have mechanically homed"
    assert pnp.is_xy_calibrated() is True, "should have visually homed"
    assert cameraio_shell.vision_snapshot_ is not None, "should have grabbed an image of the datum board"

    assert_prompt(activity, M.confirm_visually_homed, ("retry", "confirm"))

    # Check ui state
    uistate = activity.get_ui_state()
    assert uistate.progression.check_mechanical_home == "complete"
    assert uistate.progression.check_visual_home == "pending"
    assert uistate.jogger
    assert uistate.jogger.name == "head"
    assert uistate.jogger.axes == "xy"
    assert uistate.jogger.was_jogged is False
    assert uistate.measurement
    assert uistate.measurement.camera == "top"
    assert uistate.measurement.error is None
    assert uistate.measurement.position is not None
    assert uistate.measurement.has_image is True

    # Confirm visual home & check ui state
    activity.answer_prompt("confirm")
    assert pnp.is_xy_calibrated() is True, "should have confirmed visual home"

    uistate = activity.get_ui_state()
    assert uistate.progression.check_visual_home == "complete"
    assert uistate.progression.check_nozzles == "pending"
    assert uistate.jogger is None, "should have cleared the jogger after visual home"
    assert uistate.measurement is None, "should have cleared the measurement after visual home"


def test_homing_not_required(activity_factory: ActivityFactoryFixture):
    activity = activity_factory(PreflightActivity, config_path="empty")
    pnp = activity.context.lumen.pnp

    pnp.set_homed()
    pnp.set_xy_calibrated()

    # Restart the preflight workflow. Now that the machine is homed, it shouldn't require it to be done.
    activity = activity_factory(PreflightActivity, config_path="empty")

    assert_prompt(activity, M.ask_redo_mechanical_home, ("skip", "yes"))

    # Answering "skip" should go to the visual home check
    activity.answer_prompt("skip")
    assert_prompt(activity, M.ask_visual_home, ("skip", "yes"))

    # Answering "skip" should skip to the nozzle offset check
    activity.answer_prompt("skip")

    uistate = activity.get_ui_state()
    assert uistate.progression.check_visual_home == "skipped"
    assert uistate.progression.check_nozzles == "pending"
    assert uistate.jogger is None, "should not have a jogger after skipping visual home"
    assert uistate.measurement is None, "should not have a measurement after skipping visual home"


def test_finish_into_flight(activity_factory: ActivityFactoryFixture):
    activity = activity_factory(PreflightActivity, config_path="empty")
    pnp = activity.context.lumen.pnp

    pnp.set_homed()
    pnp.set_xy_calibrated()

    activity = activity_factory(PreflightActivity, config_path="empty")

    assert_prompt(activity, M.ask_redo_mechanical_home, ("skip", ...))
    activity.answer_prompt("skip")
    assert_prompt(activity, M.ask_visual_home, ("skip", ...))
    activity.answer_prompt("skip")
    assert_prompt(activity, M.ask_check_primary_nozzle_offset, ("skip", ...))
    activity.answer_prompt("skip")
    assert_prompt(activity, M.ask_check_feeders, ("skip", ...))
    activity.answer_prompt("skip")

    assert_prompt(activity, M.ask_start_flight, ("continue", ...))
    uistate = activity.get_ui_state()
    assert uistate.progression.check_flight == "pending"
    assert uistate.completed is False
    assert uistate.cancelled is False

    activity.answer_prompt("continue")

    # Should have changed the activity to flight
    assert activity_factory.current_activity_name == "flight"


def test_check_nozzles(activity_factory: ActivityFactoryFixture, cameraio_shell):
    context = activity_factory.create_context("empty")

    pnp = context.lumen.pnp
    pnp.set_homed()
    pnp.set_xy_calibrated()

    datum_position = pnp.settings.homing_fiducial_position
    original_left_offset, original_right_offset = (
        pnp.settings.nozzles["left"].offset,
        pnp.settings.nozzles["right"].offset,
    )
    pnp.settings.nozzles["left"].offset += Vec2(0.5, -0.5)
    pnp.settings.nozzles["right"].offset += Vec2(0.5, -0.5)

    # start the activity
    activity = activity_factory.create_activity(PreflightActivity)

    # skip homing
    assert_prompt(activity, M.ask_redo_mechanical_home)
    activity.answer_prompt("skip")
    assert_prompt(activity, M.ask_visual_home)
    activity.answer_prompt("skip")

    assert_prompt(activity, M.ask_check_primary_nozzle_offset, ("skip", "yes"))
    activity.answer_prompt("yes")

    assert_prompt(
        activity,
        M.confirm_nozzle_calibration,
        ("retry", "confirm"),
    )
    uistate = activity.get_ui_state()
    assert uistate.check_nozzles.nozzle
    assert uistate.check_nozzles.nozzle.name == "left"
    assert uistate.jogger
    assert uistate.jogger.name == "left"
    assert uistate.jogger.axes == "xy"
    assert uistate.jogger.was_jogged is False
    assert uistate.measurement
    assert uistate.measurement.camera == "bottom"
    assert uistate.measurement.error is None
    assert uistate.measurement.position is not None
    assert uistate.measurement.has_image is True

    assert pnp.settings.nozzles["left"].offset.is_close(original_left_offset, 1e-3), (
        "should have calibrated left nozzle offset back to the true offset"
    )
    left_image = cameraio_shell.vision_snapshot_
    assert left_image is not None, "should have grabbed an image of the left nozzle"

    # should now move the nozzle to the datum board to check the calibration
    activity.answer_prompt("confirm")
    assert_prompt(
        activity,
        M.confirm_nozzle_on_datum,
        ("confirm",),
    )
    assert pnp.nozzle_position("left").is_close(datum_position)

    # confirming should save the offset and move to the right nozzle.
    activity.answer_prompt("confirm")
    assert pnp.settings.nozzles["left"].offset.is_close(original_left_offset, 1e-3), (
        "should not have changed the offset if not jogged during the datum check"
    )

    # Camera check

    assert_prompt(
        activity,
        M.ask_check_bottom_camera,
        ("skip", "yes"),
    )

    activity.answer_prompt("yes")

    # Right nozzle check.
    assert_prompt(
        activity,
        M.ask_check_other_nozzle_offsets,
        ("skip", "yes"),
    )

    activity.answer_prompt("yes")
    assert_prompt(
        activity,
        M.confirm_nozzle_calibration,
        ("retry", "confirm"),
    )

    uistate = activity.get_ui_state()
    assert uistate.check_nozzles.nozzle
    assert uistate.check_nozzles.nozzle.name == "right"
    assert uistate.jogger
    assert uistate.jogger.name == "right"

    assert pnp.settings.nozzles["right"].offset.is_close(original_right_offset, 1e-3), (
        "should have calibrated right nozzle offset back to the true offset"
    )
    right_image = cameraio_shell.vision_snapshot_
    assert right_image is not None, "should have grabbed an image of the right nozzle"
    assert left_image != right_image, "should have grabbed different images for the left and right nozzles"

    # should now move the nozzle to the datum board to check the calibration
    activity.answer_prompt("confirm")
    assert_prompt(
        activity,
        M.confirm_nozzle_on_datum,
        ("confirm",),
    )
    assert pnp.nozzle_position("right").is_close(datum_position)

    # Jogging and then confirming should update the offset.
    delta = Vec2(1, 2)
    activity.jog_xy("right", datum_position + delta)
    activity.answer_prompt("confirm")
    assert pnp.settings.nozzles["right"].offset.is_close(original_right_offset - delta, 1e-3), (
        "have changed the offset if jogged during the datum check"
    )


def test_check_feeders(activity_factory: ActivityFactoryFixture):
    context = activity_factory.create_context("preflight-feeders")
    feeders_config = context.job.config.feeders

    pnp = context.lumen.pnp
    pnp.set_homed()
    pnp.set_xy_calibrated()

    sim_photon = activity_factory.simulator.lumen.photon
    sim_photon.set_all_feeders_present(present=False)

    # start the activity
    activity = activity_factory.create_activity(PreflightActivity)

    # skip homing and nozzle offsets
    assert_prompt(activity, M.ask_redo_mechanical_home)
    activity.answer_prompt("skip")
    assert_prompt(activity, M.ask_visual_home)
    activity.answer_prompt("skip")
    assert_prompt(activity, M.ask_check_primary_nozzle_offset)
    activity.answer_prompt("skip")

    # Should immediately go to checking photon:1, as it's enabled but not present.
    assert_prompt(
        activity,
        M.ask_feeder_not_present,
        ("retry",),
    )
    uistate = activity.get_ui_state()
    assert uistate.check_feeders.feeder
    assert uistate.check_feeders.feeder.name == "photon:1"

    # Add photon:1 to the simulator. It should now be present, so it should advance to checking the pick xyz
    sim_photon.feeders[1].present = True
    activity.answer_prompt("retry")
    assert_prompt(
        activity,
        M.ask_check_feeder_location,
        ("skip", "yes"),
    )
    activity.answer_prompt("yes")
    assert_prompt(
        activity,
        M.confirm_feeder_location,
        ("confirm",),
    )

    uistate = activity.get_ui_state()
    assert uistate.jogger, "should have a jogger for the feeder pick location check"
    assert uistate.jogger.name == "left"
    assert uistate.jogger.axes == "xyz"
    assert uistate.jogger.was_jogged is False
    assert uistate.measurement is None, "should not have a measurement for the feeder check"

    # Should have moved to the pick location for photon:1
    pick_xyz = feeders_config.feeders["photon:1"].pick_xyz
    assert pick_xyz is not None, "should have a pick location for photon:1"
    assert pnp.nozzle_position("left") == Vec3(pick_xyz)

    # Jog the position, save it, and re-check.
    activity.jog_xyz("left", Vec3(pick_xyz) + Vec3(1, 2, 3))
    jogged_xyz = pnp.nozzle_position("left")

    pick_xyz = feeders_config.feeders["photon:1"].pick_xyz
    assert pick_xyz is not None, "should have a pick location for photon:1"
    assert jogged_xyz != Vec3(pick_xyz), "should have moved the nozzle away from the pick location"

    activity.answer_prompt("confirm")

    pick_xyz = feeders_config.feeders["photon:1"].pick_xyz
    assert pick_xyz is not None, "should have a pick location for photon:1"
    assert Vec3(pick_xyz) == jogged_xyz, "the feeder pick location should have been updated"

    # It should now be checking the second feeder.
    assert_prompt(activity, M.ask_feeder_not_present, ("retry",))
    uistate = activity.get_ui_state()
    assert uistate.check_feeders.feeder
    assert uistate.check_feeders.feeder.name == "photon:2"

    # Add photon:2 to the simulator. Since there's no pick location set, it should proceed past the "check location"
    # prompt to the "set location" prompt.
    sim_photon.feeders[2].present = True
    activity.answer_prompt("retry")
    assert_prompt(activity, M.confirm_feeder_location, ("confirm",))

    activity.jog_xyz("right", Vec3(pick_xyz) + Vec3(3, 2, 1))
    jogged_xyz = pnp.nozzle_position("right")
    activity.answer_prompt("confirm")

    pick_xyz = feeders_config.feeders["photon:2"].pick_xyz
    assert pick_xyz is not None, "should have a pick location for photon:2"
    assert Vec3(pick_xyz) == jogged_xyz, "the feeder pick location should have been updated"

    # The third feeder in the config is disabled, so it should skip it. For this set of configuration, there's no boards
    # so it'll skip to the end.
    assert_prompt(activity, M.ask_start_flight, ("continue",))


def test_check_board_poses(activity_factory: ActivityFactoryFixture, cameraio_shell):
    context = activity_factory.create_context("preflight-boards")

    pnp = context.lumen.pnp
    pnp.set_homed()
    pnp.set_xy_calibrated()

    # Add the board to the simulator.
    sim_lumen = activity_factory.simulator.lumen
    sim_lumen.add_board("ftp", position=(300, 200), rotation=0)

    # start the activity
    activity = activity_factory.create_activity(PreflightActivity)

    # skip homing, nozzle offsets, and feeders.
    assert_prompt(activity, M.ask_redo_mechanical_home)
    activity.answer_prompt("skip")
    assert_prompt(activity, M.ask_visual_home)
    activity.answer_prompt("skip")
    assert_prompt(activity, M.ask_check_primary_nozzle_offset)
    activity.answer_prompt("skip")
    assert_prompt(activity, M.ask_check_feeders)
    activity.answer_prompt("skip")

    # Should now be checking the board pose for the first board (ftp).
    assert_prompt(
        activity,
        M.ask_check_board_pose,
        ("skip", "yes"),
    )
    uistate = activity.get_ui_state()
    assert uistate.check_boards.board
    assert uistate.check_boards.board.name == "ftp"

    activity.answer_prompt("yes")

    # Should now be confirming the fiducial locations.
    for n in range(1, 4):
        fiducial_name = f"FID{n}"

        assert_prompt(activity, M.confirm_fiducial_location, ("manual", "retry", "confirm", ...))
        uistate = activity.get_ui_state()
        assert uistate.check_boards.board
        assert uistate.check_boards.board.name == "ftp"
        assert uistate.check_boards.fiducial is not None
        assert uistate.check_boards.fiducial.board_name == "ftp"
        assert uistate.check_boards.fiducial.name == fiducial_name
        assert uistate.jogger
        assert uistate.jogger.name == "head"
        assert uistate.jogger.axes == "xy"
        assert uistate.measurement
        assert uistate.measurement.camera == "top"
        assert uistate.measurement.error is None
        assert uistate.measurement.position is not None
        assert uistate.measurement.has_image is True
        assert cameraio_shell.vision_snapshot_ is not None, f"should have grabbed an image of {fiducial_name}"

        activity.answer_prompt("confirm")

    # Should have saved fiducial measurements and the board pose
    board = context.job.boards["ftp"]

    assert board.fiducial_measurements, "should have saved fiducial measurements for the board"

    pose = board.measured_pose
    assert pose is not None
    assert pose.world_position.is_close(Vec2(300, 200), 1e-3), (
        "should have set the board position close to the simulated board position"
    )
    assert pose.world_rotation.degrees == pytest.approx(0, 1e-1, 1e-1), (
        "should have set the board rotation close to the simulated board rotation"
    )

    # Should now ask to start flight
    assert_prompt(activity, M.ask_start_flight, ("continue",))


def test_check_fiducial_change_parameters(activity_factory: ActivityFactoryFixture, cameraio_shell):
    context = activity_factory.create_context("preflight-boards")

    pnp = context.lumen.pnp
    pnp.set_homed()
    pnp.set_xy_calibrated()

    # Add the board to the simulator.
    sim_lumen = activity_factory.simulator.lumen
    sim_lumen.add_board("ftp", position=(300, 200), rotation=0)

    # start the activity
    activity = activity_factory.create_activity(PreflightActivity)

    # skip homing, nozzle offsets, and feeders.
    assert_prompt(activity, M.ask_redo_mechanical_home)
    activity.answer_prompt("skip")
    assert_prompt(activity, M.ask_visual_home)
    activity.answer_prompt("skip")
    assert_prompt(activity, M.ask_check_primary_nozzle_offset)
    activity.answer_prompt("skip")
    assert_prompt(activity, M.ask_check_feeders)
    activity.answer_prompt("skip")

    # Should now be checking the board pose for the first board (ftp).
    assert_prompt(activity, M.ask_check_board_pose)
    activity.answer_prompt("yes")
    # Should now be confirming the fiducial locations.
    assert_prompt(activity, M.confirm_fiducial_location)

    uistate = activity.get_ui_state()
    assert uistate.check_boards.fiducial is not None
    assert uistate.check_boards.fiducial.board_name == "ftp"
    assert uistate.check_boards.fiducial.name == "FID1"
    assert uistate.check_boards.fiducial.light_sensitivity == 0.5
    assert uistate.check_boards.fiducial.diameter == 1.0

    # Modify the fiducial detection parameters, make sure they stick after a retry. This should cause it to fail to
    # detect the fiducial, and prompt to retry.
    activity.set_fiducial_detection_options(light_sensitivity=0.1, diameter=2.0)
    uistate = activity.get_ui_state()
    assert uistate.check_boards.fiducial is not None
    assert uistate.check_boards.fiducial.light_sensitivity == 0.1
    assert uistate.check_boards.fiducial.diameter == 2.0

    activity.answer_prompt("retry")
    assert_prompt(activity, M.retry_fiducial_location)

    uistate = activity.get_ui_state()
    assert uistate.check_boards.fiducial is not None
    assert uistate.check_boards.fiducial.board_name == "ftp"
    assert uistate.check_boards.fiducial.name == "FID1"
    assert uistate.check_boards.fiducial.light_sensitivity == 0.1
    assert uistate.check_boards.fiducial.diameter == 2.0


def test_check_fiducial_manually_set_position(activity_factory: ActivityFactoryFixture, cameraio_shell):
    context = activity_factory.create_context("preflight-boards")

    pnp = context.lumen.pnp
    pnp.set_homed()
    pnp.set_xy_calibrated()

    # Add the board to the simulator.
    sim_lumen = activity_factory.simulator.lumen
    sim_lumen.add_board("ftp", position=(300, 200), rotation=0)

    # start the activity
    activity = activity_factory.create_activity(PreflightActivity)

    # skip homing, nozzle offsets, and feeders.
    assert_prompt(activity, M.ask_redo_mechanical_home)
    activity.answer_prompt("skip")
    assert_prompt(activity, M.ask_visual_home)
    activity.answer_prompt("skip")
    assert_prompt(activity, M.ask_check_primary_nozzle_offset)
    activity.answer_prompt("skip")
    assert_prompt(activity, M.ask_check_feeders)
    activity.answer_prompt("skip")

    # Should now be checking the board pose for the first board (ftp).
    assert_prompt(activity, M.ask_check_board_pose)
    activity.answer_prompt("yes")
    # Should now be confirming the fiducial locations.
    assert_prompt(activity, M.confirm_fiducial_location)

    uistate = activity.get_ui_state()
    assert uistate.check_boards.fiducial is not None
    assert uistate.check_boards.fiducial.board_name == "ftp"
    assert uistate.check_boards.fiducial.name == "FID1"

    # Jog the machine and then manually set the fiducial position.
    activity.jog_xy("head", Vec2(100, 100))
    activity.answer_prompt("manual")

    # Check that it saved the manual position
    board = context.job.boards["ftp"]
    assert board.fiducial_measurements["FID1"].world_position == (100, 100), "should have saved the manual position"
