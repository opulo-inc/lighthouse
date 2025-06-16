# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from types import EllipsisType

import pytest

from glimmer.common.geometry import Vec2, Vec3

from ._test_helpers import ActivityFactoryFixture
from .preflight_activity import PreflightActivity
from .preflight_workflow import PromptMessage
from .preflight_workflow import assert_prompt as preflight_assert_prompt


def assert_prompt(
    activity: PreflightActivity,
    match_message: str,
    match_options: tuple[PromptMessage | str | EllipsisType, ...] = (),
    **match_context: str | EllipsisType,
):
    __tracebackhide__ = True
    state = activity.get_ui_state()
    return preflight_assert_prompt(
        state,
        match_message=match_message,
        match_options=match_options,
        match_context=match_context,
    )


def test_create(activity_factory: ActivityFactoryFixture):
    activity = activity_factory(PreflightActivity, config_path="ftp")

    uistate = activity.get_ui_state()
    assert uistate.current_action == "prompt:suspend"

    # entering the activity should start the workflow
    assert_prompt(activity, PromptMessage.ask_mechanical_home)


def test_homing(activity_factory: ActivityFactoryFixture, cameraio_shell):
    activity = activity_factory(PreflightActivity, config_path="empty")
    pnp = activity.context.lumen.pnp

    assert pnp.is_homed() is False
    assert pnp.is_xy_calibrated() is False

    assert_prompt(activity, PromptMessage.ask_mechanical_home, ("continue",))

    activity.answer_prompt("continue")

    assert pnp.is_homed() is True, "should have mechanically homed"
    assert pnp.is_xy_calibrated() is True, "should have visually homed"

    assert cameraio_shell.vision_snapshot_ is not None, "should have grabbed an image of the datum board"


def test_homing_not_required(activity_factory: ActivityFactoryFixture):
    activity = activity_factory(PreflightActivity, config_path="empty")
    pnp = activity.context.lumen.pnp

    pnp.set_homed()
    pnp.set_xy_calibrated()

    # # Restart the preflight workflow. Now that the machine is homed, it shouldn't require it to be done.
    activity = activity_factory(PreflightActivity, config_path="empty")

    assert_prompt(activity, PromptMessage.ask_visual_home, ("skip", "yes"))


def test_check_nozzles(activity_factory: ActivityFactoryFixture, cameraio_shell):
    context = activity_factory.create_context("empty")

    pnp = context.lumen.pnp
    pnp.set_homed()
    pnp.set_xy_calibrated()

    original_left_offset, original_right_offset = (
        pnp.settings.nozzles["left"].offset,
        pnp.settings.nozzles["right"].offset,
    )
    pnp.settings.nozzles["left"].offset += Vec2(0.5, -0.5)
    pnp.settings.nozzles["right"].offset += Vec2(0.5, -0.5)

    # start the activity
    activity = activity_factory.create_activity(PreflightActivity)

    # skip visual home
    assert_prompt(activity, PromptMessage.ask_visual_home)
    activity.answer_prompt("skip")

    assert_prompt(activity, PromptMessage.ask_check_nozzle_offsets, ("skip", "yes"))
    activity.answer_prompt("yes")

    assert_prompt(
        activity,
        PromptMessage.confirm_nozzle_offset,
        ("retry", "confirm"),
        current_nozzle="left",
    )

    assert pnp.settings.nozzles["left"].offset.is_close(original_left_offset, 1e-3), (
        "should have calibrated left nozzle offset back to the true offset"
    )

    left_image = cameraio_shell.vision_snapshot_
    assert left_image is not None, "should have grabbed an image of the left nozzle"

    activity.answer_prompt("confirm")
    assert_prompt(
        activity,
        PromptMessage.confirm_nozzle_offset,
        ("retry", "confirm"),
        current_nozzle="right",
    )

    assert pnp.settings.nozzles["right"].offset.is_close(original_right_offset, 1e-3), (
        "should have calibrated right nozzle offset back to the true offset"
    )
    right_image = cameraio_shell.vision_snapshot_
    assert right_image is not None, "should have grabbed an image of the right nozzle"
    assert left_image != right_image, "should have grabbed different images for the left and right nozzles"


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

    # skip visual home and nozzle offsets
    assert_prompt(activity, PromptMessage.ask_visual_home)
    activity.answer_prompt("skip")
    assert_prompt(activity, PromptMessage.ask_check_nozzle_offsets)
    activity.answer_prompt("skip")

    # Should immediately go to checking photon:1, as it's enabled but not present.
    assert_prompt(
        activity,
        PromptMessage.ask_feeder_not_present,
        ("retry",),
        current_feeder_name="photon:1",
    )

    # Add photon:1 to the simulator. It should now be present, so it should advance to checking the pick xyz
    sim_photon.feeders[1].present = True
    activity.answer_prompt("retry")
    assert_prompt(
        activity,
        PromptMessage.ask_check_feeder_location,
        ("skip", "yes"),
        current_feeder_name="photon:1",
    )
    activity.answer_prompt("yes")
    assert_prompt(
        activity,
        PromptMessage.confirm_feeder_location,
        ("confirm",),
        current_feeder_name="photon:1",
    )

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
    assert_prompt(
        activity,
        PromptMessage.ask_feeder_not_present,
        ("retry",),
        current_feeder_name="photon:2",
    )

    # Add photon:2 to the simulator. Since there's no pick location set, it should proceed past the "check location"
    # prompt to the "set location" prompt.
    sim_photon.feeders[2].present = True
    activity.answer_prompt("retry")
    assert_prompt(
        activity,
        PromptMessage.confirm_feeder_location,
        ("confirm",),
        current_feeder_name="photon:2",
    )

    activity.jog_xyz("left", Vec3(pick_xyz) + Vec3(3, 2, 1))
    jogged_xyz = pnp.nozzle_position("left")
    activity.answer_prompt("confirm")

    pick_xyz = feeders_config.feeders["photon:2"].pick_xyz
    assert pick_xyz is not None, "should have a pick location for photon:2"
    assert Vec3(pick_xyz) == jogged_xyz, "the feeder pick location should have been updated"

    # The third feeder in the config is disabled, so it should skip it. For this set of configuration, there's no boards
    # so it'll skip to the end.
    assert_prompt(activity, PromptMessage.ask_start_flight, ("continue",))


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

    # skip visual home, nozzle offsets, and feeders.
    assert_prompt(activity, PromptMessage.ask_visual_home)
    activity.answer_prompt("skip")
    assert_prompt(activity, PromptMessage.ask_check_nozzle_offsets)
    activity.answer_prompt("skip")
    assert_prompt(activity, PromptMessage.ask_check_feeders)
    activity.answer_prompt("skip")

    # Should now be checking the board pose for the first board (ftp).
    assert_prompt(
        activity,
        PromptMessage.ask_check_boards,
        ("skip", "yes"),
        current_board_name="ftp",
    )
    activity.answer_prompt("yes")

    # Should now be confirming the fiducial locations.
    for n in range(1, 4):
        fiducial_name = f"FID{n}"
        assert_prompt(
            activity,
            PromptMessage.confirm_fiducial_location,
            ("retry", "confirm", ...),
            current_board_name="ftp",
            current_fiducial_name=fiducial_name,
        )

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
    assert_prompt(activity, PromptMessage.ask_start_flight, ("continue",))
    activity.answer_prompt("continue")

    assert activity.get_ui_state().complete is True, "should have completed the preflight workflow"
