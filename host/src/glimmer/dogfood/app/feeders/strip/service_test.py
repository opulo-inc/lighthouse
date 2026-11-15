# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.result import is_err, is_ok
from glimmer.dogfood.app import job

from .service import ConfigUpdates, Service, StripFeeder


@pytest.fixture
def service(
    job_service: job.Service,
) -> Service:
    return Service(job=job_service)


def test_initial_state(service: Service):
    f1 = StripFeeder(
        name="feeder1",
        count=0,
        total=10,
    )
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

    assert f1.step_distance is None
    assert f1.count == 0
    assert f1.total == 10


def test_setup_config(service: Service):
    f1 = StripFeeder(
        name="feeder1",
    )
    service.add(f1)

    # Initial validation should have run on add and all required fields should be invalid
    assert not f1.is_configured
    errs = f1.validation_errors
    assert errs is not None, "should have initial validation errors"
    assert "position" in errs
    assert "part" in errs
    assert "step_distance" in errs
    assert "total" in errs

    # Set position
    service.set_config(f1.name, ConfigUpdates(position=Vec3(1, 2, 3)))

    assert f1.position == Vec3(1, 2, 3)
    assert f1.validation_errors is not None, "should still have validation errors"
    assert "position" not in f1.validation_errors, "position should no longer be in validation errors"

    # Set step distance and total
    service.set_config(f1.name, ConfigUpdates(step_distance=Vec2(0, -4), total=50))

    assert f1.step_distance == (0, -4)
    assert f1.validation_errors is not None, "should still have validation errors"
    assert "step_distance" not in f1.validation_errors, "step_distance should no longer be in validation errors"
    assert "total" not in f1.validation_errors, "total should no longer be in validation errors"

    # Set part to non-existent part
    service.set_config(f1.name, ConfigUpdates(part="NON_EXISTENT_PART"))

    assert f1.resolved_part is None
    assert f1.validation_errors is not None, "should still have validation errors"
    assert "part" in f1.validation_errors, "part should still be in validation errors"

    # Set to valid part
    service.set_config(f1.name, ConfigUpdates(part="WS2812B"))

    assert f1.part == "WS2812B"
    assert f1.resolved_part is not None

    # Should now be done!
    assert f1.validation_errors is None
    assert f1.is_configured, "should now be completely configured"


def test_feed(service: Service):
    f1 = StripFeeder(
        name="feeder1",
        position=Vec3(100, 200, 30),
        step_distance=Vec2(4, 6),
        total=10,
        count=8,
        part="WS2812B",
    )

    service.add(f1)

    assert f1.is_configured, "should be fully configured"

    service.confirm(f1.name)
    assert f1.is_ready, "should be ready to use"

    # Feed once
    result = service.feed(f1.name)

    assert is_ok(result)

    assert result.value.pick_position == (100 + 4 * 8, 200 + 6 * 8, 30)

    assert f1.count == 9, "count should have incremented by 1"
    assert f1.is_exhausted is False, "feeder should not be exhausted yet"

    # Feed again, should exhaust the feeder
    result = service.feed(f1.name)
    assert is_ok(result)
    assert f1.count == 10, "count should have incremented by 1"
    assert f1.is_exhausted is True, "feeder should now be exhausted"
    assert f1.is_ready is False, "should no longer be ready due to exhaustion"

    # Try to feed after exhaustion
    result = service.feed(f1.name)
    assert is_err(result), "should not be able to feed after exhaustion"
    assert f1.count == 10, "count should remain the same"
    assert f1.is_exhausted is True, "feeder should still be exhausted"

    # Clear count, try again
    service.set_config(f1.name, ConfigUpdates(count=0))
    service.confirm(f1.name)

    assert f1.is_exhausted is False, "should no longer be exhausted"
    assert f1.is_ready is True, "should be ready again"

    assert is_ok(service.feed(f1.name))


def test_tray_mode(service: Service):
    f1 = StripFeeder(
        name="feeder1",
        position=Vec3(100, 100, 10),
        mode="tray",
        step_distance=Vec2(1, 0),
        major_step_distance=Vec2(0, 1),
        stride=5,
        total=20,
        count=0,
        part="WS2812B",
    )

    service.add(f1)

    assert f1.is_configured, "should be fully configured"

    service.confirm(f1.name)
    assert f1.is_ready, "should be ready to use"

    # First feed
    result = service.feed(f1.name)
    assert is_ok(result)
    assert result.value.pick_position == (100, 100, 10), "should match the feeder's position"
    assert f1.count == 1

    # Second feed should move along `step_distance`, but not `major_step_distance`
    result = service.feed(f1.name)
    assert is_ok(result)
    assert result.value.pick_position == (101, 100, 10), "should have moved along `step_distance`"

    # Feed up until stride and check that it hasn't *yet* moved by the `major_step_distance`
    for _ in range(3):
        result = service.feed(f1.name)
        assert is_ok(result)
    assert f1.count == 5
    assert result.value.pick_position == (104, 100, 10), "should not have moved by `major_step_distance` yet"

    # Feed one more time to trigger the `major_step_distance`
    result = service.feed(f1.name)
    assert is_ok(result)
    assert f1.count == 6
    assert result.value.pick_position == (100, 101, 10), (
        "should have moved by `major_step_distance` and reset minor axis"
    )
