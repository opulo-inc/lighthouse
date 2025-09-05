# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.geometry import Vec2
from glimmer.dogfood.app.common.jogger import IRobotXY
from glimmer.dogfood.app.common.jogger.jogger import JoggerXY
from glimmer.dogfood.framework import ChangeNotifier, StateEnum, notify_listeners

from .workflows.measure_fiducial_workflow import (
    Fiducial,
    MeasureFiducialWorkflow,
    MeasureOptions,
    MeasureResult,
)


class IProvider(Protocol):
    def must_visual_home(self) -> bool: ...
    def get_visual_home_fiducial(self) -> Fiducial: ...
    def measure_visual_home_fiducial(self, starting_position: Vec2, options: MeasureOptions) -> MeasureResult: ...
    def save_visual_home_fiducial(self, fiducial: Fiducial): ...
    def create_visual_home_robot(self) -> IRobotXY: ...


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

    provider: IProvider

    state: State = field(init=False, default=State.INITIAL)

    _flow: MeasureFiducialWorkflow = field(init=False)

    def __post_init__(self):
        robot = self.provider.create_visual_home_robot()
        initial = self.provider.get_visual_home_fiducial()
        self._flow = MeasureFiducialWorkflow(
            provider=_WorkflowProvider(host=self),
            initial=initial,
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
    def initial(self) -> Fiducial:
        return self._flow.initial

    @property
    def pending(self) -> Fiducial:
        return self._flow.pending

    @property
    def required(self) -> bool:
        return self.provider.must_visual_home()

    @property
    def completed(self) -> bool:
        return self.state in (State.CONFIRMED, State.SKIPPED)

    @property
    def skipped(self) -> bool:
        return self.state == State.SKIPPED

    @property
    def result(self) -> MeasureResult | None:
        return self._flow.result

    @property
    def confirmed(self) -> Fiducial | None:
        return self._flow.confirmed

    @notify_listeners
    def skip(self):
        self.state = self.state.transition(
            State.INITIAL,
            State.SKIPPED,
            (self.required is False, "required"),
        )

    def prepare(self):
        self._flow.prepare()

    def measure(self) -> MeasureResult:
        return self._flow.measure()

    def adjust_options(self, options: MeasureOptions):
        return self._flow.adjust_options(options)

    def adjust_position(self, xy: Vec2):
        return self._flow.adjust_position(xy)

    def confirm(self):
        self._flow.confirm()


@dataclass(kw_only=True, frozen=True, slots=True)
class _WorkflowProvider(MeasureFiducialWorkflow.IProvider):
    host: CheckVisualHome

    @override
    def measure_fiducial(self, starting_position, options):
        return self.host.provider.measure_visual_home_fiducial(starting_position, options)

    @override
    def confirm_fiducial(self, confirmed: Fiducial):
        self.host.provider.save_visual_home_fiducial(confirmed)
