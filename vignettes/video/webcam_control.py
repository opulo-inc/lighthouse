# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Webcam control proof of concept.

Demonstrates controlling the Camera's settings (exposure, brightness, etc.) from
Python. This works while ustreamer (webcam_stream.py) is running, allowing
camera settings to be changed while the camera is actively shown. It further
demonstrates saving and subsequently loading camera settings from a local file,
allowing settings to be persisted between reboots or disconnections.

This is accomplished using the [v4l2] API via [v4l2py].

[v4l2]: https://docs.kernel.org/userspace-api/media/v4l/control.html
[v4l2py]: https://github.com/tiagocoutinho/v4l2py
"""

import json
from pathlib import Path

from aiohttp import web
import v4l2py
import v4l2py.device

cam = v4l2py.Device.from_id(1)

# Since this is a proof of concept, it holds the camera open the whole time.
# There can be some weirdness with opening the camera for each request if they
# come in too quickly, and it's not worth it to set up proper resource sharing
# for a proof of concept.
cam.open()


def reset_controls(cam: v4l2py.Device):
    # Reset all controls three times, as some menu controls will prevent
    # other controls from being written. Running through three times makes sure
    # we more or less get everything.
    assert cam.controls is not None

    print("Resetting controls...")

    for _ in range(3):
        refresh_controls(cam)
        try:
            cam.controls.set_to_default()
        except PermissionError:
            refresh_controls(cam)
            pass

    print("Controls reset")


def refresh_controls(cam: v4l2py.Device):
    # Small hack to work around v4l2py.Device not noticing when changing one
    # control effects another, such as changing to manual exposure allowing
    # exposure time to be written.
    cam._init()


def save_controls(cam: v4l2py.Device, dest: Path = Path("./camera-settings.json")):
    refresh_controls(cam)
    assert cam.controls is not None

    controls = {
        ctrl.config_name: ctrl.value
        for ctrl
        in cam.controls.values()}

    with dest.open("w") as fh:
        json.dump(controls, fh, indent=2)

    print(f"Controls saved to {dest}")


def apply_controls(cam: v4l2py.Device, config: dict[str, int]):
    assert cam.controls is not None

    for key, value in config.items():
        # Refresh the controls each iteration, as changing a control's value
        # can enable or disable another.
        refresh_controls(cam)

        control = cam.controls[key]

        if not control:
            print(f"Unknown control {key}")
            continue

        value = int(value)

        if control.value == value:
            continue

        try:
            control.value = int(value)
            print(f"Set {control.config_name} = {control.value}")

        except AttributeError as exc:
            print(f"Couldn't set {control.config_name}: {exc}")
            pass

def load_controls(cam: v4l2py.Device, src: Path = Path("./camera-settings.json")):
    print(f"Loading controls from {src}...")

    if not src.exists():
        print("File not found, continuing.")
        return

    with src.open("r") as fh:
        config = json.load(fh)

    apply_controls(cam, config)

    print(f"Controls loaded")


async def handle_index_html(request):
    return web.FileResponse(Path("webcam_control_static/index.html"))


async def handle_index_js(request):
    return web.FileResponse(Path("webcam_control_static/index.js"))


async def handle_get_controls(request):
    controls = []

    refresh_controls(cam)
    assert cam.controls is not None

    for ctrl in cam.controls.values():
        ctrl_data = {
            "name": ctrl.config_name,
            "description": ctrl.name,
            "writeable": ctrl.is_writeable,
            "value": ctrl.value,
            "default": ctrl.default,
            "type": "unknown",
        }

        if isinstance(ctrl, v4l2py.device.BaseNumericControl):
            ctrl_data.update({
                "type": "number",
                "min": ctrl.minimum,
                "max": ctrl.maximum,
                "step": ctrl.step,
            })

        if isinstance(ctrl, v4l2py.device.BooleanControl):
            ctrl_data.update({"type": "bool"})

        if isinstance(ctrl, v4l2py.device.MenuControl):
            ctrl_data.update({"type": "menu", "options": ctrl.data})

        controls.append(ctrl_data)


    return web.json_response(controls)


async def handle_post_controls(request):
    config = await request.json()

    apply_controls(cam, config)
    save_controls(cam)

    return await handle_get_controls(request)


def main(*args):
    reset_controls(cam)
    load_controls(cam)

    app = web.Application()
    app.add_routes([web.get('/', handle_index_html)])
    app.add_routes([web.get('/index.js', handle_index_js)])
    app.add_routes([web.get('/controls', handle_get_controls)])
    app.add_routes([web.post('/controls', handle_post_controls)])
    web.run_app(app, port=8081)

if __name__ == "__main__":
    main()
