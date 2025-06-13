# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
import re
from collections.abc import Generator, Mapping, Sequence
from dataclasses import dataclass, field
from itertools import zip_longest
from types import EllipsisType
from typing import Any, Literal, Protocol, override

from glimmer.common.events import Emitter, Event
from glimmer.dogfood.core import workflow


@dataclass(kw_only=True)
class Workflow:
    model: IModel

    async def run(self):
        await self.run_mechanical_home()
        await self.run_visual_home()
        await self.run_nozzle_offsets_calibration()
        await self.run_feeder_checks()
        await self.run_board_checks()
        self.model.set_complete()

    __call__ = run

    async def run_mechanical_home(self):
        if self.model.must_mechanical_home():
            await self._prompt_continue(PromptMessage.ask_mechanical_home)
            await self.model.mechanical_home()

        self.model.set_mechanical_home_checked()

    async def run_visual_home(self):
        if not self.model.must_visual_home() and not await self._prompt_yes_skip(PromptMessage.ask_visual_home):
            return

        while True:
            result = await self.model.visual_home()

            if not result:
                await self._prompt_retry(PromptMessage.retry_visual_home)
                continue

            if await self._prompt_confirm_retry(PromptMessage.confirm_visually_homed):
                break

        self.model.set_visual_home_checked()

    async def run_nozzle_offsets_calibration(self):
        if not await self._prompt_yes_skip(PromptMessage.ask_check_nozzle_offsets):
            return

        for nozzle in ("left", "right"):
            while True:
                await self.model.calibrate_nozzle_offset(nozzle)

                confirmed = await self._prompt_confirm_retry(PromptMessage.confirm_nozzle_offset, nozzle=nozzle)

                if confirmed:
                    break

        self.model.set_nozzle_offsets_checked()

    async def run_feeder_checks(self):
        await self.model.initialize_feeders()

        if self.model.must_check_feeders() or await self._prompt_yes_skip(PromptMessage.ask_check_feeders):
            for feeder_name in self.model.get_feeders_to_check():
                while True:
                    if await self.model.check_feeder_present(feeder_name):
                        break

                    await self._prompt_retry(PromptMessage.ask_feeder_not_present, feeder_name=feeder_name)

                has_pick_xyz = await self.model.check_feeder_has_pick_xyz(feeder_name)

                if has_pick_xyz:
                    should_check = await self._prompt_yes_skip(
                        PromptMessage.ask_check_feeder_location, feeder_name=feeder_name
                    )
                    if not should_check:
                        continue

                    await self.model.move_to_feeder_pick_xyz(feeder_name)

                await self._prompt_confirm(PromptMessage.confirm_feeder_location, feeder_name=feeder_name)

                await self.model.save_feeder_pick_xyz(feeder_name)

        self.model.set_feeders_checked()

    async def run_board_checks(self):
        for board_name, fiducial_names in self.model.get_boards_and_fiducials_to_check().items():
            should_check = await self._prompt_yes_skip(PromptMessage.ask_check_boards, board_name=board_name)

            if not should_check:
                await self.model.save_board_pose(board_name)
                continue

            for fiducial_name in fiducial_names:
                while True:
                    await self.model.measure_board_fiducial(board_name, fiducial_name)

                    confirmed = await self._prompt_confirm_retry(
                        PromptMessage.confirm_fiducial_location,
                        board_name=board_name,
                        fiducial_name=fiducial_name,
                    )
                    if confirmed:
                        break

            await self.model.save_board_pose(board_name)

        self.model.set_boards_checked()

    async def _prompt(self, message: PromptMessage, options: PromptOptions, **context: str) -> PromptAnswer | None:
        return await self.model.prompt(message, options, **context)

    async def _prompt_bool(
        self, message: PromptMessage, options: PromptOptions, true_option: PromptOption, **context: str
    ):
        return await self._prompt(message, options, **context) == true_option

    async def _prompt_continue(self, message: PromptMessage, **context: str):
        return await self._prompt_bool(message, ("continue",), "continue", **context)

    async def _prompt_confirm(self, message: PromptMessage, **context: str):
        return await self._prompt_bool(message, ("confirm",), "confirm", **context)

    async def _prompt_confirm_retry(self, message: PromptMessage, **context: str):
        return await self._prompt_bool(message, ("retry", "confirm"), "confirm", **context)

    async def _prompt_yes_skip(self, message: PromptMessage, **context: str):
        return await self._prompt_bool(message, ("skip", "yes"), "yes", **context)

    async def _prompt_retry(self, message: PromptMessage, **context: str):
        return await self._prompt_bool(message, ("retry",), "retry", **context)


@dataclass()
class Runner(workflow.Runner[Workflow, workflow.IEvent, workflow.HandlerAction]):
    def continue_until_prompt(self) -> Generator[workflow.HandlerAction]:
        yield from self.continue_until(lambda a: workflow.ishandleraction(a, name="prompt:suspend"))


