# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
import threading
from dataclasses import dataclass, field
from typing import Literal

from loglady import Logger

from glimmer.common import logging
from glimmer.common.threading.deferred import SequentialDispatcher, create_dispatcher_thread
from glimmer.common.threading.looping import LoopingThread
from glimmer.dogfood.app.flight.pause_points import PausePoint, PausePoints, StepPausePoint
from glimmer.dogfood.framework.statemachine import StateEnum

from .sequencer import Sequencer


class State(StateEnum):
    NOT_STARTED = enum.auto()
    RUNNING = enum.auto()
    PAUSED = enum.auto()
    STOPPED = enum.auto()
    COMPLETED = enum.auto()


@dataclass(kw_only=True, slots=True)
class Runner:
    sequencer: Sequencer = field(repr=False)

    state: State = field(default=State.NOT_STARTED, init=False)
    pause_points: PausePoints = field(default_factory=PausePoints, init=False, repr=False)
    current_pause_point: PausePoint | None = field(default=None, init=False, repr=False)

    _worker: _Worker = field(init=False, repr=False)
    _pause_lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False)
    _paused_event: threading.Event = field(default_factory=threading.Event, init=False, repr=False)
    _completed_event: threading.Event = field(default_factory=threading.Event, init=False, repr=False)

    log: Logger = field(
        init=False,
        default_factory=lambda: logging.bind(prefix="flight.runner"),
        hash=False,
        repr=False,
    )

    def __post_init__(self):
        self._worker = _Worker(host=self)

    def start(self):
        self._start(next_state=State.RUNNING)

    def start_paused(self):
        self._start(next_state=State.PAUSED)

    def _start(self, next_state: State):
        self.state = self.state.transition(State.NOT_STARTED, next_state)
        self._worker.start()

        if next_state != State.PAUSED:
            self._worker.step_soon()

        self.log.info("started", state=self.state)

    def stop(self):
        self.log.debug("stopping runner...")
        self.state = State.STOPPED
        self._worker.stop()
        self.log.info("stopped")

    def pause(self):
        self._pause(StepPausePoint())

    def _pause(self, pause_point: PausePoint):
        self.state = self.state.transition(State.RUNNING, State.PAUSED)
        self.current_pause_point = pause_point
        self._paused_event.set()
        self.log.info("paused", point=pause_point)

    def resume(self):
        self.state = self.state.transition(State.PAUSED, State.RUNNING)
        self.current_pause_point = None
        self._paused_event.clear()
        self._worker.step_soon()
        self.log.info("resumed")

    def step(self):
        if self.state == State.NOT_STARTED:
            self.start_paused()

        self._worker.step_once()

    def wait_for_completed(self, timeout: float):
        if not self._completed_event.wait(timeout=timeout):
            raise TimeoutError()

    def wait_for_paused(self, timeout: float):
        if not self._paused_event.wait(timeout=timeout):
            raise TimeoutError()

    def _step(self) -> Literal["exit", "continue", "pause"]:
        # NOTE: Although this only ever gets invoked by the worker thread, sequencer and actions can still be invoked
        # from the UI thread.
        log = self.log.prefix("flight.runner.step")

        match state := self.state:
            case State.COMPLETED | State.NOT_STARTED | State.STOPPED:
                log.warn("called in terminal state", state=state)
                return "exit"
            case _:
                pass

        log.debug("calling sequencer.step()")
        placement = self.sequencer.step()
        log.debug("finished calling sequencer.step()")

        if placement is None:
            self.state = State.COMPLETED
            self._completed_event.set()

            log.success("finished all placements")
            return "exit"

        match state := self.state:
            case State.COMPLETED | State.NOT_STARTED | State.STOPPED:
                log.error("finished in terminal state", state=self.state)
                return "exit"
            case State.PAUSED:
                log.debug("finished and paused")
                return "pause"
            case State.RUNNING:
                pause_point = self.pause_points.match(placement)

                if pause_point is not None:
                    log.debug("matched pause point")
                    self._pause(pause_point)
                    return "pause"

                log.debug("step() finished and running")
                return "continue"


@dataclass(kw_only=True)
class _Worker:
    host: Runner = field(repr=False)

    dispatcher: SequentialDispatcher = field(init=False, repr=False)
    thread: LoopingThread = field(init=False, repr=False)

    log: Logger = field(
        init=False,
        default_factory=lambda: logging.bind(prefix="flight.runner.worker"),
        hash=False,
        repr=False,
    )

    def __post_init__(self):
        self.dispatcher = SequentialDispatcher()
        self.thread = create_dispatcher_thread(self.dispatcher, name="flight.worker")

    def start(self):
        self.thread.start()
        self.log.info("started")

    def stop(self):
        self.log.debug("stopping...")
        self.thread.stop(timeout=1)
        self.log.info("stopped")

    def step_once(self):
        log = self.log.prefix("flight.runner.worker.step_once")

        if not self.thread.is_alive or self.thread.stopped:
            log.debug("thread is stopped, returning")
            return

        log.debug("start...")
        self.step_soon().result()
        log.debug("done")

    def step_soon(self):
        return self.dispatcher.defer(self._do_step)

    def _do_step(self):
        log = self.log.prefix("flight.runner.worker.do_step")

        log.debug("start")
        log.debug("invoking step...")

        # TODO: just have the host pass this in? I don't need anything else from the host.
        reschedule = self.host._step()

        match reschedule:
            case "exit":
                self.thread.promise.cancel()
                log.debug("exiting")
                return
            case "pause":
                log.debug("pausing")
            case "continue":
                log.debug("rescheduling")
                self.dispatcher.defer_after(self._do_step)

        log.debug("done")
