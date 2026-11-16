# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.events import Emitter
from glimmer.dogfood.app import feeders
from glimmer.dogfood.app.flows import setup_photon_feeder, setup_strip_feeder
from glimmer.dogfood.common.wizard import StepOutcome

from .model import Flow, State


@dataclass(kw_only=True, slots=True)
class Service:
    feeders: Final[feeders.Service]

    setup_photon_feeder: setup_photon_feeder.Service
    setup_strip_feeder: setup_strip_feeder.Service

    on_changed: Final[Emitter[Flow]] = field(default_factory=Emitter)
    on_done: Final[Emitter[Flow]] = field(default_factory=Emitter)

    _flow: Flow = field(default_factory=Flow, init=False)

    def __post_init__(self):
        self.setup_photon_feeder.on_done(self._handle_setup_feeder_done)
        self.setup_strip_feeder.on_done(self._handle_setup_feeder_done)

    def get(self) -> Flow:
        return self._flow

    @contextmanager
    def _mut(self) -> Generator[Flow]:
        yield self._flow
        self.notify()

    def notify(self):
        self.on_changed.emit(self._flow)

    def reset(self):
        self._flow = Flow()
        self.notify()

    def start(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(State.INITIAL, State.OVERVIEW)
            return flow

    def start_checking_feeder(self, feeder_name: str) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(State.OVERVIEW, State.CHECKING_FEEDER)
            feeder = self.feeders.get(feeder_name)
            flow.current_feeder = feeder.name

            match feeder:
                case feeders.PhotonFeeder():
                    self.setup_photon_feeder.set_feeder(feeder.name)
                    self.setup_photon_feeder.reset()
                    self.setup_photon_feeder.start()
                case feeders.StripFeeder():
                    self.setup_strip_feeder.set_feeder(feeder.name)
                    self.setup_strip_feeder.reset()
                    self.setup_strip_feeder.start()
                case _:
                    msg = f"Unsupported feeder type: {type(feeder)!r}"
                    raise ValueError(msg)

            return flow

    def _handle_setup_feeder_done(self, feeder_flow: setup_photon_feeder.Flow | setup_strip_feeder.Flow) -> None:
        with self._mut() as flow:
            if flow.state != State.CHECKING_FEEDER:
                return
            if flow.current_feeder != feeder_flow.feeder_name:
                return
            flow.state = State.OVERVIEW
            flow.current_feeder = None

    def confirm(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(State.OVERVIEW, State.DONE)
            flow.outcome = StepOutcome.COMPLETED

        self.on_done.emit(flow)
        return flow
