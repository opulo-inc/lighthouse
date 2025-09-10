# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from copy import replace
from dataclasses import InitVar, dataclass, field
from typing import Protocol

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry import Vec2
from glimmer.dogfood.app.common.jogger import IRobotXY, JoggerXY
from glimmer.dogfood.framework import Err, Ok, Result
from glimmer.vision.timeline import ImageOrSupportsToImage

from .measure_workflow import MeasureWorkflow


@dataclass(frozen=True, slots=True)
class Fiducial:
    name: str
    position: Vec2
    options: MeasureOptions = field(default_factory=lambda: MeasureOptions())


@dataclass(frozen=True, slots=True)
class MeasureOptions:
    light_sensitivity: float = 0.5
    diameter: float = 1
    margin: float = 0.25


@dataclass(frozen=True, slots=True)
class Measurement:
    position: Vec2
    image: ImageOrSupportsToImage


@dataclass(frozen=True, slots=True)
class MeasureError(Exception):
    message: str
    image: ImageOrSupportsToImage | None = None
    error: Exception | None = None


type MeasureResult = Result[Measurement, MeasureError]


class IProvider(Protocol):
    def measure_fiducial(self, starting_position: Vec2, options: MeasureOptions) -> MeasureResult: ...
    def confirm_fiducial(self, confirmed: Fiducial): ...


@dataclass(kw_only=True)
class MeasureFiducialWorkflow(ChangeNotifier):
    State = MeasureWorkflow.State
    IProvider = IProvider

    provider: IProvider
    initial: Fiducial
    robot: InitVar[IRobotXY]

    jogger: JoggerXY = field(init=False)
    flow: MeasureWorkflow[Fiducial, MeasureResult] = field(init=False)

    def __post_init__(self, robot: IRobotXY):
        self.jogger = JoggerXY(name="fiducial", robot=robot)
        self.flow = MeasureWorkflow[Fiducial, MeasureResult].create_with_jogger(
            initial=self.initial,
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
    def pending(self) -> Fiducial:
        return self.flow.pending

    @property
    def result(self) -> MeasureResult | None:
        return self.flow.result

    @property
    def confirmed(self) -> Fiducial | None:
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
                context.pending.position,
                context.pending.options,
            )

            match result:
                case Ok(value):
                    context.done(
                        result,
                        replace(
                            context.pending,
                            position=value.position,
                        ),
                    )
                case Err():
                    context.done(result)

        return result

    @notify_listeners
    def adjust_position(self, xy: Vec2):
        self.jogger.move(xy)
        self.flow.adjust(replace(self.flow.pending, position=xy))

    @notify_listeners
    def adjust_options(self, options):
        self.flow.adjust(replace(self.flow.pending, options=options))

    @notify_listeners
    def confirm(self) -> Fiducial:
        confirmed = self.flow.confirm()
        self.provider.confirm_fiducial(confirmed)
        return confirmed
