# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar, override

from glimmer.common.dataclasses_ext import shallow_asdict
from glimmer.common.geometry import Vec2Like, Vec3, Vec3Like
from glimmer.dogfood.app.activity_context import ActivityContext
from glimmer.dogfood.core.activity import IActivity
from glimmer.dogfood.models.preflight.preflight import Preflight
from glimmer.dogfood.models.preflight.preflight import State as PreflightState
from glimmer.dogfood.models.preflight.types import JoggerName, Provider


@dataclass(kw_only=True)
class PreflightUIState(PreflightState):
    pass


@dataclass
class PreflightActivity(IActivity):
    name: ClassVar[str] = "preflight"
    context: ActivityContext
    ui_state: PreflightUIState = field(default_factory=PreflightUIState)

    _preflight: Preflight = field(init=False, repr=False)

    def __post_init__(self):
        self._preflight = Preflight(
            provider=Provider(
                job=self.context.job,
                feeders=self.context.feeders,
                pnp=self.context.lumen.pnp,
                set_vision_snapshot=self.context.set_vision_snapshot,
                initialize_feeders=self.context.initialize_feeders,
            )
        )
        self._preflight.on_state_changed.event(self._handle_preflight_state_changed)

    def _handle_preflight_state_changed(self, state: PreflightState) -> None:
        self.ui_state = PreflightUIState(**shallow_asdict(state))
        self.context.on_state_changed.fire()

    def _handle_workflow_finished(self, *, continue_: bool) -> None:
        if continue_:
            self.context.log.warning("Preflight completed, moving to flight activity.")
            self.context.activity_manager.change_activity("flight")
        else:
            self.context.log.warning("Preflight was cancelled, returning to default activity.")
            self.context.activity_manager.change_activity("default")

    def _notify_state_changed(self):
        self.context.on_state_changed.fire()

    def get_ui_state(self) -> PreflightUIState:
        return self.ui_state

    @override
    def enter(self) -> None:
        self._preflight.start_workflow()
        self._notify_state_changed()

    @override
    def exit(self) -> None:
        self._preflight.cleanup_workflow()
        self._notify_state_changed()

    def answer_prompt(self, response: str) -> None:
        self._preflight.answer_prompt(response)

        state = self._preflight.state
        if state.completed or state.cancelled:
            self._handle_workflow_finished(continue_=state.completed)

    def cancel(self) -> None:
        self._preflight.cancel_workflow()
        self.context.activity_manager.change_activity("default")

    # TODO: Consider moving these into the preflight entity.

    def jog_xy(self, which: JoggerName, xy: Vec2Like):
        pnp = self.context.lumen.pnp

        match which:
            case "left" | "right":
                pnp.move_nozzle_xy(which, *xy, safe_z=True)
            case "head":
                pnp.move_xy(*xy, safe_z=True)

        self._preflight.on_jog(jogger=which)

    def jog_xyz(self, which: JoggerName, xyz: Vec3Like):
        pnp = self.context.lumen.pnp

        xyz = Vec3(xyz)

        match which:
            case "left" | "right":
                pnp.move_nozzle_xy(which, *xyz.xy, safe_z=False)
                pnp.move_nozzle_z(which, xyz.z)
            case "head":
                pnp.move_xy(*xyz.xy, safe_z=True)

        self._preflight.on_jog(jogger=which)

    def jog_safe_z(self):
        pnp = self.context.lumen.pnp
        pnp.move_safe_z()

        self._preflight.on_jog(jogger="head")

    def jog_feeder(self, feeder_name: str, dd: float): ...

    def set_fiducial_detection_options(self, *, diameter: float, light_sensitivity: float) -> None:
        self._preflight.set_fiducial_detection_options(diameter=diameter, light_sensitivity=light_sensitivity)
