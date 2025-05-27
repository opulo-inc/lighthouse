# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# TODO: This is currently using a rather cheeky/clever way to express the "workflow", we might want to revisit this
# at some point.
#
# The core challenge with these kind of flows is that they often need to pause and wait for some external event to
# continue- like asking the user if they want to continue or cancel, or asking the user to fill in some data, or
# waiting for some long-running process to complete.
#
# Ultimately we want an interface that kind of looks like this:
#
#   workflow = SomeWorkflow()
#   prompt = workflow.run_until_blocked()
#
#   # prompt the user, wait for the user to respond or complete some action, then, later:
#   workflow.continue(response)
#
#   # repeat until workflow is done.
#   ...
#
# Such an interface makes it easy to use the workflow in the context of a larger app and to test. This is essentially
# using the concept of an explicit "continuation", and continuations and flows can be implemented in a variety of ways.
#
# This approach currently works by (mis)using async/await as sugar over bare generator-based coroutines to get explicit
# *continuations*. That's a lot of fancy words, but basically instead of something like:
#
#   def workflow():
#       do_thing()
#       reply = (yield "do you want to continue?", "yes", "no")
#       if reply == "no":
#           return
#       ...
#
# We can write:
#
#   async def workflow(prompt):
#       do_thing()
#       reply = await prompt("do you want to continue?", "yes", "no")
#       if reply == "no":
#           return
#       ...
#
# This is neat because it lets us express the flow without resorting to splitting the logic over multiple "step" methods
# or "state" classes. It's less neat because it's subverting expections that `async/await` brings - these aren't *true*
# asyncio tasks, they're only expected to truly wait on explicit continuation points so you shouldn't use things like
# `asyncio.sleep()`. Cleanup is also messy since `asyncio.Loop` and `asyncio.Task` have very specific expections about
# how execution should work.
#
# This messiness is why this novella of a comment exists and why `PreflightWorkflowRunner` exists. I've tried to keep
# the less wholesome stuff in there and leave `PreflightWorkflow` clean of the runtime shenanigans so that we could, at
# a later point, more easily move to a different way of expressing this without too much pain.
#
# I am sorry.


from __future__ import annotations

import enum
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from itertools import zip_longest
from types import EllipsisType
from typing import Literal, Protocol

from glimmer.common.aio.suspend_resume import SuspendResumeHelper


@dataclass(kw_only=True)
class PreflightWorkflow:
    actions: IActions

    boards_and_fiducials_to_check: Mapping[str, Sequence[str]] = field(default_factory=dict)
    feeders_to_check: Sequence[str] = field(default_factory=tuple)
    must_mechanical_home: bool = False
    must_visual_home: bool = False
    must_check_feeders: bool = False

    visual_home_checked: bool = False
    nozzle_offsets_checked: bool = False
    board_poses_checked: bool = False
    feeders_checked: set[str] = field(default_factory=set)

    # TODO: This should be an enum or a least a fully fleshed type.
    state: tuple[str, ...] | str = "not_started"

    async def run(self, prompt_fn: _PromptFn):
        self.state = "running"
        prompter = _Prompter(prompt_fn)

        if self.must_mechanical_home:
            await prompter.prompt_continue(PromptMessage.ask_physical_home)
            self.state = "running_physical_home"
            self.actions.mechanical_home()
            self.must_visual_home = True

        if self.must_visual_home or await prompter.prompt_yes_skip(PromptMessage.ask_visual_home):
            self.state = "checking_visual_home"

            while True:
                self.actions.visual_home()
                if await prompter.prompt_yes_skip(PromptMessage.confirm_visually_homed):
                    break

        if await prompter.prompt_yes_skip(PromptMessage.ask_check_nozzle_offsets):
            for nozzle in ("left", "right"):
                while True:
                    self.state = ("checking_nozzle_offsets", nozzle)

                    self.actions.calibrate_nozzle_offset(nozzle)

                    confirmed = await prompter.prompt_yes_retry(PromptMessage.confirm_nozzle_offset, nozzle=nozzle)

                    if confirmed:
                        break

        if self.must_check_feeders or await prompter.prompt_yes_skip(PromptMessage.ask_check_feeders):
            for feeder_name in self.feeders_to_check:
                self.state = ("checking_feeder", feeder_name)

                while True:
                    if self.actions.check_feeder_present(feeder_name):
                        break

                    await prompter.prompt_retry(PromptMessage.ask_feeder_not_present, feeder_name=feeder_name)

                has_pick_xyz = self.actions.check_feeder_has_pick_xyz(feeder_name)

                if has_pick_xyz:
                    should_check = await prompter.prompt_yes_skip(
                        PromptMessage.ask_check_feeder_location, feeder_name=feeder_name
                    )
                    if not should_check:
                        continue

                    self.actions.move_to_feeder_pick_xyz(feeder_name)

                await prompter.prompt_continue(PromptMessage.confirm_feeder_location, feeder_name=feeder_name)

                self.actions.save_feeder_pick_xyz(feeder_name)

                self.feeders_checked.add(feeder_name)

        for board_name, fiducial_names in self.boards_and_fiducials_to_check.items():
            self.state = ("checking_board", board_name)

            should_check = await prompter.prompt_yes_skip(PromptMessage.ask_check_boards, board_name=board_name)

            if not should_check:
                self.actions.save_board_pose(board_name)
                continue

            for fiducial_name in fiducial_names:
                while True:
                    self.state = ("checking_fiducial", board_name, fiducial_name)

                    self.actions.measure_board_fiducial(board_name, fiducial_name)

                    confirmed = await prompter.prompt_yes_retry(
                        PromptMessage.confirm_fiducial_location,
                        board_name=board_name,
                        fiducial_name=fiducial_name,
                    )
                    if confirmed:
                        break

            self.actions.save_board_pose(board_name)

        self.state = "done"


