# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar, override

from glimmer.common.dataclasses_ext import shallow_asdict
from glimmer.dogfood.core.activity import IActivity
from glimmer.dogfood.models.flight import Flight, Provider
from glimmer.dogfood.models.flight import State as FlightState

from .activity_context import ActivityContext


@dataclass(kw_only=True)
class FlightUIState(FlightState):
    pass


@dataclass
class FlightActivity(IActivity):
    name: ClassVar[str] = "flight"
    context: ActivityContext
    ui_state: FlightUIState = field(default_factory=FlightUIState)

    _flight: Flight = field(init=False, repr=False)

    def __post_init__(self):
        self._flight = Flight(
            provider=Provider(
                job=self.context.job,
                feeders=self.context.feeders,
                pnp=self.context.lumen.pnp,
                set_vision_snapshot=self.context.set_vision_snapshot,
            )
        )
        self._flight.on_state_changed.event(self._handle_flight_state_changed)

    def _notify_state_changed(self):
        self.context.on_state_changed.fire()

    def _handle_flight_state_changed(self, state: FlightState) -> None:
        self.ui_state = FlightUIState(**shallow_asdict(state))
        self._notify_state_changed()

    def _handle_workflow_finished(self) -> None:
        self.context.log.warning("flight complete, returning to default activity.")
        self.context.activity_manager.change_activity("default")

    def get_ui_state(self) -> FlightUIState:
        return self.ui_state

    @override
    def enter(self) -> None:
        self._flight.start_workflow()
        self._notify_state_changed()

    @override
    def exit(self) -> None:
        self._flight.cleanup_workflow()
        self._notify_state_changed()

    def advance(self) -> None:
        self._flight.answer_prompt("continue")
        if self._flight.state.complete:
            self._handle_workflow_finished()

    def cancel(self) -> None:
        self._flight.cancel_workflow()
        self.context.activity_manager.change_activity("default")
