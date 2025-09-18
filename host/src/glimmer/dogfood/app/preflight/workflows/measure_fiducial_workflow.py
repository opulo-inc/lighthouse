# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import InitVar, dataclass, field
from typing import Protocol

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry import Vec2
from glimmer.dogfood.app.common.jogger import IRobotXY, JoggerXY
from glimmer.dogfood.app.preflight.types import (
    ConfirmedFiducial,
    Fiducial,
    MeasureFiducialOptions,
    MeasureResult,
    PendingFiducial,
)
from glimmer.dogfood.framework import Err, Ok

from .measure_workflow import MeasureWorkflow


class IProvider(Protocol):
    def measure_fiducial(self, starting_position: Vec2, options: MeasureFiducialOptions) -> MeasureResult: ...


class IRepository(Protocol):
    def save_confirmed_fiducial(self, fiducial: ConfirmedFiducial): ...


@dataclass(kw_only=True)
class MeasureFiducialWorkflow(ChangeNotifier):
    State = MeasureWorkflow.State
    IProvider = IProvider

    provider: IProvider = field(repr=False)
    repository: IRepository | None = field(default=None, repr=False)

    initial: Fiducial = field(repr=False)
    robot: InitVar[IRobotXY]

    jogger: JoggerXY = field(init=False, repr=False)
    flow: MeasureWorkflow[PendingFiducial, ConfirmedFiducial, MeasureResult] = field(init=False, repr=False)

    def __post_init__(self, robot: IRobotXY):
        self.jogger = JoggerXY(name="fiducial", robot=robot)
        self.flow = MeasureWorkflow[PendingFiducial, ConfirmedFiducial, MeasureResult].create_with_jogger(
            initial=self.initial.as_pending(),
            jogger=self.jogger,
            initial_position=self.initial.position,
        )

    @property
    def state(self) -> MeasureWorkflow.State:
        return self.flow.state

    @property
    def prepared(self) -> bool:
        return self.flow.prepared

    @property
    def pending(self) -> PendingFiducial:
        return self.flow.pending

    @property
    def result(self) -> MeasureResult | None:
        return self.flow.result

    @property
    def confirmed(self) -> ConfirmedFiducial | None:
        return self.flow.confirmed

    @notify_listeners
    def prepare(self) -> None:
        """Begins the measurement workflow. Moves the machine over the initial measurement position."""
        with self.flow.prepare():
            self.notify_listeners()

    @notify_listeners
    def measure(self) -> MeasureResult:
        with self.flow.measure() as context:
            self.notify_listeners()

            result = self.provider.measure_fiducial(
                self.pending.position,
                context.pending.options,
            )

            match result:
                case Ok(value):
                    context.done(
                        result,
                        context.pending.with_position(position=value.position),
                    )
                case Err():
                    context.done(result)

        return result

    @notify_listeners
    def adjust_position(self, xy: Vec2):
        self.jogger.move(xy)
        self.flow.adjust(self.flow.pending.with_position(xy))

    @notify_listeners
    def adjust_options(self, options: MeasureFiducialOptions):
        self.flow.adjust(self.flow.pending.with_options(options))

    @notify_listeners
    def confirm(self) -> ConfirmedFiducial:
        confirmed = self.flow.confirm(self.pending.as_confirmed())

        if self.repository is not None:
            self.repository.save_confirmed_fiducial(confirmed)

        return confirmed
