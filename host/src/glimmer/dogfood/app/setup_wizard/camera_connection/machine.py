# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.cameraio import CameraError
from glimmer.common import protocol_stub as pstub
from glimmer.common.result import Err

from .model import ConnectionStatus


class IMachine(Protocol):
    def top_camera_status(self) -> ConnectionStatus: ...
    def bottom_camera_status(self) -> ConnectionStatus: ...
    def connect_top_camera(self, device: str | None) -> ConnectionStatus: ...
    def connect_bottom_camera(self, device: str | None) -> ConnectionStatus: ...


def create_machine_stub() -> IMachine:
    stub = pstub.create(IMachine)
    pstub.method(stub.top_camera_status).return_value = Err(CameraError("stub top connection failed"))
    pstub.method(stub.bottom_camera_status).return_value = Err(CameraError("stub bottom connection failed"))
    pstub.method(stub.connect_top_camera).return_value = Err(CameraError("stub top connection failed"))
    pstub.method(stub.connect_bottom_camera).return_value = Err(CameraError("stub bottom connection failed"))
    return stub
