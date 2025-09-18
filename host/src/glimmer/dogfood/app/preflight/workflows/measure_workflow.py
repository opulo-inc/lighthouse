# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Generator
from contextlib import AbstractContextManager, ExitStack, contextmanager
from dataclasses import dataclass, field
from typing import Protocol, cast, overload, override

from glimmer.dogfood.app.common.jogger import Jogger
from glimmer.dogfood.framework import Err, Ok, Result, is_ok
from glimmer.dogfood.framework.statemachine import InvalidStateError, StateEnum


class State(StateEnum):
    INITIAL = enum.auto()
    PREPARING = enum.auto()
    PENDING = enum.auto()
    MEASURING = enum.auto()
    MEASURED = enum.auto()
    CONFIRMED = enum.auto()


class MeasurementIncompleteError(Exception):
    pass


@dataclass(kw_only=True, slots=True)
class MeasureWorkflow[ValueT, ConfirmedT, ResultT: Result = Result]:
    """MeasureWorkflow is a state machine for implementing user flows that involve measuring, refining, and confirming
    some aspect of the machine's workspace.

    For example, this is used to implement the "Check Visual Home" functionality - allowing the user to initiate a
    measurement, review the results, adjust and retry if necessary, and confirm the final measurement.

    This workflow has the following states and actions:

    - `INITIAL` is the un-started state.
        - `start_prepare()` transitions to `PREPARING`,
    - `PREPARING` means that any setup before measuring is being done.
        - `run_prepare()` will invoke any registered `on_prepare` listeners
        - `finish_prepare()` proceeds to `PENDING`.
    - `PENDING` is the "ground" state.
        - `start_measure()` proceeds to `MEASURING`.
        - `adjust()` remains in `PENDING`, but mutates the `pending` attribute.
        - `confirm()` proceeds to `DONE`.
    - `MEASURING` means that a measurement is in progress. When entering this state, the `measured` and `result`
       attributes are cleared.
        - `finish_measure()` proceeds to `MEASURED` if `result` is `Ok`, otherwise proceeds back to `PENDING`.
    - `MEASURED` means that a measurement was completed successfully and that the user has not modified any options
       since.
        - `adjust()` proceeds back to `PENDING`.
        - `confirm()` proceeds to `DONE`.
        - `start_measure()` proceeds to `MEASURING`.
    - `DONE` means that the user confirmed the `pending` item. This is the terminal state.

    """

    # TODO: Statistics (num measurements, num adjustments, num errors?)
    State = State

    initial: ValueT = field(repr=True)

    state: State = field(init=False, default=State.INITIAL)

    pending: ValueT = field(init=False)
    """The current item - it's either the initial value, the measured value, or an adjusted value."""

    measured: ValueT | None = field(init=False, default=None)
    """The measured item, only set after finish_measure() is called."""

    result: ResultT | None = field(init=False, default=None)
    """The measurement result, only set after finish_measure() is called."""

    confirmed: ConfirmedT | None = field(init=False, default=None)
    """The final, confirmed item, only set after confirm() is callled."""

    _listeners: set[IListener] = field(init=False, default_factory=set, repr=False)
    _measure_stack: ExitStack | None = field(init=False, default=None, repr=False)

    @classmethod
    def create_with_jogger[PositionT](cls, *, initial: ValueT, jogger: Jogger[PositionT], initial_position: PositionT):
        workflow = cls(initial=initial)
        workflow.add_listener(
            JoggerListener(
                jogger=jogger,
                initial_position=initial_position,
            )
        )
        return workflow

    def __post_init__(self):
        self.pending = self.initial

    @property
    def prepared(self) -> bool:
        return self.state != State.INITIAL

    @property
    def done(self) -> bool:
        return self.state == State.CONFIRMED

    def __del__(self):
        self._listeners.clear()

    def add_listener(self, listener: IListener):
        self._listeners.add(listener)

    def start_prepare(self):
        self.state = self.state.transition(State.INITIAL, State.PREPARING)
        self.pending = self.initial

    def run_prepare(self):
        """Runs any registered `on_prepare` listeners."""
        self.state.assert_in(State.PREPARING)

        for observer in self._listeners:
            observer.on_prepare(self)

    def finish_prepare(self):
        self.state = self.state.transition(State.PREPARING, State.PENDING)

    @contextmanager
    def prepare(self):
        """A context manager for preparing for measurement.

        When entering the context, `start_prepare()` is called to set the state to `PREPARING`. The returned value can
        be used to run any `on_prepare` listeners, and give the caller the flexibility of perform its own preparation
        before and/or after the listeners. If not explicitly run by the caller, the `on_prepare` listeners will be
        invoked when the context exits.

        For example:

        ```python
            with flow.prepare() as context:
                notify()
                do_pre_setup()
                context()
                do_post_setup()
        ```

        """
        self.start_prepare()
        context = PrepareContext(flow=self)
        yield context

        # If the caller didn't call context.run(), run it before calling finish_prepare().
        context.run()
        self.finish_prepare()

    @contextmanager
    def measure(self) -> Generator[MeasureContext[ValueT]]:
        """A context manager for running a measurement attempt.

        This handles running `start_measure()` and `finish_measure()` via Python's `with` statement.

        For example:

        ```python
            with flow.measure() as context:
                result = do_measurement()

                match result:
                    case Ok(value):
                        context.done(result, value)
                    case Err():
                        context.done(result)
        ```
        """
        self.start_measure()

        context = MeasureContext[ValueT](
            pending=self.pending,
            flow=self,
        )

        try:
            yield context

        finally:
            # The caller *must* call context.done().
            if self.state == State.MEASURING:
                raise MeasurementIncompleteError()

    def start_measure(self):
        self.state = self.state.transition((State.PENDING, State.MEASURED), State.MEASURING)

        self.measured = None
        self._measure_stack = ExitStack()

        for listener in self._listeners:
            self._measure_stack.enter_context(listener.on_measure(self))

    @overload
    def finish_measure(self, ok: Ok, /, measured: ValueT): ...
    @overload
    def finish_measure(self, err: Err, /): ...

    def finish_measure(self, result: Result, /, measured: ValueT | None = None):
        self.state.assert_in(State.MEASURING)

        # NOTE: Result is unspecialized in this function because of limitations with Python typing- specifically we
        # can't pluck specialized Ok and Err types from ResultT. We have to assume that the caller gave us a Result
        # with the correct Ok and Err types.
        self.result = cast(ResultT, result)

        try:
            match result:
                case Ok() if measured is not None:
                    self.measured = measured
                    self.pending = measured
                    self.state = State.MEASURED
                case Ok():
                    msg = "finish_measure() with Ok() requires a valid measured value"
                    self.measured = None
                    self.state = State.PENDING
                    raise InvalidStateError(msg)
                case Err():
                    self.measured = None
                    self.state = State.PENDING
        finally:
            if self._measure_stack is not None:
                self._measure_stack.close()
            self._measure_stack = None

    def adjust(self, adjusted: ValueT):
        self.state = self.state.transition((State.PENDING, State.MEASURED), State.PENDING)

        self.pending = adjusted

    def confirm(self, confirmed: ConfirmedT) -> ConfirmedT:
        self.state = self.state.transition((State.PENDING, State.MEASURED), State.CONFIRMED)

        self.confirmed = confirmed

        for listener in self._listeners:
            listener.on_confirm(self)

        # eagerly clear out listeners to release references.
        self._listeners.clear()

        return self.confirmed


