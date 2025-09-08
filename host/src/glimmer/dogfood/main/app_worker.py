# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from glimmer.cameraio import ICameraIO
from glimmer.common import logging
from glimmer.common.canvas2d import IImageBitmap, SupportsToImage
from glimmer.common.fura import IWorkerContext
from glimmer.common.jsonrpc.method import Method
from glimmer.common.unstructure_converter import ConvertFn, UnstructureConverter
from glimmer.dogfood.app.main_activity import MainActivity
from glimmer.dogfood.app.providers import AppProvider
from glimmer.dogfood.app.settings import Settings
from glimmer.dogfood.framework import Application
from glimmer.machineio import LumenMachineIO
from glimmer.pnp.pnp import PickAndPlace


def setup(worker: IWorkerContext, settings: Settings, cameraio: ICameraIO):
    # TODO: Currently the dogfood app and all of the machineio bits run together in the same worker/thread.
    machineio = LumenMachineIO(settings=settings.machineio)
    pnp = PickAndPlace(
        motion=machineio.motion(),
        cameraio=cameraio,
        settings=settings.pnp,
    )

    app = Application()

    def startup():
        machineio.startup()
        app.navigator.push(
            lambda: MainActivity(
                provider=AppProvider(
                    pnp=pnp,
                    cameraio=cameraio,
                    machineio=machineio,
                    settings=settings,
                )
            )
        )
        app.step()

    def shutdown():
        machineio.shutdown()

    worker.call_soon(startup)
    worker.listen("on_stop", shutdown)

    def run_action(activity: str, action: str, args: Sequence[Any], kwargs: Mapping[str, Any]) -> Any:
        # HACK: This is perhaps the worst way of doing this, but it works for now.
        # We're plucking the action definition from the app
        definition = app.action_definition(activity, action)
        # Then binding the function (Activity.action) it to an empty object to get a `MethodType` from it (activity.action)
        action_method = definition.function.__get__(object())
        # & that's so that `Method` can generate a proper type converter without dying from the `self` argument
        method = Method.create(action_method)
        # Then we use the type convert to validate and bind the args
        bound = method.bind(args if args else kwargs)
        # Then use the application's own functionality to run the action with the validated args.
        result = app.dispatch_action(activity, action, *bound.args, **bound.kwargs)

        app.step()
        return result

    unstructure_converter = UnstructureConverter.create_default()

    image_publisher = ImagePublisher(cameraio=cameraio)
    unstructure_converter.register_hook(image_publisher)

    def get_app_state():
        return unstructure_converter.convert(app.state)

    worker.register_command("app.run_action", run_action)
    worker.register_command("app.state", lambda: get_app_state())

    app.add_listener(lambda: worker.fire_event("app.changed", get_app_state()))


@dataclass(slots=True, kw_only=True)
class ImagePublisher:
    cameraio: ICameraIO

    _last_image: IImageBitmap | SupportsToImage | None = field(init=False, default=None)

    def __call__(self, image: IImageBitmap | SupportsToImage, convert: ConvertFn):
        last_image = self._last_image

        ss_url = self.cameraio.get_vision_snapshot_url()

        if image is last_image:
            logging.debug("skipping duplicate image", image=image)
            return ss_url

        last_image = image

        logging.info(f"publishing image {image!r} to cameraio at {ss_url}")

        match image:
            case IImageBitmap():
                pass
            case SupportsToImage():
                image = image.to_image()

        self.cameraio.set_vision_snapshot(image)
        return ss_url
