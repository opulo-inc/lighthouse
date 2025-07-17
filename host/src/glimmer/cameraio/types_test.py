# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import pydantic
import pytest

from glimmer.cameraio.v4l2.controls import create_example_controls

from .types import CameraConfig, CameraSettings, CameraState, CameraTransforms


def test_camera_transforms():
    tx = CameraTransforms()

    assert tx.is_default
    assert tx.matrix == [1, 0, 0, 1, 0, 0]

    tx = CameraTransforms(flip_horizontal=True)

    assert not tx.is_default
    assert tx.matrix == [-1, 0, 0, 1, 0, 0]


def test_camera_config_empty():
    cfg = CameraConfig()
    assert cfg.type == "null"
    assert cfg.summary == "null://"


def test_camera_config_external():
    with pytest.raises(pydantic.ValidationError, match="url"):
        CameraConfig(type="external")

    cfg = CameraConfig(type="external", url="http://example.com")
    assert cfg.summary == "http://example.com"


def test_camera_config_virtual():
    with pytest.raises(pydantic.ValidationError, match="port"):
        CameraConfig(type="virtual")

    cfg = CameraConfig(type="virtual", port=4242)
    assert cfg.summary == "virtual://:4242"


def test_camera_config_ustreamer():
    with pytest.raises(pydantic.ValidationError, match="ustreamer camera must have a port"):
        CameraConfig(type="ustreamer")

    cfg = CameraConfig(type="ustreamer", device="/dev/video0", port=4242)
    assert cfg.summary == "ustreamer:///dev/video0:4242"


def test_camera_settings_empty():
    settings = CameraSettings()
    assert settings.config.summary == "null://"
    assert settings.transforms.is_default
    assert settings.controls is not None


def test_camera_settings_from_camera_state_defaults():
    state = CameraState()
    settings = CameraSettings.from_camera_state(state)

    assert settings.config.summary == "null://"
    assert settings.transforms.is_default
    assert settings.controls.model_fields_set == set()

    assert settings.config is not state.config, "should be equal, but not the same instance"
    assert settings.transforms is not state.transforms, "should be equal, but not the same instance"


def test_camera_settings_from_camera_state_config_and_transforms():
    state = CameraState(
        config=CameraConfig(type="virtual", port=4242),
        transforms=CameraTransforms(flip_vertical=True),
    )

    settings = CameraSettings.from_camera_state(state)
    assert settings.config.summary == "virtual://:4242"
    assert settings.transforms.flip_vertical
    assert settings.controls.model_fields_set == set()


def test_camera_settings_from_camera_state_with_controls():
    state = CameraState(
        config=CameraConfig(type="virtual", port=4242),
        transforms=CameraTransforms(flip_vertical=True),
        supports_controls=True,
        controls=create_example_controls(),
    )

    settings = CameraSettings.from_camera_state(state)
    assert settings.config.summary == "virtual://:4242"
    assert settings.transforms.flip_vertical
    assert settings.controls.model_fields_set != set()
    assert settings.controls.exposure_time == 78