@dataclass(kw_only=True, slots=True)
class PrepareContext:
    flow: MeasureWorkflow

    did_run: bool = field(init=False, default=False)

    def run(self):
        if self.did_run:
            return
        self.did_run = True
        self.flow.run_prepare()

    __call__ = run


@dataclass(kw_only=True, slots=True, frozen=True)
class MeasureContext[ValueT]:
    flow: MeasureWorkflow
    pending: ValueT

    @overload
    def done(self, ok: Ok, /, measured: ValueT) -> None: ...
    @overload
    def done(self, err: Err, /) -> None: ...

    def done(self, result: Result, /, measured: ValueT | None = None) -> None:
        match result:
            case Ok():
                self.flow.finish_measure(result, measured)
            case Err():
                self.flow.finish_measure(result)


class IListener[W: MeasureWorkflow](Protocol):
    def on_prepare(self, workflow: W): ...
    def on_measure(self, workflow: W) -> AbstractContextManager: ...
    def on_adjust(self, workflow: W) -> None: ...
    def on_confirm(self, workflow: W) -> None: ...


class BaseListener[W: MeasureWorkflow](IListener[W]):
    @override
    def on_prepare(self, workflow: W): ...

    @override
    @contextmanager
    def on_measure(self, workflow: W):
        yield

    @override
    def on_adjust(self, workflow: W) -> None: ...

    @override
    def on_confirm(self, workflow: W) -> None: ...


@dataclass(kw_only=True, slots=True, frozen=True)
class JoggerListener[PositionT](BaseListener):
    """A `MeasureWorkflow` observer that wires up a `Jogger` for position tracking.

    This adds the following behavior:

        1. When `MeasureWorkflow.start()` is called, the jogger will move to the `initial_position` if specified.
        2. When `MeasureWorkflow.measure()` finishes with an `Err`, the jogger will move back to whatever its position
           was before the call to `measure()`.

    For instance, if the following sequence occurs:

        1. User jogs to `(100, 100)`
        2. User invokes `measure()`
        3. The actual measurement process ends up moving the machine to `(110, 110)` before failing.

    Then this will ensure that the machine gets moved back to `(100, 100)` instead of staying at `(110, 110)`. This
    better matches user expectations - it would be annoying if you lined up a measurement well and the machine jogged
    off into nowhere and failed.

    If measurement succeeds, this leaves the position alone.
    """

    jogger: Jogger[PositionT] = field(hash=False, repr=False)
    initial_position: PositionT | None = field(hash=False, default=None)

    @override
    def on_prepare(self, workflow: MeasureWorkflow):
        if self.initial_position is not None:
            self.jogger.move(self.initial_position, save=True)

    @override
    @contextmanager
    def on_measure(self, workflow: MeasureWorkflow):
        with self.jogger.checkpoint() as save:
            try:
                yield
            finally:
                if is_ok(workflow.result):
                    save()
