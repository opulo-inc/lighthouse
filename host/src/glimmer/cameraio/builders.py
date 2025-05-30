# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.cameraio.camera import Camera
from glimmer.cameraio.external_streamer import ExternalStreamer
from glimmer.cameraio.http_snapshotter import HTTPSnapshotter
from glimmer.cameraio.types import CameraConfig, CameraSettings
from glimmer.cameraio.ustreamer_streamer import UstreamerStreamer
from glimmer.cameraio.v4l2_controller import V4L2Controller
from glimmer.cameraio.virtual_streamer import VirtualStreamer
from glimmer.common.pydantic_ext import model_diff

"""Builders are used to create instances of `Camera` based on settings or specific use cases, utilizing the concrete
implementations for snapshotting, streaming, and controls."""


def create_camera_from_settings(name: str, settings: CameraSettings):
    camera = create_camera_from_config(name, settings.config)
    apply_transforms_and_controls_to_camera(camera, settings, force_all_controls=True)
    return camera


def create_camera_from_config(name: str, config: CameraConfig | None = None):
    if config is None:
        config = CameraConfig()

    match config.type:
        case "ustreamer":
            return create_ustreamer_and_v4l2_camera(name, config)
        case "virtual":
            return create_virtual_camera(name, config)
        case "external":
            return create_external_camera(name, config)
        case "null":
            return create_null_camera(name, config)


def create_ustreamer_and_v4l2_camera(name: str, config: CameraConfig):
    streamer = UstreamerStreamer(name, config)
    snapshotter = HTTPSnapshotter(streamer.snapshot_url())
    controller = V4L2Controller(name, config)
    return Camera(name, config=config, streamer=streamer, snapshotter=snapshotter, controller=controller)


def create_virtual_camera(name: str, config: CameraConfig):
    streamer = VirtualStreamer(name, config)
    snapshotter = HTTPSnapshotter(streamer.snapshot_url())
    controller = None
    return Camera(name, config=config, streamer=streamer, snapshotter=snapshotter, controller=controller)


def create_external_camera(name: str, config: CameraConfig):
    assert config.url is not None, "url required for external camera"

    streamer = ExternalStreamer(name, config.url)
    snapshotter = HTTPSnapshotter(streamer.snapshot_url())
    controller = None
    return Camera(name, config=config, streamer=streamer, snapshotter=snapshotter, controller=controller)


def create_null_camera(name: str, config: CameraConfig | None = None):
    if config is None:
        config = CameraConfig()
    return Camera(name, config=config)


def apply_settings_or_replace_camera(camera: Camera, settings: CameraSettings) -> tuple[Camera, bool]:
    diff = model_diff(camera.state().config, settings.config)

    if diff:
        return replace_camera(camera, settings), True

    apply_transforms_and_controls_to_camera(camera, settings, force_all_controls=True)

    return camera, False


def apply_transforms_and_controls_to_camera(
    camera: Camera, settings: CameraSettings, *, force_all_controls: bool = False
):
    camera.set_transforms(settings.transforms)
    if camera.supports_controls():
        camera.set_controls(settings.controls, force_all=force_all_controls)


def replace_camera(camera: Camera, settings: CameraSettings) -> Camera:
    if camera.is_streaming():
        camera.stop_streaming()

    if settings.config.type == "null":
        return create_null_camera(camera.name)

    camera = create_camera_from_settings(camera.name, settings)
    return camera
