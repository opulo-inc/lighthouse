# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
import threading
from dataclasses import dataclass, field

from loglady import Logger

from glimmer.common import logging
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

    _worker: _WorkerThread = field(init=False, repr=False)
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
        self._worker = _WorkerThread(host=self)

    def start(self):
        self._start(next_state=State.RUNNING)

    def start_paused(self):
        self._start(next_state=State.PAUSED)

    def _start(self, next_state: State):
        self.state = self.state.transition(State.NOT_STARTED, next_state)

        if next_state == State.PAUSED:
            self._worker.pause()

        self._worker.start()
        self.log.info("started", state=self.state)

    def stop(self):
        self.log.debug("stopping runner...")
        self.state = State.STOPPED
        self._worker.stop()
        self.log.info("stopped")

    def pause(self):
        self._pause(StepPausePoint())

    def _pause(self, pause_point: PausePoint):
        with self._pause_lock:
            self.state = self.state.transition(State.RUNNING, State.PAUSED)
            self.current_pause_point = pause_point
            self._worker.pause()
            self._paused_event.set()
            self.log.info("paused", point=pause_point)

    def resume(self):
        self.state = self.state.transition(State.PAUSED, State.RUNNING)
        self.current_pause_point = None
        self._paused_event.clear()
        # Worker should be sleeping, so resume it.
        self._worker.resume()
        self.log.info("resumed")

    def step(self):
        if self.state == State.NOT_STARTED:
            self.start_paused()

        self._worker.step_once()

    def _step(self):
        state = self.state
        if state not in (State.PAUSED, State.RUNNING):
            self.log.warn("step() called when it can't do anything", state=self.state)
            return

        self.log.debug("calling sequencer.step()")
        placement = self.sequencer.step()
        self.log.debug("finished calling sequencer.step()")

        if placement is None:
            self.log.success("step() finished all placements")
            self._complete()
            return

        match self.state:
            case State.NOT_STARTED:
                self.log.error("step() finished but runner was never started???")
                return
            case State.PAUSED:
                self.log.debug("step() finished and paused, pausing worker")
                return
            case State.STOPPED:
                self.log.debug("step() finished and runner stopped during")
                return
            case State.COMPLETED:
                self.log.warning("step() finished and runner was somehow completed during???")
                return
            case State.RUNNING:
                pause_point = self.pause_points.match(placement)

                if pause_point is not None:
                    self.log.debug("step() matched pause point, pausing worker")
                    self._pause(pause_point)
                    return

                self.log.debug("step() finished and running, resuming worker")
                self._worker.resume()

    def _complete(self):
        self.state = State.COMPLETED
        self._completed_event.set()
        # resume the worker so it can exit
        self._worker.resume()
        self.log.success("completed")

    def wait_for_completed(self, timeout: float):
        if not self._completed_event.wait(timeout=timeout):
            raise TimeoutError()

    def wait_for_paused(self, timeout: float):
        if not self._paused_event.wait(timeout=timeout):
            raise TimeoutError()


@dataclass(kw_only=True)
class _WorkerThread:
    host: Runner = field(repr=False)

    thread: LoopingThread = field(init=False)
    log: Logger = field(
        init=False,
        default_factory=lambda: logging.bind(prefix="flight.runner.worker"),
        hash=False,
        repr=False,
    )

    _loop_done: threading.Event = field(default_factory=threading.Event, init=False, repr=False)

    def __post_init__(self):
        self.thread = LoopingThread(
            self.loop,
            daemon=True,
        )

    def start(self):
        self.thread.start()
        self.log.info("started")

    def stop(self):
        self.log.debug("stopping...")
        self.thread.stop(timeout=3)
        self.log.info("stopped")

    def resume(self):
        self.thread.resume()
        self.log.info("resumed")

    def pause(self):
        self.thread.pause()
        self.log.info("paused")

    def step_once(self):
        if not self.thread.is_alive or self.thread.stopped:
            self.log.debug("step_once() when thread is stopped, returning")
            return

        self.log.debug("step_once() start...")
        self._loop_done.clear()
        self.thread.resume()
        self._loop_done.wait()
        self.log.debug("step_once() done")

    def loop(self):
        try:
            log = self.log.prefix("flight.runner.worker.loop")

            log.debug("start")

            match self.host.state:
                case State.COMPLETED | State.STOPPED:
                    self.thread.promise.resolve(None)
                    log.debug("runner is done, worker exiting")
                    return
                case _:
                    pass

            log.debug("invoking step...")

            self.thread.pause()

            self.host._step()

            log.debug("finished")
        finally:
            self._loop_done.set()
