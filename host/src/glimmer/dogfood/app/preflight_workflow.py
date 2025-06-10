# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from itertools import zip_longest
from types import EllipsisType
from typing import Literal, Protocol

from glimmer.dogfood.core.workflow import WorkflowError, WorkflowRunner, suspend


@dataclass(kw_only=True)
class PreflightWorkflow:
    component: IComponent
    current_prompt: Prompt | None = field(default=None, init=False)
    prompt_answer: PromptAnswer | None = field(default=None, init=False)

    visual_home_checked: bool = False
    nozzle_offsets_checked: bool = False
    board_poses_checked: bool = False
    feeders_checked: set[str] = field(default_factory=set)

    # TODO: This should be an enum or a least a fully fleshed type.
    state: tuple[str, ...] | str = "not_started"

    async def run(self):
        self.state = "running"

        if self.component.must_mechanical_home():
            await self._prompt_continue(PromptMessage.ask_physical_home)
            self.state = "running_physical_home"
            self.component.mechanical_home()

        if self.component.must_visual_home() or await self._prompt_yes_skip(PromptMessage.ask_visual_home):
            self.state = "checking_visual_home"

            while True:
                self.component.visual_home()
                if await self._prompt_yes_skip(PromptMessage.confirm_visually_homed):
                    break

        if await self._prompt_yes_skip(PromptMessage.ask_check_nozzle_offsets):
            for nozzle in ("left", "right"):
                while True:
                    self.state = ("checking_nozzle_offsets", nozzle)

                    self.component.calibrate_nozzle_offset(nozzle)

                    confirmed = await self._prompt_yes_retry(PromptMessage.confirm_nozzle_offset, nozzle=nozzle)

                    if confirmed:
                        break

        if self.component.must_check_feeders() or await self._prompt_yes_skip(PromptMessage.ask_check_feeders):
            for feeder_name in self.component.get_feeders_to_check():
                self.state = ("checking_feeder", feeder_name)

                while True:
                    if self.component.check_feeder_present(feeder_name):
                        break

                    await self._prompt_retry(PromptMessage.ask_feeder_not_present, feeder_name=feeder_name)

                has_pick_xyz = self.component.check_feeder_has_pick_xyz(feeder_name)

                if has_pick_xyz:
                    should_check = await self._prompt_yes_skip(
                        PromptMessage.ask_check_feeder_location, feeder_name=feeder_name
                    )
                    if not should_check:
                        continue

                    self.component.move_to_feeder_pick_xyz(feeder_name)

                await self._prompt_continue(PromptMessage.confirm_feeder_location, feeder_name=feeder_name)

                self.component.save_feeder_pick_xyz(feeder_name)

                self.feeders_checked.add(feeder_name)

        for board_name, fiducial_names in self.component.get_boards_and_fiducials_to_check().items():
            self.state = ("checking_board", board_name)

            should_check = await self._prompt_yes_skip(PromptMessage.ask_check_boards, board_name=board_name)

            if not should_check:
                self.component.save_board_pose(board_name)
                continue

            for fiducial_name in fiducial_names:
                while True:
                    self.state = ("checking_fiducial", board_name, fiducial_name)

                    self.component.measure_board_fiducial(board_name, fiducial_name)

                    confirmed = await self._prompt_yes_retry(
                        PromptMessage.confirm_fiducial_location,
                        board_name=board_name,
                        fiducial_name=fiducial_name,
                    )
                    if confirmed:
                        break

            self.component.save_board_pose(board_name)

        self.state = "done"

    def answer_prompt(self, answer: PromptAnswer | str):
        if self.current_prompt is None:
            raise NoPromptError()

        if answer not in self.current_prompt.options:
            raise InvalidAnswerError()

        self.prompt_answer = answer
        self.current_prompt = None

    async def _prompt(self, message: PromptMessage, options: PromptOptions, **context: str) -> PromptAnswer:
        self.prompt_answer = None
        self.current_prompt = Prompt(message, options, context)
        await suspend()
        assert self.prompt_answer is not None, "prompt_answer should be set after suspend"
        return self.prompt_answer

    async def _prompt_bool(
        self, message: PromptMessage, options: PromptOptions, true_option: PromptOption, **context: str
    ):
        return await self._prompt(message, options, **context) == true_option

    async def _prompt_continue(self, message: PromptMessage, **context: str):
        return await self._prompt_bool(message, ("continue",), "continue", **context)

    async def _prompt_yes_skip(self, message: PromptMessage, **context: str):
        return await self._prompt_bool(message, ("yes", "skip"), "yes", **context)

    async def _prompt_yes_retry(self, message: PromptMessage, **context: str):
        return await self._prompt_bool(message, ("yes", "retry"), "yes", **context)

    async def _prompt_retry(self, message: PromptMessage, **context: str):
        return await self._prompt_bool(message, ("retry",), "retry", **context)


class IComponent(Protocol):
    def get_boards_and_fiducials_to_check(self) -> Mapping[str, Sequence[str]]: ...
    def get_feeders_to_check(self) -> Sequence[str]: ...
    def must_mechanical_home(self) -> bool: ...
    def must_visual_home(self) -> bool: ...
    def must_check_feeders(self) -> bool: ...

    def mechanical_home(self): ...
    def visual_home(self): ...
    def calibrate_nozzle_offset(self, nozzle: str): ...

    def check_feeder_present(self, feeder_name: str) -> bool: ...
    def check_feeder_has_pick_xyz(self, feeder_name: str) -> bool: ...
    def move_to_feeder_pick_xyz(self, feeder_name: str): ...
    def save_feeder_pick_xyz(self, feeder_name: str): ...

    def measure_board_fiducial(self, board_name: str, fiducial_reference: str): ...
    def save_board_pose(self, board_name: str): ...


class PromptMessage(enum.StrEnum):
    ask_physical_home = enum.auto()
    ask_visual_home = enum.auto()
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


type PromptOption = Literal["cancel", "yes", "confirm", "skip", "retry", "continue"]
type PromptOptions = tuple[PromptOption, ...]
type PromptAnswer = PromptOption


@dataclass
class Prompt:
    message: PromptMessage
    options: PromptOptions
    context: dict[str, str] | None = field(default=None)


@dataclass()
class PreflightWorkflowRunner(WorkflowRunner[PreflightWorkflow]):
    @property
    def current_prompt(self) -> Prompt | None:
        return self.workflow.current_prompt

    def answer_prompt(self, answer: str | PromptAnswer) -> Prompt | None:
        if not self.suspended():
            raise NoPromptError()

        if answer == "cancel":
            self.cancel()
            return None

        self.workflow.answer_prompt(answer)
        self.advance()

    def skip_all(self):
        """Skips all remaining prompts, if they're skippable. If an un-skippable prompt is encountered, UnskippablePromptError is raised."""
        while (prompt := self.current_prompt) is not None:
            if "skip" not in prompt.options:
                msg = f"unskippable prompt {prompt.message!r} with options {prompt.options!r}"
                raise UnskippablePromptError(msg)
            self.answer_prompt("skip")


class NoPromptError(WorkflowError):
    """Attempted to answer a workflow prompt but there is no current prompt."""


class UnskippablePromptError(WorkflowError):
    """Attempted to skip a workflow prompt that is not skippable."""


class InvalidAnswerError(WorkflowError):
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
