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
from glimmer.dogfood.framework import ChangeNotifier
from glimmer.dogfood.framework.change_notifier import notify_listeners
from glimmer.dogfood.framework.statemachine import StateEnum

from .workflows.measure_nozzle_xy_workflow import (
    MeasureNozzleXYWithCameraWorkflow,
    MeasureOptions,
    MeasureResult,
    NozzleXY,
)


class IProvider(Protocol):
    # TODO: This only supports a single secondary nozzle right now. In the future, we might want to support multiple ones.
    def get_secondary_nozzle(self) -> NozzleXY: ...

    def must_calibrate_secondary_nozzle(self) -> bool: ...
    def clear_nozzle_rotation(self, name: str): ...

    def measure_nozzle_xy(self, name: str, starting_position: Vec2, options: MeasureOptions) -> MeasureResult: ...

    def save_nozzle_xy_calibration(self, xy: NozzleXY): ...
    def create_nozzle_xy_calibration_robot(self, nozzle: str) -> IRobotXY: ...


class State(StateEnum):
    INITIAL = enum.auto()
    PREPARING = enum.auto()
    PENDING = enum.auto()
    MEASURING = enum.auto()
    MEASURED = enum.auto()
    CONFIRMED = enum.auto()
    SKIPPED = enum.auto()


@dataclass(kw_only=True)
class CheckSecondaryNozzle(ChangeNotifier):
    State = State
    IProvider = IProvider

    provider: IProvider = field(repr=False)

    state: State = field(init=False, default=State.INITIAL)

    _flow: MeasureNozzleXYWithCameraWorkflow = field(init=False)

    def __post_init__(self):
        initial = self.provider.get_secondary_nozzle()
        robot = self.provider.create_nozzle_xy_calibration_robot(initial.name)
        self._flow = MeasureNozzleXYWithCameraWorkflow(
            provider=_WorkflowProvider(host=self),
            initial=initial,
            robot=robot,
        )
        self._flow.add_listener(self._on_flow_changed)

    def _on_flow_changed(self):
        if self.state != State.SKIPPED:
            self.state = State(self._flow.state)
        self.notify_listeners()

    @property
    def nozzle_name(self) -> str:
        return self._flow.initial.name

    @property
    def jogger(self) -> JoggerXY:
        return self._flow.jogger

    @property
    def initial(self) -> NozzleXY:
        return self._flow.initial

    @property
    def pending(self) -> NozzleXY:
        return self._flow.pending

    @property
    def required(self) -> bool:
        return self.provider.must_calibrate_secondary_nozzle()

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
    def confirmed(self) -> NozzleXY | None:
        return self._flow.confirmed

    @notify_listeners
    def skip(self):
        self.state = self.state.transition(
            State.INITIAL,
            State.SKIPPED,
            (self.required is False, "required"),
        )

    def start(self):
        return self._flow.prepare()

    def measure(self) -> MeasureResult:
        return self._flow.measure()

    def adjust_options(self, options: MeasureOptions):
        return self._flow.adjust_options(options)

    def adjust_position(self, xy: Vec2):
        return self._flow.adjust_position(xy)

    def confirm(self):
        self._flow.confirm()


@dataclass(frozen=True, slots=True, kw_only=True)
class _WorkflowProvider(MeasureNozzleXYWithCameraWorkflow.IProvider):
    host: CheckSecondaryNozzle

    @override
    def clear_rotation(self):
        self.host.provider.clear_nozzle_rotation(self.host.nozzle_name)

    @override
    def measure_nozzle(self, starting_position, options):
        return self.host.provider.measure_nozzle_xy(
            self.host.nozzle_name,
            starting_position,
            options,
        )

    @override
    def on_confirm(self, confirmed):
        self.host.provider.save_nozzle_xy_calibration(confirmed)
