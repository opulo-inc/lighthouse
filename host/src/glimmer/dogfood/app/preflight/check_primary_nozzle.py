# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.common.jogger import IRobotXYZ, JoggerXYZ
from glimmer.dogfood.framework import ChangeNotifier, StateEnum
from glimmer.dogfood.framework.change_notifier import notify_listeners

from .workflows.measure_nozzle_xyz_workflow import IProvider as IWorkflowProvider
from .workflows.measure_nozzle_xyz_workflow import MeasureNozzleXYZWithOperatorWorkflow, NozzleXYZ


class IProvider(Protocol):
    def get_primary_nozzle(self) -> NozzleXYZ: ...
    def must_calibrate_primary_nozzle(self) -> bool: ...
    def clear_nozzle_rotation(self, name: str): ...
    def save_nozzle_xyz_calibration(self, xyz: NozzleXYZ): ...
    def create_nozzle_xyz_calibration_robot(self, nozzle: str) -> IRobotXYZ: ...


class State(StateEnum):
    INITIAL = enum.auto()
    PREPARING = enum.auto()
    PENDING = enum.auto()
    CONFIRMED = enum.auto()
    SKIPPED = enum.auto()


@dataclass
class CheckPrimaryNozzle(ChangeNotifier):
    State = State
    IProvider = IProvider

    provider: IProvider = field(repr=False)

    state: State = field(init=False, default=State.INITIAL)

    _flow: MeasureNozzleXYZWithOperatorWorkflow = field(init=False)

    def __post_init__(self):
        initial = self.provider.get_primary_nozzle()
        robot = self.provider.create_nozzle_xyz_calibration_robot(initial.name)
        self._flow = MeasureNozzleXYZWithOperatorWorkflow(
            provider=_WorkflowProvider(host=self),
            initial=initial,
            robot=robot,
        )
        self._flow.add_listener(self.notify_listeners)

    @property
    def nozzle_name(self) -> str:
        return self._flow.initial.name

    @property
    def jogger(self) -> JoggerXYZ:
        return self._flow.jogger

    @property
    def initial(self) -> NozzleXYZ:
        return self._flow.initial

    @property
    def pending(self) -> NozzleXYZ:
        return self._flow.pending

    @property
    def required(self) -> bool:
        return self.provider.must_calibrate_primary_nozzle()

    @property
    def completed(self) -> bool:
        return self.state in (State.CONFIRMED, State.SKIPPED)

    @property
    def confirmed(self) -> NozzleXYZ | None:
        return self._flow.confirmed

    @property
    def skipped(self) -> bool:
        return self.state == State.SKIPPED

    @notify_listeners
    def skip(self):
        self.state = self.state.transition(
            State.INITIAL,
            State.SKIPPED,
            (self.required is False, "required"),
        )

    @notify_listeners
    def start(self):
        self.state = self.state.transition(State.INITIAL, State.PREPARING)
        self.notify_listeners()
        self._flow.start()
        self.state = self.state.transition(State.PREPARING, State.PENDING)

    def adjust_position(self, xyz: Vec3):
        self.state.assert_in(State.PENDING)
        return self._flow.adjust_position(xyz)

    def confirm(self):
        self.state = self.state.transition(State.PENDING, State.CONFIRMED)
        self._flow.confirm()


@dataclass(frozen=True, slots=True)
class _WorkflowProvider(IWorkflowProvider):
    host: CheckPrimaryNozzle

    @override
    def clear_rotation(self):
        self.host.provider.clear_nozzle_rotation(self.host.nozzle_name)

    @override
    def on_confirm(self, confirmed):
        return self.host.provider.save_nozzle_xyz_calibration(confirmed)
