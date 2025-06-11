# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import functools
from collections.abc import Callable
from dataclasses import dataclass

from glimmer.cameraio.cameraio import ICameraIO
from glimmer.common.fura import IWorkerContext
from glimmer.dogfood.app.app import DogfoodApp
from glimmer.dogfood.app.default_activity import DefaultActivity
from glimmer.dogfood.app.flight_activity import FlightActivity
from glimmer.dogfood.app.preflight_activity import PreflightActivity
from glimmer.dogfood.core.activity import IActivity
from glimmer.dogfood.models.externals import ILumen
from glimmer.dogfood.models.settings import Settings
from glimmer.machineio import IMachineIO, LumenMachineIO
from glimmer.pnp import PickAndPlace


def setup(worker: IWorkerContext, settings: Settings, cameraio: ICameraIO):
    # Currently the dogfood app and all of the machineio bits run together in the same worker/thread.
    machineio = LumenMachineIO(settings=settings.machineio)
    pnp = PickAndPlace(
        motion=machineio.motion(),
        cameraio=cameraio,
        settings=settings.pnp,
    )
    lumen = Lumen(machineio=machineio, cameraio=cameraio, pnp=pnp)
    app = DogfoodApp.create(lumen=lumen)

    def startup():
        machineio.startup()
        app.startup()

    def shutdown():
        app.shutdown()
        machineio.shutdown()

    worker.call_soon(startup)
    worker.listen("on_stop", shutdown)

    worker.register_command("dogfood.get_ui_state", app.get_ui_state)
    app.on_ui_state_changed.event(lambda state: worker.fire_event("dogfood.on_ui_state_changed", state))

    binder = ActivityCommandBinder.create(
        prefix="dogfood.default",
        register_command=worker.register_command,
        get_activity=lambda: app.activity,
        activity_type=DefaultActivity,
    )
    binder(DefaultActivity.set_board_enabled)
    binder(DefaultActivity.set_placement_enabled)
    binder(DefaultActivity.set_feeder_enabled)
    binder(DefaultActivity.set_feeder_part)
    binder(DefaultActivity.set_feeder_pick_xyz)
    binder(DefaultActivity.start_preflight)

    binder = ActivityCommandBinder.create(
        prefix="dogfood.preflight",
        register_command=worker.register_command,
        get_activity=lambda: app.activity,
        activity_type=PreflightActivity,
    )
    binder(PreflightActivity.get_prompt)
    binder(PreflightActivity.answer_prompt)
    binder(PreflightActivity.skip)
    binder(PreflightActivity.cancel)
    binder(PreflightActivity.get_visual_home_image)
    binder(PreflightActivity.get_nozzle_offset_calibration_image)
    binder(PreflightActivity.get_fiducial_image)
    binder(PreflightActivity.jog_head)
    binder(PreflightActivity.jog_nozzle)
    binder(PreflightActivity.jog_feeder)

    binder = ActivityCommandBinder.create(
        prefix="dogfood.flight",
        register_command=worker.register_command,
        get_activity=lambda: app.activity,
        activity_type=FlightActivity,
    )
    binder(FlightActivity.advance)
    binder(FlightActivity.get_progress)
    binder(FlightActivity.cancel)


@dataclass
class Lumen(ILumen):
    machineio: IMachineIO
    cameraio: ICameraIO
    pnp: PickAndPlace


# TODO: Move this into core or something.


@dataclass(kw_only=True)
class ActivityCommandBinder:
    prefix: str
    register_command: Callable[[str, Callable], None]
    delegate_factory: CommandDelegateFactory

    @classmethod
    def create(
        cls,
        *,
        prefix: str,
        register_command: Callable[[str, Callable], None],
        get_activity: Callable[[], IActivity],
        activity_type: type,
    ) -> ActivityCommandBinder:
        delegate_factory = CommandDelegateFactory(get_activity=get_activity, activity_type=activity_type)
        return cls(prefix=prefix, register_command=register_command, delegate_factory=delegate_factory)

    def bind(self, unbound_activity_method: Callable) -> None:
        delegate = self.delegate_factory(unbound_activity_method)
        name = unbound_activity_method.__name__
        self.register_command(f"{self.prefix}.{name}", delegate)

    __call__ = bind


@dataclass(kw_only=True)
class CommandDelegateFactory:
    get_activity: Callable[[], IActivity]
    activity_type: type

    def __call__(self, unbound_activity_method: Callable) -> Callable:
        return create_activity_command_delegate(
            get_activity=self.get_activity,
            activity_type=self.activity_type,
            unbound_activity_method=unbound_activity_method,
        )


def create_activity_command_delegate(
    get_activity: Callable[[], IActivity], activity_type: type, unbound_activity_method: Callable
):
    instance_method_stub = functools.partial(unbound_activity_method, None)
    method_name = unbound_activity_method.__name__

    def resolve():
        activity = get_activity()
        if not isinstance(activity, activity_type):
            msg = f"Method {method_name} is only available via {activity_type.__name__}, but current activity is {activity.__class__.__name__}"
            raise TypeError(msg)
        return getattr(activity, unbound_activity_method.__name__)

    return create_command_delegate(instance_method_stub, resolve)


def create_command_delegate(annotated_callable: Callable, resolve: Callable[[], Callable]):
    @functools.wraps(annotated_callable)
    def delegate(*args, **kwargs):
        return resolve()(*args, **kwargs)

    return delegate
