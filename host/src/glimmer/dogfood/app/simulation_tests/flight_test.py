# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path

import pytest
import pytest_asyncio

from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.common.itertools_ext import unique_justseen
from glimmer.common.result import is_ok, unwrap
from glimmer.common.testing import OnFailFixture
from glimmer.dogfood.app import flight, job
from glimmer.dogfood.app.flight.rpc import Flight, LastAction
from glimmer.dogfood.common import rpc

from . import flight_checker
from .conftest import Context


@pytest.fixture
def context(context: Context) -> Context:
    context.load_config("ring-light-two")
    context.app.load_job("job")
    context.setup_flight()
    return context


DEFAULT_STUCK_TIMEOUT = 5.0
DEFAULT_OVERALL_TIMEOUT = 120.0


@dataclass(repr=False, slots=True, kw_only=True)
class Helper:
    context: Context
    client: rpc.TestClient = field(init=False)
    checker: flight_checker.Checker = field(init=False)

    def __post_init__(self):
        self.client = self.context.client
        self.checker = flight_checker.Checker.load(
            simulator=self.context.simulator,
            path=self.context.config_path / "simulator.toml",
        )

    @property
    def simulator(self):
        return self.context.simulator

    @property
    def sim_bottom_camera_position(self) -> Vec2:
        return self.simulator.lumen.bottom_camera.xy()

    @property
    def r1_sim_feeder(self):
        return self.simulator.lumen.photon.feeders[1]

    @property
    def r1_sim_nozzle(self):
        return self.simulator.lumen.left_nozzle

    @property
    def r1_feeder(self):
        with self.context.app.context() as svcs:
            assert (part := self.r1_job.part)
            return unwrap(svcs.feeders.feeder_for_part(part))

    @property
    def r1_job(self):
        return self.job.boards["ring-light"].placements["R1"]

    @property
    def d1_flight(self):
        return self.flight.boards["ring-light"].placements["D1"]

    @property
    def d1_job(self):
        return self.job.boards["ring-light"].placements["D1"]

    @property
    def d1_sim_nozzle(self):
        return self.simulator.lumen.right_nozzle

    @property
    def job(self) -> job.Job:
        with self.context.app.readonly_context() as svcs:
            return svcs.job.get()

    @property
    def flight(self) -> flight.Flight:
        with self.context.app.context() as svcs:
            return svcs.flight.get()

    @property
    def last_flight_report(self) -> Path | None:
        with self.context.app.context() as svcs:
            return svcs.flight_report.last_report

    async def start(self):
        return await self.client.call("app.internal_direct_start_flight")

    async def get(self) -> Flight:
        return await self.client.call("flight.get", result_type=flight.rpc.Flight)

    async def exit(self) -> Flight:
        return await self.client.call("app.exit_flight")

    async def wait_for(
        self,
        predicate: Callable[[flight.rpc.Flight], bool],
        stuck_timeout: float = DEFAULT_STUCK_TIMEOUT,
        overall_timeout: float = DEFAULT_OVERALL_TIMEOUT,
    ):
        # NOTE: This is a little complicated if we just used a simple timeout, tests would be flaky on slower machines,
        # but we also don't want to wait indefinitely if the flight gets stuck. So we use two timeouts: an overall
        # timeout that is fairly long, and a stuck timeout that is shorter. If the flight changes state within the
        # stuck timeout, we reset the stuck timeout, otherwise, it fails early. If the overall timeout is reached, it
        # also fails, mostly just to keep tests from hanging indefinitely if something really goes wrong.
        last = None

        async with asyncio.timeout(overall_timeout):
            try:
                async with asyncio.timeout(stuck_timeout) as stuck_to:
                    while True:
                        current = await self.get()

                        if predicate(current):
                            return

                        # check if flight is making progress and give it more time.
                        if last is None or (
                            current.state != last.state
                            or current.autopilot_state != last.autopilot_state
                            or current.last_action != last.last_action
                        ):
                            stuck_to.reschedule(asyncio.get_running_loop().time() + stuck_timeout)

                        last = current

                        await asyncio.sleep(0.1)

            except TimeoutError:
                msg = f"flight did not change state within the stuck timeout of {stuck_timeout} seconds"
                if last is not None:
                    msg += f" {last.state=} {last.autopilot_state=} {last.last_action=}"
                raise TimeoutError(msg) from None

    async def wait_for_state(
        self,
        state: str,
        stuck_timeout: float = DEFAULT_STUCK_TIMEOUT,
        overall_timeout: float = DEFAULT_OVERALL_TIMEOUT,
    ):
        await self.wait_for(
            lambda flight: flight.state == state, stuck_timeout=stuck_timeout, overall_timeout=overall_timeout
        )

    async def wait_for_pause(
        self,
        stuck_timeout: float = DEFAULT_STUCK_TIMEOUT,
        overall_timeout: float = DEFAULT_OVERALL_TIMEOUT,
    ):
        await self.wait_for(
            lambda flight: flight.autopilot_state == "paused",
            stuck_timeout=stuck_timeout,
            overall_timeout=overall_timeout,
        )

    async def advance(self) -> LastAction:
        return await self.client.call("flight.advance", result_type=flight.rpc.LastAction)

    def advance_notifications(self) -> Iterable[tuple[str, str | None, str | None]]:
        all_notifs = self.client.notifications.of_type(type=flight.rpc.Flight)
        advance_notifs = (result for notif in all_notifs if (result := notif.last_action) is not None)
        tupled = ((notif.type, notif.board, notif.placement) for notif in advance_notifs)
        unique = unique_justseen(tupled)
        return unique


