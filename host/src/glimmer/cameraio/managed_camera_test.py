# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.cameraio.camera import Camera
from glimmer.cameraio.virtual_streamer import VirtualStreamer
from glimmer.common.threading.promise import CancelledError

from .managed_camera import ManagedCamera
from .types import CameraConfig, CameraSettings, CameraTransforms


def test_initial_state():
    mgr = ManagedCamera(name="test")

    # Check that the initial task doesn't try to connect automatically. It should wait until signaled.
    assert isinstance(mgr.camera, Camera)
    assert not mgr.supports_streaming()
    assert not mgr.state().supports_streaming
    assert not mgr.supports_controls()
    assert not mgr.state().supports_controls


def test_set_settings_empty():
    mgr = ManagedCamera(name="test")

    camera = mgr.camera
    mgr.set_settings(CameraSettings())
    assert mgr.camera is camera, "should not change the instance since the config is the same"
    assert not mgr.supports_streaming()
    assert not mgr.supports_controls()


def test_set_settings_virtual():
    mgr = ManagedCamera(name="test")
    mgr.set_settings(CameraSettings(config=CameraConfig(type="virtual", port=11231)))

    assert mgr.supports_streaming()
    assert not mgr.supports_controls()
    assert isinstance(mgr.camera._streamer, VirtualStreamer)  # pyright: ignore[reportPrivateUsage]


def test_set_settings_and_stream_virtual():
    mgr = ManagedCamera(name="test")
    mgr.set_settings(CameraSettings(config=CameraConfig(type="virtual", port=11231)))

    mgr.start_streaming()

    assert mgr.is_streaming()
    assert mgr.state().is_streaming
    assert mgr.state().stream_url == "http://0.0.0.0:11231/stream"

    mgr.stop_streaming()

    assert not mgr.is_streaming()
    assert not mgr.state().is_streaming
    assert isinstance(mgr.state().stream_error, CancelledError)


def test_set_settings_and_stream_restart_virtual():
    mgr = ManagedCamera(name="test")
    mgr.set_settings(CameraSettings(config=CameraConfig(type="virtual", port=11231)))

    first_camera = mgr.camera
    mgr.start_streaming()
    assert mgr.is_streaming()

    mgr.set_settings(CameraSettings(config=CameraConfig(type="virtual", port=11232)))

    second_camera = mgr.camera

    assert second_camera is not first_camera, "should have re-created the camera"
    assert not first_camera.is_streaming(), "first camera should not be streaming anymore"
    assert mgr.is_streaming(), "should restart streaming if the previous camera was streaming"

    mgr.stop_streaming()


def test_set_settings_no_restart():
    mgr = ManagedCamera(name="test")
    config = CameraConfig(type="virtual", port=11231)

    mgr.set_settings(CameraSettings(config=config))
    first_camera = mgr.camera

    mgr.set_settings(CameraSettings(config=config, transforms=CameraTransforms(flip_vertical=True)))
    second_camera = mgr.camera

    assert first_camera is second_camera, "should not have re-created the camera"
    assert mgr.state().transforms.flip_vertical, "should have updated the transforms"