class IActions(Protocol):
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


class _PromptFn(Protocol):
    async def __call__(self, prompt: Prompt) -> PromptAnswer: ...


@dataclass
class _Prompter:
    prompt_fn: _PromptFn

    async def prompt(self, message: PromptMessage, options: PromptOptions, **context: str) -> PromptAnswer:
        return await self.prompt_fn(Prompt(message, options, context))

    async def prompt_bool(
        self, message: PromptMessage, options: PromptOptions, true_option: PromptOption, **context: str
    ):
        return await self.prompt(message, options, **context) == true_option

    async def prompt_continue(self, message: PromptMessage, **context: str):
        return await self.prompt_bool(message, ("continue",), "continue", **context)

    async def prompt_yes_skip(self, message: PromptMessage, **context: str):
        return await self.prompt_bool(message, ("yes", "skip"), "yes", **context)

    async def prompt_yes_retry(self, message: PromptMessage, **context: str):
        return await self.prompt_bool(message, ("yes", "retry"), "yes", **context)

    async def prompt_retry(self, message: PromptMessage, **context: str):
        return await self.prompt_bool(message, ("retry",), "retry", **context)


@dataclass
class PreflightWorkflowRunner:
    suspend_resume: SuspendResumeHelper[Prompt, PromptAnswer] = field(
        default_factory=SuspendResumeHelper[Prompt, PromptAnswer]
    )

    @property
    def current_prompt(self) -> Prompt | None:
        if self.is_complete() or self.is_cancelled():
            return None
        return self.suspend_resume.last_suspend_value(default=None)

    def start(self, workflow: PreflightWorkflow) -> Prompt | None:
        self.suspend_resume.create_task(workflow.run(self._prompt_fn), loop="new")
        return self.advance()

    async def _prompt_fn(self, prompt: Prompt) -> PromptAnswer:
        answer = await self.suspend_resume.suspend(prompt)
        return answer

    def advance(self) -> Prompt | None:
        return self.suspend_resume.run_until_suspend(default=None)

    def answer_prompt(self, answer: str | PromptAnswer) -> Prompt | None:
        # TODO: Check options? Check to make sure it's actually suspended?
        if (current_prompt := self.current_prompt) is None:
            raise NoPromptError()

        if answer == "cancel":
            self.cancel()
            return None

        if answer not in current_prompt.options:
            raise InvalidAnswerError()

        self.suspend_resume.resume(answer)
        self.advance()

    def skip_all(self):
        """Skips all remaining prompts, if they're skippable. If an un-skippable prompt is encountered, UnskippablePromptError is raised."""
        while (prompt := self.current_prompt) is not None:
            if "skip" not in prompt.options:
                msg = f"unskippable prompt {prompt.message!r} with options {prompt.options!r}"
                raise UnskippablePromptError(msg)
            self.answer_prompt("skip")

    def assert_prompt(self, match_message: str, match_options: tuple[str | EllipsisType, ...] = ()):
        try:
            assert_prompt(self.current_prompt, match_message, match_options)
        except AssertionError:
            self.cancel()  # NOTE: See note below about cancel()

    # TODO: Shutting down without calling cancel() will result in a `Task was destroyed but it is pending` warning,
    # though trying to call `self.suspend_resume.cancel()` in `__del__` will result in some really weird behavior and
    # a `RuntimeError: cannot reuse already awaited coroutine`. We *are* abusing asyncio for this so weirdness is
    # expected. A proper fix would either to have some way to make sure `cancel()` is called by the user or to stop
    # abusing asyncio and instead make a limited coroutine scheduler that can be used to run the workflow.
    def cancel(self):
        self.suspend_resume.cancel()

    def is_done(self):
        return self.suspend_resume.is_done()

    def is_complete(self):
        return self.suspend_resume.is_complete()

    def is_cancelled(self):
        return self.suspend_resume.is_cancelled()


class WorkflowError(Exception):
    """Base class for workflow errors."""

    def __init__(self, msg: str | None = None, *args):
        if msg is None:
            msg = self.__doc__
        super().__init__(msg, *args)


class NoPromptError(Exception):
    """Attempted to answer a workflow prompt but there is no current prompt."""


class UnskippablePromptError(Exception):
    """Attempted to skip a workflow prompt that is not skippable."""


class InvalidAnswerError(Exception):
    """Answer workflow prompt is invalid."""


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
