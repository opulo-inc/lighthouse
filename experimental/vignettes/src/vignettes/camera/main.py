# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""
Webcam control proof of concept.

Demonstrates controlling the Camera's settings (exposure, brightness, etc.) from
Python. This works while ustreamer (../video/main.py) is running, allowing
camera settings to be changed while the camera is actively shown. It further
demonstrates saving and subsequently loading camera settings from a local file,
allowing settings to be persisted between reboots or disconnections.

This is accomplished using the [v4l2] API via [v4l2py].

[v4l2]: https://docs.kernel.org/userspace-api/media/v4l/control.html
[v4l2py]: https://github.com/tiagocoutinho/v4l2py
"""

import importlib.resources

import v4l2py
import v4l2py.device
from aiohttp import web

from .webcam_controls import WebcamControls

FILES = importlib.resources.files()

# Since this is a proof of concept, it holds the camera open the whole time.
# There can be some weirdness with opening the camera for each request if they
# come in too quickly, and it's not worth it to set up proper resource sharing
# for a proof of concept.
cam = WebcamControls()
cam.open()


async def handle_index_html(request):
    return web.FileResponse(str(FILES / "static/index.html"))


async def handle_index_js(request):
    return web.FileResponse(str(FILES / "static/index.js"))


async def handle_get_controls(request):
    controls = []

    cam.refresh()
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
            ctrl_data.update(
                {
                    "type": "number",
                    "min": ctrl.minimum,
                    "max": ctrl.maximum,
                    "step": ctrl.step,
                }
            )

        if isinstance(ctrl, v4l2py.device.BooleanControl):
            ctrl_data.update({"type": "bool"})

        if isinstance(ctrl, v4l2py.device.MenuControl):
            ctrl_data.update({"type": "menu", "options": ctrl.data})

        controls.append(ctrl_data)

    return web.json_response(controls)


async def handle_post_controls(request):
    config = await request.json()

    cam.apply(config)
    cam.save()

    return await handle_get_controls(request)


def main(*args):
    cam.reset()
    cam.load()

    app = web.Application()
    app.add_routes([web.get("/", handle_index_html)])
    app.add_routes([web.get("/index.js", handle_index_js)])
    app.add_routes([web.get("/controls", handle_get_controls)])
    app.add_routes([web.post("/controls", handle_post_controls)])
    web.run_app(app, port=8090)


if __name__ == "__main__":
    main()
