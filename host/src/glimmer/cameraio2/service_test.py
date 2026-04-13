# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

import pytest

from glimmer.common import canvas2d
from glimmer.common.result import Ok, is_err_type, is_ok, unwrap
from glimmer.dogfood.common import datastore

from .driver import BaseDriver
from .model import Camera
from .model.errors import ControlsNotSupportedError
from .service import Service


@pytest.fixture
def store() -> datastore.Memory:
    store = datastore.Memory()
    with store.writer(silent=True) as s:
        s.save(Camera(name="test"))

    return store


@pytest.fixture
def service(store: datastore.Memory) -> Service:
    return Service(store=store)


def test_basics(service: Service):
    assert service.driver is not None
    assert service.store is not None

    camera = service.get()
    assert camera.name == "test"


def test_configure_empty_driver(service: Service):
    camera = unwrap(service.configure(BaseDriver()))
    assert camera.driver_details != ""
    assert camera.supports_streaming is False
    assert camera.supports_controls is False


@dataclass
class DriverStub(BaseDriver):
    supports_streaming_: bool = True
    is_streaming_: bool = False
    stream_url_: str = "/stream"
    supports_controls_: bool = True

    @property
    @override
    def supports_streaming(self):
        return self.supports_streaming_

    @override
    def start_stream(self):
        self.is_streaming_ = True
        return Ok(self.stream_url_)

    @override
    def stop_stream(self):
        self.is_streaming_ = False

    @property
    @override
    def supports_controls(self) -> bool:
        return self.supports_controls_


def test_configure_driver(service: Service):
    driver = DriverStub()
    camera = unwrap(service.configure(driver))

    assert camera.driver_details != ""

    assert camera.supports_streaming is True
    assert is_ok(camera.stream_status)
    assert camera.is_streaming is True
    assert camera.stream_url == "/stream"

    assert camera.supports_controls is True


def test_set_transforms(service: Service):
    service.set_transforms(canvas2d.ImageTransforms(flip_horizontal=True))

    camera = service.get()
    assert camera.transforms.flip_horizontal is True


def test_read_controls_unsupported(service: Service):
    result = service.read_controls()
    assert is_err_type(result, ControlsNotSupportedError)
