# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import inspect
from dataclasses import dataclass, field
from typing import Final

from glimmer.cameraio import ICameraIO
from glimmer.common import logging
from glimmer.common.canvas2d import IImageBitmap, SupportsToImage
from glimmer.common.fura import IWorkerContext
from glimmer.common.unstructure_converter import ConvertFn, UnstructureConverter
from glimmer.dogfood.app.main_activity import MainActivity
from glimmer.dogfood.app.provider import AppProvider
from glimmer.dogfood.app.settings import Settings
from glimmer.dogfood.framework import ActionDefinition, ActivityDefinition, Application, IActivity, marked_activities
from glimmer.machineio import LumenMachineIO
from glimmer.pnp.pnp import PickAndPlace

_unstructure_converter: Final[UnstructureConverter] = UnstructureConverter.create_default()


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
        app.launch(
            MainActivity(
                provider=AppProvider.create(
                    settings=settings,
                    pnp=pnp,
                    cameraio=cameraio,
                    machineio=machineio,
                )
            )
        )
        app.step_until_idle()
        worker.call_later(process_app_steps)

    def process_app_steps():
        # TODO: This is not the ideal way for this worker to operate.
        # There are two parallel work queues for this worker, one from Fura and the internal one in Application.
        # The application's queue needs to be serviced on a regular basis to process activity events and such.
        # While processing items from one queue, the other can not be serviced. This is hacky workaround for the time
        # being - we just periodically service the app queue. This blocks for a small amount of time to avoid just
        # burning CPU cycles.
        app.step_until_idle(block=True, timeout=0.1)
        worker.call_later(process_app_steps)

    def shutdown():
        machineio.shutdown()

    def get_app_state():
        return _unstructure_converter.convert(app.state)

    # Wire up image publisher to the unstructure converter.
    image_publisher = ImagePublisher(cameraio=cameraio)
    _unstructure_converter.register_hook(image_publisher.convert_image)

    # Wire up activities to worker commands.
    register_activities(worker, app)

    # Wire up application state and events.
    # TODO: Currently the only way for the client to get changes to an individual activity's state is to listen to the
    # entire application state and filter out the specific activity. It may make sense in the future to have specific
    # events for each activity's state changing.
    app.add_listener(lambda: worker.fire_event("app.changed", get_app_state()))
    worker.register_command("app.state", lambda: get_app_state())

    # Wire up worker events.
    worker.listen("on_stop", shutdown)
    worker.call_soon(startup)

    # HACK: Exposing the PNP methods here for debugging.
    worker.register_command("pnp.get_state", pnp.state)
    worker.register_command("pnp.move_xy_uncalibrated", pnp.move_xy_uncalibrated)
    worker.register_command("pnp.move_xy", pnp.move_xy)
    worker.register_command("pnp.move_nozzle_xy", pnp.move_nozzle_xy)
    worker.register_command("pnp.move_nozzle_z", pnp.move_nozzle_z)
    worker.register_command("pnp.rotate_nozzle", pnp.rotate_nozzle)
    worker.register_command("pnp.home", pnp.home)
    worker.register_command("pnp.calibrate_xy", pnp.calibrate_xy)
    worker.register_command("pnp.pick", pnp.pick_part)
    worker.register_command("pnp.place", pnp.place_part)
    worker.register_command("pnp.discard", pnp.discard_part)


def register_activities(worker: IWorkerContext, app: Application):
    for activity_class in marked_activities():
        register_activity(worker, app, activity_class)


def register_activity(worker: IWorkerContext, app: Application, activity_class: type[IActivity]):
    definition = ActivityDefinition.create(activity_class)

    for _, action in definition.actions.items():
        handler = ActivityActionCommandHandler.create(
            application=app, activity=definition, action=action, command_name_prefix="app."
        )
        worker.register_command(handler.command_name, handler)

    pass


@dataclass(slots=True, kw_only=True, frozen=True)
class ActivityActionCommandHandler:
    """Worker command handler for a single activity action."""

    application: Application

    activity_name: str
    action_name: str
    command_name: str

    __name__: str
    __signature__: inspect.Signature

    @classmethod
    def create(
        cls,
        *,
        application: Application,
        activity: ActivityDefinition,
        action: ActionDefinition,
        command_name_prefix: str = "",
    ):
        command_name = f"{command_name_prefix}{activity.name}.{action.name}"
        command_handler_signature = _create_action_command_handler_signature(activity, action)

        return cls(
            application=application,
            activity_name=activity.name,
            action_name=action.name,
            command_name=command_name,
            __name__=action.function.__name__,
            __signature__=command_handler_signature,
        )

    def __call__(self, *, activity_key: str | None = None, **kwargs):
        if activity_key is None:
            activity_key = self.activity_name

        logging.debug(f"invoking worker command {activity_key} : {self.command_name}()")

        result = self.application.run_action(activity_key, self.action_name, **kwargs)

        unstructured = _unstructure_converter(result)

        return unstructured


def _create_action_command_handler_signature(
    activity: ActivityDefinition, action: ActionDefinition
) -> inspect.Signature:
    """The following takes the action method's signature and creates a new signature for the command handler,
    it does so by removing the `self` argument and adding an optional `activity_key` argument. This allows
    multiple instances of the same activity to be present and for calls to be correctly routed.

    Essentially, an action that looks like this:

      class Something:
          @action
          def do_thing(self, *, arg1: int): ...


    Results in a command added that looks like this:

      def something_do_thing(*, activity_key: str = "something", arg1: int):
          return application.dispatch_action(activity_key, arg1=arg1)

    When calling the command, `activity_key` can be either the activity name (`something`) or a full key
    (`/parent/something`). If `activity_key` is omitted, it defaults to the activity name.

    NOTE: **All** parameters are turned into keyword-only parameters!
    """
    action_signature = inspect.signature(action.function, eval_str=True)
    action_parameters = action_signature.parameters.values()

    activity_key_parameter = inspect.Parameter(
        "activity_key",
        kind=inspect.Parameter.KEYWORD_ONLY,
        default=activity.name,
        annotation=str,
    )

    handler_parameters = [
        activity_key_parameter,
    ]

    for action_parameter in action_parameters:
        if action_parameter.name == "self":
            continue

        if action_parameter.kind == inspect.Parameter.POSITIONAL_ONLY:
            msg = f"action methods can not have positional-only arguments, encountered at {action.function.__qualname__}({action_parameter.name})"
            raise TypeError(msg)

        if action_parameter.kind == inspect.Parameter.VAR_POSITIONAL:
            msg = f"action methods can not have *args, encountered at {action.function.__qualname__}({action_parameter.name})"
            raise TypeError(msg)

        handler_parameters.append(action_parameter.replace(kind=inspect.Parameter.KEYWORD_ONLY))

    handler_signature = action_signature.replace(parameters=handler_parameters)

    return handler_signature


@dataclass(slots=True, kw_only=True)
class ImagePublisher:
    """A helper that takes images, publishes them using cameraio's virtual stream, and returns the stream URL to view
    the image."""

    cameraio: ICameraIO

    _last_image: IImageBitmap | SupportsToImage | None = field(init=False, default=None)

    def convert_image(self, image: IImageBitmap | SupportsToImage, convert: ConvertFn):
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
