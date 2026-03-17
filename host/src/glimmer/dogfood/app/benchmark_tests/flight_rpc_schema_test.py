# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

import glimmer.common.schema as schemapkg
import glimmer.dogfood.app.flight as flightpkg
from glimmer.dogfood.common import datastore

from . import data_generator


@pytest.fixture
def autopilot() -> flightpkg.Autopilot:
    job = data_generator.create_job()
    flight = data_generator.create_flight(job)

    store = datastore.Memory()
    with store.writer(silent=True) as s:
        s.save(job)
        s.save(flight)

    service = flightpkg.Service(
        store=store,
        machine=None,  # type: ignore[assignment], we're not actually using machine.
    )
    autopilot = flightpkg.Autopilot(flight=service)

    return autopilot


ITERATIONS = 50


@pytest.mark.parametrize("cache_size", [0, 500, 10000])
def test_create_schema(cache_size: int, autopilot: flightpkg.Autopilot, record_property, profile):
    # This is a stress test to check the performance of schema creation without serialization
    schemapkg.enable_cache(cache_size)

    for _ in range(ITERATIONS):
        flightpkg.rpc.Flight.from_autopilot(autopilot)

    record_property("Iterations", ITERATIONS)
    record_property("Cache stats", schemapkg.cache_statistics())


@pytest.mark.parametrize("cache_size", [0, 500, 10000])
def test_serialize_schema(cache_size: int, autopilot: flightpkg.Autopilot, record_property, profile):
    # This is a stress test to check the performance of schema creation and serialization.
    schemapkg.enable_cache(cache_size)

    byte_size = 0

    for _ in range(ITERATIONS):
        result = flightpkg.rpc.Flight.from_autopilot(autopilot).model_dump_json()
        byte_size = len(result)

    record_property("Iterations", ITERATIONS)
    record_property("JSON size", f"{byte_size:,} bytes")
    record_property("Cache stats", schemapkg.cache_statistics())
