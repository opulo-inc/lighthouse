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
class NozzleXY:
    name: str
    position: Vec2
    reference_position: Vec2
    options: MeasureOptions = field(default_factory=lambda: MeasureOptions())

    @property
    def offset(self) -> Vec2:
        return self.reference_position - self.position

    @classmethod
    def create_from_reference_and_offset(cls, *, name: str, reference_position: Vec2, offset: Vec2, **kwargs):
        return cls(
            name=name,
            reference_position=reference_position,
            position=reference_position - offset,
            **kwargs,
        )


@dataclass(frozen=True, slots=True)
class MeasureOptions:
    light_sensitivity: float = 0.5
    diameter: float = 1


@dataclass(frozen=True, slots=True)
class Measurement:
    position: Vec2
    image: ImageOrSupportsToImage | None = None


@dataclass(frozen=True, slots=True)
class MeasureError(Exception):
    message: str
    image: ImageOrSupportsToImage | None = None
    error: Exception | None = None


type MeasureResult = Result[Measurement, MeasureError]


class IProvider(Protocol):
    def clear_rotation(self): ...
    def measure_nozzle(self, starting_position: Vec2, options: MeasureOptions) -> MeasureResult: ...
    def on_confirm(self, confirmed: NozzleXY): ...


@dataclass(kw_only=True, slots=True)
class MeasureNozzleXYWithCameraWorkflow(ChangeNotifier):
    State = MeasureWorkflow.State
    IProvider = IProvider

    provider: IProvider
    initial: NozzleXY
    robot: InitVar[IRobotXY]

    jogger: JoggerXY = field(init=False, repr=False)
    flow: MeasureWorkflow[NozzleXY, MeasureResult] = field(init=False, repr=False)

    def __post_init__(self, robot: IRobotXY):
        self.jogger = JoggerXY(name=f"nozzle:{self.initial.name}:xy", robot=robot)
        self.flow = MeasureWorkflow[NozzleXY, MeasureResult].create_with_jogger(
            initial=self.initial,
            jogger=self.jogger,
            initial_position=self.initial.position,
        )

    @property
    def name(self) -> str:
        return self.initial.name

    @property
    def prepared(self) -> bool:
        return self.flow.prepared

    @property
    def pending(self) -> NozzleXY:
        return self.flow.pending

    @property
    def result(self) -> MeasureResult | None:
        return self.flow.result

    @property
    def confirmed(self) -> NozzleXY | None:
        return self.flow.confirmed

    @property
    def state(self) -> MeasureWorkflow.State:
        return self.flow.state

    @notify_listeners
    def prepare(self) -> None:
        with self.flow.prepare():
            self.notify_listeners()

    @notify_listeners
    def measure(self) -> MeasureResult:
        with self.flow.measure() as context:
            self.notify_listeners()

            result = self.provider.measure_nozzle(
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
    def adjust_position(self, xy: Vec2) -> None:
        self.jogger.move(xy)
        self.flow.adjust(replace(self.flow.pending, position=xy))

    @notify_listeners
    def adjust_options(self, options: MeasureOptions) -> None:
        self.flow.adjust(replace(self.flow.pending, options=options))

    @notify_listeners
    def confirm(self) -> NozzleXY:
        confirmed = self.flow.confirm()
        self.provider.on_confirm(confirmed)
        return confirmed
