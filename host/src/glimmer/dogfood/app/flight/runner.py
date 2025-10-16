# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field

from loglady import Logger

from glimmer.common import logging
from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.dogfood.app.flight.pause_points import PausePoint, PausePoints, StepPausePoint
from glimmer.dogfood.framework.statemachine import StateEnum

from .call_queue_worker import CallQueueWorker
from .sequencer import Sequencer
from .step_task import StepTask


class State(StateEnum):
    RUNNING = enum.auto()
    PAUSED = enum.auto()
    STOPPED = enum.auto()
    COMPLETED = enum.auto()


@dataclass(kw_only=True)
class Runner(ChangeNotifier):
    State = State

    sequencer: Sequencer = field(repr=False)

    state: State = field(default=State.PAUSED, init=False)
    pause_points: PausePoints = field(default_factory=PausePoints, init=False, repr=False)
    current_pause_point: PausePoint | None = field(default=None, init=False, repr=False)

    _worker: CallQueueWorker = field(init=False, repr=False)
    _task: StepTask = field(init=False, repr=False)

    log: Logger = field(
        init=False,
        default_factory=lambda: logging.bind(prefix="flight.runner"),
        hash=False,
        repr=False,
    )

    def __post_init__(self):
        self._worker = CallQueueWorker(name="flight.worker")
        self._task = StepTask(worker=self._worker, step_fn=self._step)
        self._task.pause()

        # NOTE: Since this starts paused, we set the initial pause point as if the operator called "pause"
        self.current_pause_point = StepPausePoint()

    @property
    def is_completed(self):
        return self.state == State.COMPLETED

    @property
    def is_running(self):
        return self.state == State.RUNNING

    @property
    def is_paused(self):
        return self.state == State.PAUSED

    @property
    def is_done(self):
        return self.state in (State.STOPPED, State.COMPLETED)

    @property
    def is_step_pending(self):
        return self._task.is_pending

    def stop(self, *, timeout: float | None = None):
        self.state = State.STOPPED
        self.notify_listeners()

        self.log.debug("stopping runner...")
        self._task.stop(timeout=timeout)
        self.log.info("stopped")

    def pause(self, pause_point: PausePoint | None = None, *, wait: bool = False, timeout: float | None = None):
        if pause_point is None:
            pause_point = StepPausePoint()

        if not self._check_terminal_state("pause"):
            return

        if self.state == State.PAUSED:
            return

        self.state = self.state.transition(State.RUNNING, State.PAUSED)
        self.current_pause_point = pause_point
        self.notify_listeners()

        self._task.pause()

        self.log.info("paused", pause_point=pause_point)

        if wait:
            self.wait_until_step_is_done(timeout=timeout)

    def resume(self):
        if not self._check_terminal_state("resume"):
            return

        if self.state == State.RUNNING:
            return

        self.state = self.state.transition(State.PAUSED, State.RUNNING)
        self.current_pause_point = None
        self.notify_listeners()

        self._task.resume()

        self.log.info("resumed")

    def step_soon(self):
        if not self._check_terminal_state("step_soon"):
            return

        self.state.assert_in(State.PAUSED)
        self.current_pause_point = StepPausePoint()
        self.notify_listeners()

        self._task.step_soon()

    @notify_listeners
    def step_once(self):
        if not self._check_terminal_state("step_once"):
            return

        self.state.assert_in(State.PAUSED)
        self.current_pause_point = StepPausePoint()
        self.notify_listeners()

        self._task.step_now()

    #
    # The following methods are mostly used for testing.
    #

    def run_until_completed(self, timeout: float):
        self.resume()
        self._task.run_until_stopped(timeout=timeout)

    def run_until_paused(self, timeout: float):
        self.resume()
        self._task.run_until_paused(timeout=timeout)

    def wait_until_step_is_done(self, timeout: float | None = None):
        self.log.debug("waiting for worker to finish tasks")
        self._task.wait(timeout=timeout)
        self.log.debug("done waiting")

    #
    # Internals
    #

    def _check_terminal_state(self, action: str, *, log: Logger | None = None) -> bool:
        log = log or self.log
        if self.state in (State.STOPPED, State.COMPLETED):
            self.log.warn(f"{action} called in terminal state", state=self.state)
            return False
        return True

    def _step(self):
        # NOTE: Although this only ever gets invoked by the worker thread, sequencer and actions can still be invoked
        # from the UI thread.
        log = self.log.prefix("flight.runner.step")

        if not self._check_terminal_state("step", log=log):
            self._task.stop()
            return

        log.debug("calling sequencer.step()")
        placement = self.sequencer.step()
        log.debug("done calling sequencer.step()")

        self.notify_listeners()

        # NOTE: It is possible for state to change while _step() is calling into self.sequencer.step(), such as if the
        # operator pauses or stops the runner, so we re-check everything here.
        state = self.state

        # Check if we're done - Sequencer returns None when there's no more work to do. In that case, we can stop the
        # worker and exit early.
        placements_done = placement is None

        if placements_done:
            log.debug("completed all placements, marking complete and stopping worker")
            if state != State.STOPPED:
                self.state = state = State.COMPLETED
                self.notify_listeners()

            self._task.stop()
            return

        # See if we matched a pause point
        pause_point = self.pause_points.match(placement)

        match state:
            case State.COMPLETED | State.STOPPED:
                log.debug("completed or stopped, stopping worker")
                self._task.stop()

            case State.RUNNING if pause_point is not None:
                log.debug("running and matched pause point, pausing and waiting to be scheduled again")
                self.pause(pause_point)

            case State.RUNNING:
                log.debug("running and more work to do, scheduling next step")

            case State.PAUSED:
                log.debug("paused, waiting to be scheduled again")
