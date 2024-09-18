# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from .camera_manager import CameraManager
from .camera_settings import CameraSettings, CameraTypes, create_camera_from_settings
from .http_camera import HTTPCamera, HTTPCameraDeviceSettings
from .null_camera import NullCamera, NullCameraDeviceSettings
from .types import BaseDeviceSettings, CameraControlsSettings, CameraError, CameraState, ICamera, SnapshotError
from .ustreamer_camera import UStreamerCamera, UStreamerCameraDeviceSettings
from .virtual_camera import VirtualCamera, VirtualCameraDeviceSettings

__all__ = [
    "HTTPCamera",
    "HTTPCameraDeviceSettings",
    "NullCamera",
    "NullCameraDeviceSettings",
    "UStreamerCamera",
    "UStreamerCameraDeviceSettings",
    "VirtualCamera",
    "VirtualCameraDeviceSettings",
    "CameraSettings",
    "CameraTypes",
    "create_camera_from_settings",
    "CameraManager",
    "BaseDeviceSettings",
    "CameraControlsSettings",
    "CameraError",
    "CameraState",
    "ICamera",
    "SnapshotError",
]
