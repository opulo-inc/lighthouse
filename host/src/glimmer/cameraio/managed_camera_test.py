# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.cameraio.camera import Camera

from .managed_camera import ManagedCamera
from .types import CameraSettings


def test_initial_state():
    mgr = ManagedCamera(name="test", port=0)

    # Check that the initial task doesn't try to connect automatically. It should wait until signaled.
    assert isinstance(mgr.camera, Camera)
    assert not mgr.supports_streaming()
    assert not mgr.state().supports_streaming
    assert not mgr.supports_controls()
    assert not mgr.state().supports_controls


def test_set_settings_empty():
    mgr = ManagedCamera(name="test", port=0)

    camera = mgr.camera
    mgr.set_settings(CameraSettings())
    assert mgr.camera is camera, "should not change the instance since the config is the same"
    assert not mgr.supports_streaming()
    assert not mgr.supports_controls()