@pytest_asyncio.fixture
async def h(context: Context) -> Helper:
    h = Helper(context=context)
    await h.start()
    return h


@pytest.mark.slow
@pytest.mark.asyncio
async def test_step_by_step(h: Helper):
    # NOTE: This largely mirrors the steps in flight/service_test.py, just via RPC and with the simulator.

    resp = await h.get()
    assert resp.autopilot_state == "paused", "flight should be paused at start"
    assert resp.state == "not_started", "flight should be not started"
    assert resp.current_board is None, "there should not be a current board yet"
    assert resp.current_placement is None, "there should not be a current placement yet"

    assert (await h.advance()).type == "started_flight"

    resp = await h.advance()
    assert resp.type == "started_board"
    assert resp.board == "ring-light"

    placement_names = ("D1", "R1", "U1")

    for placement_name in placement_names:
        resp = await h.advance()
        assert resp.type == "started_placement"
        assert resp.board == "ring-light"
        assert resp.placement == placement_name

        resp = await h.advance()
        assert resp.type == "fed"

        resp = await h.advance()
        assert resp.type == "picked"

        resp = await h.advance()
        assert resp.type == "aligned"

        resp = await h.advance()
        assert resp.type == "placed"

        resp = await h.advance()
        assert resp.type == "finished_placement"

    resp = await h.advance()
    assert resp.type == "finished_board"
    assert resp.board == "ring-light"

    resp = await h.advance()
    assert resp.type == "finished_flight"

    resp = await h.get()
    assert resp.state == "done", "flight should be done"
    assert resp.autopilot_state == "paused", "autopilot should still be paused after flight completion"
    assert resp.current_board is None, "there should not be a current board"
    assert resp.current_placement is None, "there should not be a current placement"

    # Exiting flight now should finalize the report.
    resp = await h.exit()

    # Check that the flight report was created. We don't do any further checks here since it's tested elsewhere, this
    # is mostly just making sure the code in app and datastore are doing the right thing.
    report = h.last_flight_report
    assert report is not None, "a flight report should have been created"
    assert report.exists(), "flight report file should exist"


@pytest.mark.slow
@pytest.mark.asyncio
async def test_automated(h: Helper):
    # NOTE: The largely mirrors the steps in flight/autopilot_test.py, just via RPC and with the simulator.
    await h.client.call("flight.resume")

    await h.wait_for_state("done")

    # Pluck all unique advance results from notifications
    advances = iter(h.advance_notifications())

    assert next(advances) == ("started_flight", None, None)
    assert next(advances) == ("started_board", "ring-light", None)

    placement_names = ("D1", "R1", "U1")
    for placement_name in placement_names:
        assert next(advances) == ("started_placement", "ring-light", placement_name)
        assert next(advances) == ("started_feeding", "ring-light", placement_name)
        assert next(advances) == ("fed", "ring-light", placement_name)
        assert next(advances) == ("started_picking", "ring-light", placement_name)
        assert next(advances) == ("picked", "ring-light", placement_name)
        assert next(advances) == ("started_aligning", "ring-light", placement_name)
        assert next(advances) == ("aligned", "ring-light", placement_name)
        assert next(advances) == ("started_placing", "ring-light", placement_name)
        assert next(advances) == ("placed", "ring-light", placement_name)
        assert next(advances) == ("finished_placement", "ring-light", placement_name)

    assert next(advances) == ("finished_board", "ring-light", None)
    assert next(advances) == ("finished_flight", None, None)

    resp = await h.get()
    assert resp.state == "done", "flight should be done"
    assert resp.autopilot_state == "paused", "autopilot should be paused after flight completion"
    assert resp.current_board is None, "there should not be a current board"
    assert resp.current_placement is None, "there should not be a current placement"


