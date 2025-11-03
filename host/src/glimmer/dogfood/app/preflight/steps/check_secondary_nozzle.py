# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry import Vec2
from glimmer.dogfood.app.common.jogger import IRobotXY, JoggerXY
from glimmer.dogfood.app.preflight.steps.measure_nozzle_xy_workflow import (
    MeasureNozzleXYOptions,
    MeasureNozzleXYWithCameraWorkflow,
    MeasureResult,
)
from glimmer.dogfood.app.preflight.types import ConfirmedNozzleXY, NozzleXY, PendingNozzleXY
from glimmer.dogfood.framework.statemachine import StateEnum


class IProvider(Protocol):
    def clear_nozzle_rotation(self, nozzle: str): ...
    def measure_secondary_nozzle(
        self, nozzle: str, starting_position: Vec2, options: MeasureNozzleXYOptions
    ) -> MeasureResult: ...
    def save_secondary_nozzle_offset(self, nozzle: str, offset_xy: Vec2): ...
    def create_secondary_nozzle_robot(self, nozzle: str) -> IRobotXY: ...


class IRepository(Protocol):
    def save_confirmed_secondary_nozzle(self, nozzle: ConfirmedNozzleXY): ...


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
    repository: IRepository | None = field(default=None, repr=False)
    required: bool = field(default=True, repr=False)

    initial: NozzleXY = field(repr=False)

    state: State = field(default=State.INITIAL, init=False)

    _flow: MeasureNozzleXYWithCameraWorkflow = field(init=False, repr=False)

    def __post_init__(self):
        robot = self.provider.create_secondary_nozzle_robot(self.initial.name)
        self._flow = MeasureNozzleXYWithCameraWorkflow(
            provider=_WorkflowProvider(host=self),
            initial=self.initial,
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
    def pending(self) -> PendingNozzleXY:
        return self._flow.pending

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
    def confirmed(self) -> ConfirmedNozzleXY | None:
        return self._flow.confirmed

    @notify_listeners
    def skip(self):
        self.state = self.state.transition(
            State.INITIAL,
            State.SKIPPED,
            (self.required is False, "required"),
        )

        # TODO: HACK: This is not the best way to do this
        confirmed = self.initial

        self.provider.save_secondary_nozzle_offset(confirmed.name, confirmed.offset)

        if self.repository is not None:
            self.repository.save_confirmed_secondary_nozzle(confirmed)

    def start(self):
        return self._flow.prepare()

    def measure(self) -> MeasureResult:
        return self._flow.measure()

    def adjust_options(self, options: MeasureNozzleXYOptions):
        return self._flow.adjust_options(options)

    def adjust_position(self, xy: Vec2):
        return self._flow.adjust_position(xy)

    def confirm(self):
        confirmed = self._flow.confirm()

        self.provider.save_secondary_nozzle_offset(confirmed.name, confirmed.offset)

        if self.repository is not None:
            self.repository.save_confirmed_secondary_nozzle(confirmed)


@dataclass(frozen=True, slots=True, kw_only=True)
class _WorkflowProvider(MeasureNozzleXYWithCameraWorkflow.IProvider):
    host: CheckSecondaryNozzle

    @override
    def clear_rotation(self):
        self.host.provider.clear_nozzle_rotation(self.host.nozzle_name)

    @override
    def measure_nozzle(self, starting_position, options):
        return self.host.provider.measure_secondary_nozzle(
            self.host.nozzle_name,
            starting_position,
            options,
        )
