# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio

import pytest

from glimmer.common.aio.tasks import cancel_and_wait

from .camera_manager import CameraManager
from .http_camera import HTTPCamera
from .null_camera import NullCamera
from .types import CameraDriverConfig, CameraManagerState, CameraSettings


@pytest.mark.asyncio
async def test_basics():
    mgr = CameraManager(name="test")
    mgr_task = asyncio.create_task(mgr())

    assert not mgr.state().camera.connected
    assert isinstance(mgr.camera, NullCamera)
    await asyncio.sleep(0)

    # Since the camera hasn't been started, loading settings for a NullCamera should cause it to start the camera task.
    will_restart = await mgr.set_settings(CameraSettings())
    assert will_restart == "driver"

    await asyncio.sleep(0)
    assert mgr._runner.is_running()  # type: ignore
    assert isinstance(mgr.camera, NullCamera)

    # Apply new settings for a different type of camera. This should cause the camera task to be cancelled and a new one
    # to spawn.
    did_connect = asyncio.Event()

    def handle_state_change(state: CameraManagerState):
        if state.camera.connected:
            did_connect.set()

    mgr.on_state_changed(handle_state_change)

    will_restart = await mgr.set_settings(
        CameraSettings(driver=CameraDriverConfig(driver="http", url="http://localhost"))
    )
    assert will_restart == "driver"

    await did_connect.wait()
    assert isinstance(mgr.camera, HTTPCamera)

    # Applying the same settings shouldn't cause the camera to change at all.
    will_restart = await mgr.set_settings(
        CameraSettings(driver=CameraDriverConfig(driver="http", url="http://localhost"))
    )
    assert will_restart == "nothing"

    await cancel_and_wait(mgr_task)