@pytest.mark.slow
@pytest.mark.asyncio
async def test_restart(h: Helper):
    await h.client.call("flight.resume")

    await h.wait_for_state("done")

    # Restart the flight
    await h.client.call("app.restart_flight")

    resp = await h.get()
    # assert resp.state == "not_started", "after restarting, flight should be not started"
    assert resp.autopilot_state == "paused", "after restarting, flight should be paused"
    assert resp.current_board is None, "after restarting, there should not be a current board"
    assert resp.current_placement is None, "after restarting, there should not be a current placement"


@pytest.mark.parametrize(
    ("name", "expected_failures"),
    [
        pytest.param("ring-light-two", {}, id="ring-light-two"),
        pytest.param("ring-light", {}, id="ring-light"),
        pytest.param("ftp", {}, id="ftp"),
        # NOTE: D1 and D2 aren't well detected by vision, so they are expected to fail.
        pytest.param("hydrogen", {"D1", "D2"}, id="hydrogen"),
    ],
)
@pytest.mark.slow
@pytest.mark.asyncio
async def test_checked(
    context: Context,
    name: str,
    expected_failures: set[str],
    onfail: OnFailFixture,
):
    context.load_config(name)
    context.app.load_job("job")
    context.setup_flight()
    client = context.client

    h = Helper(context=context)
    job = h.job

    await h.start()
    await client.call("flight.resume")

    await h.wait_for_state("done")

    result = h.checker.check_board(
        placements=(
            flight_checker.Placement(
                pose=placement.pose,
                part=placement.resolved_part.name,
                xfail=placement.name in expected_failures,
            )
            for placement in job.placeable_placements
            # NOTE: This is always true, but pyright can't infer it.
            if placement.resolved_part is not None
        ),
    )

    onfail(result.save_images)

    result.assert_succeeded()


@pytest.mark.slow
@pytest.mark.asyncio
async def test_operator_cancels_immediately(h: Helper):
    resp = await h.client.call("flight.cancel", result_type=flight.rpc.Flight)

    assert resp.state == "done"
    assert resp.outcome == "cancelled"


@pytest.mark.slow
@pytest.mark.asyncio
async def test_operator_cancels_and_restarts(h: Helper):
    resp = await h.client.call("flight.cancel", result_type=flight.rpc.Flight)

    assert resp.state == "done"
    assert resp.outcome == "cancelled"

    await h.start()
    resp = await h.get()

    assert resp.state != "done", "after starting a new flight, state should no longer be done"


@pytest.mark.slow
@pytest.mark.asyncio
async def test_operator_retries_feed(h: Helper):
    h.r1_sim_feeder.last_feed_status = "unknown_error"

    await h.client.call("flight.set_pause_on_fail", dict(enabled=True))
    await h.client.call("flight.resume")

    await h.wait_for_pause()

    resp = await h.get()
    assert resp.autopilot_state == "paused"
    assert resp.current_placement is not None
    assert resp.current_placement.name == "R1"
    assert resp.paused_on is not None
    assert resp.paused_on.placement == "R1"
    assert resp.paused_on.board == "ring-light"

    h.r1_sim_feeder.last_feed_status = "success"

    resp = await h.client.call("flight.retry_feed", result_type=flight.rpc.Placement)
    assert resp.name == "R1"
    assert resp.state == "fed"

    await h.client.call("flight.resume")
    await h.wait_for_state("done")

    resp = await h.get()
    assert resp.outcome == "completed", "should be fully completed, since the feed was retried successfully"
    assert resp.boards[0].outcome == "completed", "board should be fully completed"
    assert resp.boards[0].placements[1].name == "R1"
    assert resp.boards[0].placements[1].outcome == "placed", "placement R1 should have been placed autonomously"


