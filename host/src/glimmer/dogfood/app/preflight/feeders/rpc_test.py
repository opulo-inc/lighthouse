# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.common import protocol_stub as pstub
from glimmer.dogfood.app import feeders
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.app.feeders.photon import IPhotonIO
from glimmer.dogfood.app.flows import setup_photon_feeder, setup_strip_feeder
from glimmer.dogfood.common import rpc

from .rpc import Controller, Flow
from .service import Service


@pytest.fixture
def setup_photon_feeder_service(
    photonio_stub: IPhotonIO,
    feeders_service: feeders.Service,
) -> setup_photon_feeder.Service:
    pstub.method(photonio_stub.initialize).return_value = None

    machine_stub = setup_photon_feeder.create_machine_stub()
    return setup_photon_feeder.Service(
        machine=machine_stub,
        photon=feeders_service.photon,
    )


@pytest.fixture
def setup_strip_feeder_service(
    feeders_service: feeders.Service,
    settings_service,
) -> setup_strip_feeder.Service:
    machine_stub = setup_strip_feeder.create_machine_stub()
    return setup_strip_feeder.Service(
        strip=feeders_service.strip,
        settings=settings_service,
        machine=machine_stub,
    )


@pytest.fixture
def service(
    feeders_service: feeders.Service,
    setup_photon_feeder_service: setup_photon_feeder.Service,
    setup_strip_feeder_service: setup_strip_feeder.Service,
) -> Service:

    svc = Service(
        feeders=feeders_service,
        setup_photon_feeder=setup_photon_feeder_service,
        setup_strip_feeder=setup_strip_feeder_service,
    )
    svc.reset()

    return svc


@pytest_asyncio.fixture
async def client(service: Service) -> AsyncGenerator[rpc.TestClient]:
    rpcsvc = rpc.ServiceStub()

    rpcsvc.register(Controller(rpcsvc=rpcsvc, svc=service))

    async with rpc.create_test_client(rpcsvc) as client:
        service.reset()
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    flow = await client.call("preflight.feeders.get", result_type=Flow)

    assert isinstance(flow, Flow)
    assert flow.state == "initial"
    assert flow.current_feeder is None


@pytest.mark.asyncio
async def test_check_photon_feeder_flow(
    client: rpc.TestClient,
    generated_output: GeneratedOutputFixture,
    setup_photon_feeder_service: setup_photon_feeder.Service,
):
    flow = await client.call("preflight.feeders.start", result_type=Flow)

    assert flow.state == "overview"
    generated_output.save_numbered(flow.state, flow)

    flow = await client.call(
        "preflight.feeders.start_checking_feeder",
        params=dict(feeder_name="photon:1"),
        result_type=Flow,
    )

    assert flow.state == "checking_feeder"
    assert flow.current_feeder == "photon:1"
    generated_output.save_numbered(flow.state, flow)

    # Check that it started the photon feeder setup flow
    feeder_flow = setup_photon_feeder_service.get()
    assert feeder_flow is not None
    assert feeder_flow.state == "set_address"
    assert feeder_flow.feeder_name == "photon:1"

    # Complete the photon feeder setup flow
    setup_photon_feeder_service.confirm_address()
    setup_photon_feeder_service.confirm_config()
    setup_photon_feeder_service.confirm()

    # Check that the flow is back in overview state
    flow = await client.call("preflight.feeders.get", result_type=Flow)
    assert flow.state == "overview"
    assert flow.current_feeder is None
    generated_output.save_numbered(flow.state, flow)

    # Confirm
    flow = await client.call("preflight.feeders.confirm", result_type=Flow)

    assert flow.state == "done", "check should be done after confirmation"
    assert flow.outcome == "completed"
    generated_output.save_numbered(flow.state, flow)
