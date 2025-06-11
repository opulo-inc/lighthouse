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
from glimmer.dogfood.core.activity import IActivity
from glimmer.dogfood.models import Config, ILumen

from .activity_context import ActivityContext
from .default_activity import DefaultActivity
from .flight_activity import FlightActivity
from .flight_workflow import ProgressReport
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
        flight_progress: ProgressReport | None = None
        preflight = PreflightUIState()

        match self.activity:
            case PreflightActivity():
                preflight = self.activity.get_ui_state()
            case FlightActivity():
                flight_progress = self.activity.get_progress()
            case _:
                pass

        return UIState(
            config=self.context.config,
            current_activity=cast(ActivityName, self.activity.name),
            flight_progress=flight_progress,
            preflight=preflight,
        )


# TODO: Maybe move into a separate module? rename it viewmodel?
@dataclass
class UIState:
    config: Config
    current_activity: ActivityName = "empty"
    flight_progress: ProgressReport | None = None
    preflight: PreflightUIState = field(default_factory=lambda: PreflightUIState())


@dataclass
class EmptyActivity(IActivity):
    name: ClassVar[str] = "empty"

    @override
    def enter(self) -> None:
        pass

    @override
    def exit(self) -> None:
        pass