@pytest.mark.slow
@pytest.mark.asyncio
async def test_operator_resumes_after_feed_failure(h: Helper):
    h.r1_sim_feeder.last_feed_status = "unknown_error"

    await h.client.call("flight.set_pause_on_fail", dict(enabled=True))
    await h.client.call("flight.resume")

    await h.wait_for_pause()
    resp = await h.get()
    assert resp.paused_on is not None
    assert resp.paused_on.placement == "R1"

    # Don't clear the feed error, just resume. This should cause the placement to be marked as failed.

    await h.client.call("flight.resume")
    await h.wait_for_state("done")

    resp = await h.get()
    assert resp.outcome == "partially_completed", "flight should be partially completed due to R1 failing"
    assert resp.boards[0].outcome == "partially_completed", "board should be partially completed"
    assert resp.boards[0].placements[1].name == "R1"
    assert resp.boards[0].placements[1].outcome == "failed", "placement R1 should have failed due to feed error"
    assert resp.boards[0].placements[1].failed_reason == "feed_failed"


@pytest.mark.slow
@pytest.mark.asyncio
async def test_operator_retries_pick(h: Helper):
    # NOTE: At the moment, there's no real machine-level feedback on if a pick fails or succeeds, since we're not doing
    # vacuum sensing yet. Even if we did, there's still a chance of a false negative. So for this test, we pause right
    # after picking, as if the operator noticed the pick failed.

    await h.client.call(
        "flight.add_pause_point",
        dict(pause_point=dict(board="ring-light", placement="R1", type="picked")),
    )
    await h.client.call("flight.resume")

    await h.wait_for_pause()

    resp = await h.get()
    assert resp.autopilot_state == "paused"
    assert resp.current_placement is not None
    assert resp.current_placement.name == "R1"
    assert resp.paused_on is not None
    assert resp.paused_on.placement == "R1"

    resp = await h.client.call("flight.retry_pick", result_type=flight.rpc.Placement)
    assert resp.name == "R1"
    assert resp.state == "picked"
    assert resp.discard_count == 1, "should have discard the first pick"
    assert resp.pick_count == 2, "should have been picked twice"


@pytest.mark.slow
@pytest.mark.asyncio
async def test_operator_changes_pick_location(h: Helper):
    # In this test, we'll simulate the operator noticing that the pick location for R1 is bad (e.g. part is missing),
    # pausing the job, changing the pick location, and the resuming the job.

    # Change the spawn point for simulator parts, so we can later test that changing the pick position does indeed
    # pick the part.
    new_pick_position = Vec3(1, 2, 3)
    h.r1_sim_feeder.pick_xyz = new_pick_position

    # Run flight until after R1 is picked.
    await h.client.call(
        "flight.add_pause_point",
        dict(pause_point=dict(board="ring-light", placement="R1", type="picked")),
    )
    await h.client.call("flight.resume")
    await h.wait_for_pause()

    resp = await h.get()
    assert resp.autopilot_state == "paused"
    assert resp.current_placement is not None
    assert resp.current_placement.name == "R1"

    assert h.r1_sim_nozzle.part() is None, "simulator nozzle should not have a part since the feeder location is wrong"

    # Now do operator takeover to change the pick location.
    resp = await h.client.call("flight.takeover_pick", result_type=flight.rpc.Placement)
    assert resp.takeover_state == "pick"

    resp = await h.client.call("flight.disable_vacuum", result_type=flight.rpc.Placement)
    resp = await h.client.call(
        "flight.adjust_pick_position",
        dict(position=new_pick_position),
        result_type=flight.rpc.Placement,
    )

    assert resp.pick_position == new_pick_position, "adjusted pick position should be set"
    assert h.r1_sim_nozzle.xyz() == new_pick_position, "nozzle should have moved to new pick position"

    # Retry the pick
    resp = await h.client.call("flight.retry_pick", result_type=flight.rpc.Placement)
    assert resp.state == "picked"

    assert h.r1_sim_nozzle.part() is not None, (
        "simulator nozzle should have a part because the new pick location is correct"
    )

    # Confirm the pick
    resp = await h.client.call("flight.confirm_picked", result_type=flight.rpc.Placement)
    assert resp.state == "picked"

    # Make sure the new pick location is saved to the job and persisted.
    feeder = h.r1_feeder
    assert feeder.position == new_pick_position, "feeder pick position should be updated in the job"


