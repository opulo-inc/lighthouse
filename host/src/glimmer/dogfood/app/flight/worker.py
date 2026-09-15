# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# TODO: This is a good candidate for moving into common along with background.Scheduler.

from __future__ import annotations

import enum
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, Literal, override

import pyinstrument

from glimmer.common import logging
from glimmer.common.events import Emitter
from glimmer.common.lifespan import SupportsLifespan
from glimmer.common.statemachine import InvalidStateError, StateEnum
from glimmer.common.threading.base import BaseThread


class State(StateEnum):
    INITIAL = enum.auto()
    STARTING = enum.auto()
    RUNNING = enum.auto()
    PAUSING = enum.auto()
    PAUSED = enum.auto()
    RESUMING = enum.auto()
    STOPPING = enum.auto()
    ERRORED = enum.auto()
    STOPPED = enum.auto()


@dataclass(kw_only=True, repr=False)
class Worker(SupportsLifespan):
    # TODO: Loop is ambiguous, maybe something like `step` or just `fn` would be better?
    loop: Callable[[], None]
    name: str = "flight.worker"

    # NOTE: This should only be enabled when debugging!!!
    enable_profiling: Final[bool] = False

    state: State = field(init=False, default=State.INITIAL)
    on_state_changed: Final[Emitter[State]] = field(default_factory=Emitter, init=False, repr=False)
    on_error: Final[Emitter[BaseException]] = field(default_factory=Emitter, init=False, repr=False)
    error: BaseException | None = field(init=False, default=None)

    _thread: BaseThread = field(init=False, repr=False)
    _lock: threading.Lock = field(init=False, default_factory=threading.Lock)
    _started_event: threading.Event = field(init=False, default_factory=threading.Event, repr=False)
    _resume_event: threading.Event = field(init=False, default_factory=threading.Event, repr=False)
    _did_pause_event: threading.Event = field(init=False, default_factory=threading.Event, repr=False)

    log: logging.Logger = field(init=False)

    def __post_init__(self):

        self._thread = BaseThread(
            fn=self._main if not self.enable_profiling else self._profile_main,
            name_=f"{self.name}:thread",
        )

        self.log = logging.named(self.name)

        # If the thread's promise gets settled, unpause the worker to let it exit.
        self._thread.promise.add_settled_callback(lambda _: self._resume_event.set())

    @override
    def lifespan(self):
        # NOTE: Always starts paused.
        self._resume_event.clear()

        with self._lock:
            self._change_state(State.STARTING)

        try:
            with self._thread:
                assert self._started_event.wait(5)
                yield self

                if self.error:
                    msg = f"worker saw unexpected error: {self.error!r}"
                    raise WorkerError(msg) from self.error

        finally:
            with self._lock:
                self._change_state(State.STOPPED)

    def pause(self, *, wait: Literal[False] | float = False) -> bool:
        with self._lock:
            match self.state:
                case State.PAUSED:
                    return True
                case State.PAUSING:
                    pass
                case State.RUNNING | State.RESUMING:
                    self._resume_event.clear()
                    self._did_pause_event.clear()
                    self._change_state(State.PAUSING)
                case _:
                    msg = "cannot pause worker from state {self.state}"
                    raise InvalidStateError(msg)

        if wait is False:
            return True

        self.log.debug("waiting for pause..")
        return self._did_pause_event.wait(timeout=wait)

    def resume(self):
        with self._lock:
            match self.state:
                case State.RUNNING | State.RESUMING | State.STARTING:
                    return
                case State.PAUSED | State.PAUSING:
                    self._resume_event.set()
                    self._change_state(State.RESUMING)
                case _:
                    msg = f"cannot resume worker from state {self.state}"
                    raise InvalidStateError(msg)

    def stop(self):
        with self._lock:
            match self.state:
                case State.STOPPED:
                    return
                case State.STOPPING:
                    if self._thread.is_alive:
                        self._thread.stop()
                    return
                case _:
                    self._change_state(State.STOPPING)
                    self._thread.stop()
                    return

    def _main(self):
        while True:
            if self._thread.promise.settled:
                self.log.debug("thread promise settled, exiting main")
                break

            if self._loop() is False:
                self.log.debug("loop signaled terminal state, exiting main")
                break

    def _profile_main(self):
        _profiler = pyinstrument.Profiler()
        try:
            with _profiler:
                self._main()
        finally:
            Path(f"worker-{self.name}-profile.html").write_text(_profiler.output_html())

    def _loop(self):
        with self._lock:
            match self.state:
                case State.STOPPING | State.STOPPED | State.ERRORED:
                    self.log.debug(f"exiting loop, in terminal state {self.state}")
                    return False
                case State.INITIAL | State.STARTING:
                    self.log.debug("first loop, moving to paused")
                    self._change_state(State.PAUSED)
                    self._started_event.set()
                    return True
                case State.PAUSING | State.PAUSED:
                    self._change_state(State.PAUSED)
                    action = "wait"
                case State.RESUMING | State.RUNNING:
                    self._change_state(State.RUNNING)
                    action = "loop"

        match action:
            case "wait":
                self.log.debug("waiting to be resumed...")
                self._did_pause_event.set()
                if not self._resume_event.wait(timeout=30):
                    return True

                self.log.debug("resumed!", state=self.state.value)

            case "loop":
                self.log.debug("running loop iteration...")

                try:
                    self.loop()
                except Exception as err:
                    self.log.exception("error in loop", err)  # noqa: PLE1205, TRY401

                    with self._lock:
                        self.error = err
                        self._change_state(State.ERRORED)

                    self.on_error.emit(err)
                    return False
                else:
                    return True

        return True

    def _change_state(self, new_state: State) -> None:
        previous_state = self.state

        if previous_state == new_state:
            return

        if previous_state == State.STOPPED:
            self.log.warning("attempted to change state while stopped, ignoring", new_state=new_state.value)
            return

        self.state = new_state
        self.on_state_changed.emit(self.state)


class WorkerError(Exception):
    pass
