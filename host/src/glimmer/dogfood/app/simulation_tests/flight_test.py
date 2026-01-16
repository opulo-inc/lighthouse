# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from glimmer.dogfood.app import App, flight
from glimmer.dogfood.common import rpc
from glimmer.pnp import PickAndPlace
from glimmer.simulator import Simulator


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


def test_step_by_step(client: rpc.LiveTestClient, pnp: PickAndPlace, simulator: Simulator, app: App):
    client.call("app.start_flight")

    resp = client.call("flight.get", result_type=flight.rpc.Flight)

    assert resp.runner_state == "paused", "flight should be paused at start"
    assert resp.state == "not_started", "flight should be not started"
    assert resp.current_board is None, "there should not be a current board yet"
    assert resp.current_placement is None, "there should not be a current placement yet"

    # NOTE: This largely mirrors the steps in flight/service_test.py, just via RPC and with the simulator.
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