@pytest.mark.slow
@pytest.mark.asyncio
async def test_operator_changes_detection_options(h: Helper):
    # Similar to `test_operator_changes_pick_location`, but this time we pause after aligning and change detection
    # options.

    # Force detection error by changing R1's detection options to something absurd.
    job_placement = h.job.boards["ring-light"].placements["R1"]
    job_part = job_placement.resolved_part
    assert job_part is not None

    original_light_sensitivity = job_part.light_sensitivity
    original_diameter = max(job_part.size)

    job_part.light_sensitivity = 0
    job_part.size = Vec2(0.01, 0.01)

    await h.client.call("flight.resume")

    await h.wait_for_pause()

    resp = await h.get()
    assert resp.autopilot_state == "paused"
    assert resp.current_placement is not None
    assert resp.current_placement.name == "R1"
    assert resp.paused_on is not None
    assert resp.paused_on.placement == "R1"

    # Takeover, change detection options to reasonable values, retry align.
    resp = await h.client.call("flight.takeover_align", result_type=flight.rpc.Placement)
    assert resp.state == "align_failed"
    assert resp.takeover_state == "align"

    resp = await h.client.call(
        "flight.adjust_detection_options",
        dict(
            options=dict(
                light_sensitivity=original_light_sensitivity,
                diameter=original_diameter,
            ),
        ),
    )

    resp = await h.client.call("flight.retry_align", result_type=flight.rpc.Placement)
    assert resp.name == "R1"
    assert resp.detection_options.light_sensitivity == original_light_sensitivity
    assert resp.detection_options.diameter == original_diameter
    assert resp.state == "aligned"
    assert is_ok(resp.align_result)
    assert resp.align_result.value.annotated_image_url is not None

    # Confirm align
    resp = await h.client.call("flight.confirm_aligned", result_type=flight.rpc.Placement)
    assert resp.state == "aligned"

    # Check that the new detection options are saved to the job and persisted.
    part = h.job.parts[job_part.name]

    assert part.light_sensitivity == original_light_sensitivity, "part light sensitivity should be updated in the job"
    assert max(part.size) == original_diameter, "part size should be updated in the job"


@pytest.mark.slow
@pytest.mark.asyncio
async def test_operator_adjusts_alignment(h: Helper):
    await h.client.call(
        "flight.add_pause_point",
        dict(pause_point=dict(board="ring-light", placement="D1", type="aligned")),
    )
    await h.client.call("flight.resume")

    await h.wait_for_pause()

    resp = await h.get()
    assert resp.autopilot_state == "paused"
    assert resp.current_placement is not None
    assert resp.current_placement.name == "D1"

    pose = resp.current_placement.part_pose
    assert pose is not None

    # Takeover and adjust alignment.
    resp = await h.client.call("flight.takeover_align", result_type=flight.rpc.Placement)
    assert resp.state == "aligned"
    assert resp.takeover_state == "align"
    assert resp.target_part_pose is not None

    new_offset = Vec2(0.5, 1)
    new_rotation = resp.target_part_pose.estimated_nozzle_rotation + Angle(degrees=45)

    resp = await h.client.call(
        "flight.adjust_part_pose",
        dict(
            offset=new_offset,
            rotation=new_rotation,
        ),
        result_type=flight.rpc.Placement,
    )

    assert h.d1_sim_nozzle.xy() == h.sim_bottom_camera_position + new_offset, (
        "nozzle should have moved from the bottom camera position by the offset"
    )
    assert h.d1_sim_nozzle.r() == new_rotation, "nozzle should have rotated to exactly the new rotation"

    # Confirm the alignment, check the confirmed pose.
    resp = await h.client.call("flight.confirm_aligned", result_type=flight.rpc.Placement)

    assert is_ok(resp.align_result)
    assert resp.align_result.value.by == "operator", "alignment should be marked as done by the operator"
    assert resp.part_pose is not None
    assert resp.part_pose.offset_from_reference.xy == new_offset, "part pose offset should be updated to the new offset"
    assert resp.part_pose.nozzle_rotation == new_rotation, "part pose rotation should be updated to the new rotation"

    # Advance so the placement gets placed.
    await h.client.call("flight.advance")

    # Check the placement's final pose.
    # The placement should be off from its real destination by exactly the adjustments we made.
    placement = h.d1_job
    checked = h.checker.check_placement(
        placement=flight_checker.Placement(pose=placement.pose, part=placement.part or ""),
    )

    assert checked.positional_difference.is_close(Vec2(0.5, 1))
    assert checked.rotational_difference.is_close(Angle(degrees=45))