class IModel(Protocol):
    state: State

    @workflow.action
    def prompt(
        self, message: PromptMessage, options: PromptOptions, **context: str
    ) -> Generator[None, None, PromptAnswer | None]:
        self.state.prompt = Prompt(message, options, context)

        yield

        answer = self.state.prompt_answer

        if answer not in self.state.prompt.options:
            raise InvalidAnswerError()

        self.state.prompt = None
        self.state.prompt_answer = None

        return answer

    def answer_prompt(self, answer: PromptAnswer | str):
        if self.state.prompt is None:
            msg = "No prompt to answer"
            raise InvalidAnswerError(msg)

        if answer not in self.state.prompt.options:
            msg = f"Invalid answer {answer!r} for prompt {self.state.prompt!r}"
            raise InvalidAnswerError(msg)

        self.state.prompt_answer = answer

    def set_mechanical_home_checked(self):
        self.state.mechanical_home_checked = True

    def set_visual_home_checked(self):
        self.state.visual_home_checked = True

    def set_nozzle_offsets_checked(self):
        self.state.nozzle_offsets_checked = True

    def set_feeders_checked(self):
        self.state.feeders_checked = True

    def set_boards_checked(self):
        self.state.boards_checked = True

    def set_complete(self):
        self.state.complete = True

    def get_boards_and_fiducials_to_check(self) -> Mapping[str, Sequence[str]]: ...
    def get_feeders_to_check(self) -> Sequence[str]: ...
    def must_mechanical_home(self) -> bool: ...
    def must_visual_home(self) -> bool: ...
    def must_check_feeders(self) -> bool: ...

    async def mechanical_home(self): ...
    async def visual_home(self) -> bool: ...
    async def calibrate_nozzle_offset(self, nozzle: str): ...

    async def initialize_feeders(self) -> bool: ...
    async def check_feeder_present(self, feeder_name: str) -> bool: ...
    async def check_feeder_has_pick_xyz(self, feeder_name: str) -> bool: ...
    async def move_to_feeder_pick_xyz(self, feeder_name: str): ...
    async def save_feeder_pick_xyz(self, feeder_name: str): ...

    async def measure_board_fiducial(self, board_name: str, fiducial_reference: str): ...
    async def save_board_pose(self, board_name: str): ...


@dataclass(kw_only=True)
class State:
    action: str | None = None
    prompt: Prompt | None = None
    prompt_answer: PromptAnswer | None = field(default=None, init=False)

    mechanical_home_checked: bool = False
    visual_home_checked: bool = False
    nozzle_offsets_checked: bool = False
    feeders_checked: bool = False
    boards_checked: bool = False
    complete: bool = False

    on_changed: Event[State] = field(init=False, repr=False)
    _on_changed: Emitter = field(repr=False, default_factory=Emitter)

    def __post_init__(self):
        self.on_changed = self._on_changed.event

    @override
    def __setattr__(self, name: str, value: Any) -> None:
        super().__setattr__(name, value)
        if hasattr(self, "_on_changed"):
            self._on_changed.fire(self)


@dataclass
class Prompt:
    message: PromptMessage
    options: PromptOptions
    context: dict[str, str] | None = field(default=None)


type PromptOption = Literal["cancel", "yes", "confirm", "skip", "retry", "continue"]
type PromptOptions = tuple[PromptOption, ...]
type PromptAnswer = PromptOption


class PromptMessage(enum.StrEnum):
    ask_mechanical_home = enum.auto()
    ask_visual_home = enum.auto()
    retry_visual_home = enum.auto()
    confirm_visually_homed = enum.auto()
    ask_check_nozzle_offsets = enum.auto()
    confirm_nozzle_offset = enum.auto()
    ask_check_feeders = enum.auto()
    ask_feeder_not_present = enum.auto()
    ask_check_feeder_location = enum.auto()
    confirm_feeder_location = enum.auto()
    ask_check_boards = enum.auto()
    ask_check_board_pose = enum.auto()
    confirm_fiducial_location = enum.auto()


class InvalidAnswerError(Exception):
    """Answer to workflow prompt is invalid."""


def assert_prompt(
    prompt: Prompt | None,
    match_message: PromptMessage | str,
    match_options: tuple[PromptOption | str | EllipsisType, ...] = (),
    match_context: dict[str, str | EllipsisType] | None = None,
) -> None:
    __tracebackhide__ = True

    assert prompt is not None, "expected prompt, got None"
    message, options, context = prompt.message, prompt.options, prompt.context

    assert message == match_message, f"prompt message {message!r} did not match {match_message!r}"

    if match_options:
        options_message_common = f"expected options to be {match_options!r}, got {options!r}"

        for match_option, option in zip_longest(match_options, options):
            if match_option is ...:
                break

            assert match_option is not None, f"{options_message_common}, expected is shorter"
            assert option is not None, f"{options_message_common}, expected is longer"
            assert re.search(match_option, option), (
                f"{options_message_common}, option {option!r} did not match {match_option!r}"
            )

    if match_context is not None:
        options_context_common = f"expected context to be {match_context!r}, got {context!r}"
        context = context or {}

        for key, value in match_context.items():
            assert key in context, f"{options_context_common}, missing key {key!r}"
            if value is not ...:
                assert context[key] == value, (
                    f"{options_context_common}, key {key!r} had value {context[key]!r}, expected {value!r}"
                )
