# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar, Literal, cast, override

from loglady import Logger

from glimmer.common import logging
from glimmer.common.events import Emitter
from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.dogfood.core.activity import IActivity
from glimmer.dogfood.models import Config, ILumen
from glimmer.pnp.types import PickAndPlaceSettings, PickAndPlaceState

from .activity_context import ActivityContext
from .default_activity import DefaultActivity
from .flight_activity import FlightActivity
from .flight_workflow import Progress
from .preflight_activity import PreflightActivity, PreflightUIState

type Activity = EmptyActivity | DefaultActivity | PreflightActivity | FlightActivity
type ActivityType = type[EmptyActivity | DefaultActivity | PreflightActivity | FlightActivity]
type ActivityName = Literal["empty", "default", "preflight", "flight"]


@dataclass
class DogfoodApp:
    context: ActivityContext

    activity: Activity = field(init=False, default_factory=lambda: EmptyActivity())
    log: Logger = field(default_factory=lambda: logging.bind(prefix="app"), init=False, repr=False)
    on_ui_state_changed: Emitter[UIState] = field(init=False, repr=False, default_factory=Emitter)

    def __post_init__(self):
        self.context.activity_manager = self
        self.context.on_state_changed.event(self._handle_state_changed)

    @classmethod
    def create(cls, lumen: ILumen, config_path: str | Path | None = None):
        context = ActivityContext.create_from_config_path(
            lumen=lumen,
            config_path=config_path,
        )
        return cls(context=context)

    def startup(self) -> None:
        self.log.info("starting up...")
        self.change_activity("default")
        self.log.success("startup complete")

    def shutdown(self) -> None:
        self.log.info("shutting down...")
        self.activity.exit()
        self.log.success("shutdown complete")

    def change_activity(self, destination: str) -> None:
        match destination:
            case "default":
                activity_type = DefaultActivity
            case "preflight":
                activity_type = PreflightActivity
            case "flight":
                activity_type = FlightActivity
            case _:
                msg = f"Unknown activity: {destination}"
                raise ValueError(msg)
        self._change_activity(activity_type)

    def _change_activity(self, activity_type: type[DefaultActivity | PreflightActivity | FlightActivity]) -> None:
        last_activity = self.activity.__class__.__name__
        next_activity = activity_type.__name__
        self.activity.exit()
        self.activity = activity_type(context=self.context)
        self.activity.enter()
        self.log.info(f"changed activity from {last_activity} to {next_activity}")
        self._handle_state_changed()

    def _handle_state_changed(self) -> None:
        self.on_ui_state_changed.fire(self.get_ui_state())

    def get_ui_state(self) -> UIState:
        pnp = self.context.lumen.pnp

        machine = MachineUIState.create(pnp.state(), pnp.settings)

        flight_progress: Progress | None = None
        preflight = PreflightUIState()

        match self.activity:
            case PreflightActivity():
                preflight = self.activity.get_ui_state()
            case FlightActivity():
                flight_progress = self.activity.get_progress()
            case _:
                pass

        return UIState(
            config=self.context.job.config,
            machine=machine,
            current_activity=cast(ActivityName, self.activity.name),
            flight_progress=flight_progress,
            preflight=preflight,
        )


# TODO: Maybe move into a separate module? rename it viewmodel?
@dataclass(frozen=True, slots=True)
class UIState:
    config: Config
    current_activity: ActivityName = "empty"
    machine: MachineUIState = field(default_factory=lambda: MachineUIState())
    flight_progress: Progress | None = None
    preflight: PreflightUIState = field(default_factory=lambda: PreflightUIState())


@dataclass(frozen=True, slots=True)
class MachineUIState:
    connected: bool = False
    mechanically_homed: bool = False
    visually_homed: bool = False

    homing_fiducial_position: Vec2 = field(default_factory=lambda: Vec2(0, 0))
    bottom_camera_position: Vec2 = field(default_factory=lambda: Vec2(0, 0))

    top_camera_pixels_per_mm: float = 0.0
    bottom_camera_pixels_per_mm: float = 0.0

    head_position: Vec2 = field(default_factory=lambda: Vec2(0, 0))
    left_nozzle: MachineNozzleUIState = field(default_factory=lambda: MachineNozzleUIState())
    right_nozzle: MachineNozzleUIState = field(default_factory=lambda: MachineNozzleUIState())

    @classmethod
    def create(cls, pnp_state: PickAndPlaceState, pnp_settings: PickAndPlaceSettings) -> MachineUIState:
        return cls(
            connected=pnp_state.connected,
            mechanically_homed=pnp_state.homed,
            visually_homed=pnp_state.xy_calibrated,
            homing_fiducial_position=pnp_settings.homing_fiducial_position,
            bottom_camera_position=pnp_settings.bottom_camera.position,
            top_camera_pixels_per_mm=pnp_settings.top_camera.pixels_per_mm,
            bottom_camera_pixels_per_mm=pnp_settings.bottom_camera.pixels_per_mm,
            head_position=pnp_state.head_position,
            left_nozzle=MachineNozzleUIState(
                position=pnp_state.nozzles["left"].position,
                rotation=pnp_state.nozzles["left"].rotation.degrees,
                offset=pnp_settings.nozzles["left"].offset,
            ),
            right_nozzle=MachineNozzleUIState(
                position=pnp_state.nozzles["right"].position,
                rotation=pnp_state.nozzles["right"].rotation.degrees,
                offset=pnp_settings.nozzles["right"].offset,
            ),
        )


@dataclass(frozen=True, slots=True)
class MachineNozzleUIState:
    position: Vec3 = field(default_factory=lambda: Vec3(0, 0, 0))
    rotation: float = 0.0
    offset: Vec2 = field(default_factory=lambda: Vec2(0, 0))


@dataclass
class EmptyActivity(IActivity):
    name: ClassVar[str] = "empty"

    @override
    def enter(self) -> None:
        pass

    @override
    def exit(self) -> None:
        pass
