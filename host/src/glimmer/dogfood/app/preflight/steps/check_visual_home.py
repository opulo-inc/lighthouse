# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry import Vec2
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.common.jogger import IRobotXY, JoggerXY
from glimmer.dogfood.app.preflight.steps.measure_fiducial_workflow import (
    MeasureFiducialWorkflow,
    MeasureResult,
)
from glimmer.dogfood.app.preflight.types import (
    ConfirmedVisualHome,
    MeasureFiducialOptions,
    PendingVisualHome,
    VisualHome,
)


class IProvider(Protocol):
    def measure_visual_home(self, starting_position: Vec2, options: MeasureFiducialOptions) -> MeasureResult: ...
    def confirm_visual_home(self, xy: Vec2): ...
    def create_visual_home_robot(self) -> IRobotXY: ...


class IRepository(Protocol):
    def save_confirmed_visual_home(self, visual_home: ConfirmedVisualHome): ...


class State(StateEnum):
    INITIAL = enum.auto()
    PREPARING = enum.auto()
    PENDING = enum.auto()
    MEASURING = enum.auto()
    MEASURED = enum.auto()
    CONFIRMED = enum.auto()
    SKIPPED = enum.auto()


@dataclass(kw_only=True)
class CheckVisualHome(ChangeNotifier):
    State = State
    IProvider = IProvider

    provider: IProvider = field(repr=False)
    repository: IRepository | None = field(default=None, repr=False)
    required: bool = True

    initial: VisualHome = field(repr=False)

    state: State = field(default=State.INITIAL, init=False)
    pending: PendingVisualHome = field(init=False, repr=False)
    confirmed: ConfirmedVisualHome | None = field(default=None, init=False, repr=False)

    _flow: MeasureFiducialWorkflow = field(init=False, repr=False)

    def __post_init__(self):
        self.pending = self.initial.as_pending()

        robot = self.provider.create_visual_home_robot()
        self._flow = MeasureFiducialWorkflow(
            provider=_WorkflowProvider(host=self),
            initial=self.initial.as_fiducial(),
            robot=robot,
        )
        self._flow.add_listener(self._on_flow_changed)

    def _on_flow_changed(self):
        if self.state not in (State.SKIPPED):
            self.state = State(self._flow.state)
        self.notify_listeners()

    @property
    def jogger(self) -> JoggerXY:
        return self._flow.jogger

    @property
    def completed(self) -> bool:
        return self.state in (State.CONFIRMED, State.SKIPPED)

    @property
    def skipped(self) -> bool:
        return self.state == State.SKIPPED

    @property
    def result(self) -> MeasureResult | None:
        return self._flow.result

    @notify_listeners
    def skip(self):
        self.state = self.state.transition(
            State.INITIAL,
            State.SKIPPED,
            (self.required is False, "required"),
        )
        self._finish()

    def prepare(self):
        self._flow.prepare()

    def measure(self) -> MeasureResult:
        result = self._flow.measure()
        self.pending = self.pending.with_fiducial(self._flow.pending)
        return result

    def adjust_options(self, options: MeasureFiducialOptions):
        self._flow.adjust_options(options)
        self.pending = self.pending.with_fiducial(self._flow.pending)

    def adjust_position(self, xy: Vec2):
        self._flow.adjust_position(xy)
        self.pending = self.pending.with_fiducial(self._flow.pending)

    def confirm(self):
        self._flow.confirm()
        confirmed = self._finish()
        self.provider.confirm_visual_home(confirmed.position)

    def _finish(self) -> ConfirmedVisualHome:
        self.pending = self.pending.with_fiducial(self._flow.pending)
        self.confirmed = self.pending.as_confirmed()

        if self.repository is not None:
            self.repository.save_confirmed_visual_home(self.confirmed)

        return self.confirmed


@dataclass(kw_only=True, frozen=True, slots=True)
class _WorkflowProvider(MeasureFiducialWorkflow.IProvider):
    host: CheckVisualHome

    @override
    def measure_fiducial(self, starting_position, options):
        return self.host.provider.measure_visual_home(starting_position, options)
