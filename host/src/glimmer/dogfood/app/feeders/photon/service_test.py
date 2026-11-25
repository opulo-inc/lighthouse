# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from glimmer import photonio
from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.result import is_err, is_ok
from glimmer.dogfood.app import job

from .service import ConfigUpdates, IPhotonIO, PhotonFeeder, Service


@pytest.fixture
def photon_stub() -> IPhotonIO:
    stub = pstub.create(IPhotonIO)
    return stub


@pytest.fixture
def service(
    photon_stub: IPhotonIO,
    job_service: job.Service,
) -> Service:
    return Service(io=photon_stub, job=job_service)


def test_basic_ops(service: Service):
    assert service.get("feeder1") is None

    feeders = service.list()
    assert len(feeders) == 0

    f1 = PhotonFeeder(name="feeder1")

    service.add(f1)

    assert service.get("feeder1") is f1

    feeders = service.list()
    assert len(feeders) == 1

    service.remove("feeder1")
    assert service.get("feeder1") is None
    feeders = service.list()
    assert len(feeders) == 0


def test_initial_state(service: Service):
    f1 = PhotonFeeder(name="feeder1")
    service.add(f1)

    assert f1.part is None
    assert f1.resolved_part is None
    assert f1.position is None
    assert f1.is_enabled is True
    assert f1.validation_errors is not None, (
        "should have run validate on add and should now have a populated config error"
    )
    assert f1.is_confirmed is False
    assert f1.is_exhausted is False
    assert f1.last_feed_result is None
    assert f1.is_ready is False

    assert f1.address is None
    assert f1.feed_distance_mm == 0
    assert f1.is_present is False
    assert f1.presence_result is None


def test_setup_config(service: Service, photon_stub: IPhotonIO):
    f1 = PhotonFeeder(name="feeder1")
    service.add(f1)

    # Initial validation should have run on add and all required fields should be invalid
    assert not f1.is_configured
    errs = f1.validation_errors
    assert errs is not None, "should have initial validation errors"
    assert "position" in errs
    assert "part" in errs
    assert "address" in errs
    assert "feed_distance_mm" in errs
    assert "presence" in errs

    # Set position
    service.set_config(f1.name, ConfigUpdates(position=Vec3(1, 2, 3)))

    assert f1.position == Vec3(1, 2, 3)
    assert f1.validation_errors is not None, "should still have validation errors"
    assert "position" not in f1.validation_errors, "position should no longer be in validation errors"

    # Set feed distance
    service.set_config(f1.name, ConfigUpdates(feed_distance_mm=50))

    assert f1.feed_distance_mm == 50
    assert f1.validation_errors is not None, "should still have validation errors"
    assert "feed_distance_mm" not in f1.validation_errors, "feed_distance_mm should no longer be in validation errors"

    # Set part to non-existent part
    service.set_config(f1.name, ConfigUpdates(part="NON_EXISTENT_PART"))

    assert f1.resolved_part is None
    assert f1.validation_errors is not None, "should still have validation errors"
    assert "part" in f1.validation_errors, "part should still be in validation errors"

    # Set to valid part
    service.set_config(f1.name, ConfigUpdates(part="WS2812B"))

    assert f1.part == "WS2812B"
    assert f1.resolved_part is not None
    assert f1.validation_errors is not None, "should still have validation errors"
    assert "part" not in f1.validation_errors, "part should no longer be in validation errors"
    assert not f1.is_configured, "should still not be completely configured"

    # Set address
    service.set_config(f1.name, ConfigUpdates(address=1))

    assert f1.address == 1

    # All that is left is presence
    pstub.method(photon_stub.initialize).side_effect = None
    assert is_ok(service.check_presence(f1.name))

    assert f1.validation_errors is None
    assert f1.is_configured, "should now be completely configured"


def test_check_presence(service: Service, photon_stub: IPhotonIO):
    f1 = PhotonFeeder(name="feeder1")
    service.add(f1)

    # Initially, presence should not be checked
    assert f1.is_present is False
    assert f1.presence_result is None

    # Start checking presence with invalid address
    result = service.check_presence(f1.name)

    assert is_err(result)
    assert f1.presence_result is not None
    assert "address" in str(f1.presence_result)
    assert f1.is_present is False

    # Set valid address, but have io return an error
    pstub.method(photon_stub.initialize).side_effect = photonio.PhotonError(summary="stub error")
    service.set_config(f1.name, ConfigUpdates(address=1))
    result = service.check_presence(f1.name)

    assert is_err(result)
    assert is_err(f1.presence_result)
    assert "stub error" in str(f1.presence_result)
    assert f1.is_present is False

    # Set io to succeed, try again
    pstub.method(photon_stub.initialize).side_effect = None
    result = service.check_presence(f1.name)

    assert is_ok(result)
    assert is_ok(f1.presence_result)
    assert f1.is_present is True
