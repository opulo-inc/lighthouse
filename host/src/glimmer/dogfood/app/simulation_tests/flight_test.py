# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from glimmer.common.itertools_ext import unique_justseen
from glimmer.common.timeout import Timeout
from glimmer.dogfood.app import App, flight
from glimmer.dogfood.common import rpc
from glimmer.pnp import PickAndPlace


@pytest.fixture(autouse=True)
def setup(app: App, pnp: PickAndPlace):
    # Initialize all feeders

    app.feeders.initialize_feeders()

    job = app.datastore.job.get()

    for feeder in job.feeders.values():
        feeder.is_confirmed = True

    app.datastore.job.save()

    # Setup pnp state
    pnp.set_homed()
    pnp.set_xy_calibrated()


def test_step_by_step(client: rpc.LiveTestClient):
    # NOTE: This largely mirrors the steps in flight/service_test.py, just via RPC and with the simulator.

    client.call("app.start_flight")

    def get():
        return client.call("flight.get", result_type=flight.rpc.Flight)

    resp = get()
    assert resp.runner_state == "paused", "flight should be paused at start"
    assert resp.state == "not_started", "flight should be not started"
    assert resp.current_board is None, "there should not be a current board yet"
    assert resp.current_placement is None, "there should not be a current placement yet"

    def advance():
        return client.call("flight.advance", result_type=flight.rpc.AdvanceResult)

    assert advance().status == "started_flight"

    resp = advance()
    assert resp.status == "started_board"
    assert resp.board == "ring-light"

    placement_names = ("D1", "R1", "U1")

    for placement_name in placement_names:
        resp = advance()
        assert resp.status == "started_placement"
        assert resp.board == "ring-light"
        assert resp.placement == placement_name

        resp = advance()
        assert resp.status == "fed_placement"

        resp = advance()
        assert resp.status == "picked_placement"

        resp = advance()
        assert resp.status == "aligned_placement"

        resp = advance()
        assert resp.status == "placed_placement"

        resp = advance()
        assert resp.status == "completed_placement"

    resp = advance()
    assert resp.status == "completed_board"
    assert resp.board == "ring-light"

    resp = advance()
    assert resp.status == "completed_flight"

    # TODO: Check placements!
    resp = get()
    assert resp.state == "completed", "flight should be completed"
    assert resp.runner_state == "paused", "runner should still be paused after flight completion"
    assert resp.current_board is None, "there should not be a current board"
    assert resp.current_placement is None, "there should not be a current placement"


def test_automated(client: rpc.LiveTestClient):
    # NOTE: The largely mirrors the steps in flight/runner_test.py, just via RPC and with the simulator.

    client.call("app.start_flight")
    client.call("flight.resume")

    def get():
        return client.call("flight.get", result_type=flight.rpc.Flight)

    Timeout(5).wait_for(
        lambda: get().state == "completed",
    )

    # Pluck all unique advance results from notifications
    notified = iter(
        unique_justseen(
            (
                (result.status, result.board, result.placement)
                for notif in client.notifications.pluck("flight", type=flight.rpc.Flight)
                if (result := notif.advance_result) is not None
            ),
        ),
    )

    assert next(notified) == ("started_flight", None, None)
    assert next(notified) == ("started_board", "ring-light", None)

    placement_names = ("D1", "R1", "U1")
    for placement_name in placement_names:
        assert next(notified) == ("started_placement", "ring-light", placement_name)
        assert next(notified) == ("fed_placement", "ring-light", placement_name)
        assert next(notified) == ("picked_placement", "ring-light", placement_name)
        assert next(notified) == ("aligned_placement", "ring-light", placement_name)
        assert next(notified) == ("placed_placement", "ring-light", placement_name)
        assert next(notified) == ("completed_placement", "ring-light", placement_name)

    assert next(notified) == ("completed_board", "ring-light", None)
    assert next(notified) == ("completed_flight", None, None)

    resp = get()
    assert resp.state == "completed", "flight should be completed"
    assert resp.runner_state == "paused", "runner should be paused after flight completion"
    assert resp.current_board is None, "there should not be a current board"
    assert resp.current_placement is None, "there should not be a current placement"

    # TODO: Check placements!


def test_automated(client: rpc.LiveTestClient):
    pass
