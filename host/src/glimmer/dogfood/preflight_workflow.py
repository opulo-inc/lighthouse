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

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from itertools import zip_longest
from types import EllipsisType
from typing import Protocol

from glimmer.common.aio.suspend_resume import SuspendResumeHelper


class IPreflightWorkflowActions(Protocol):
    async def prompt(self, message: str, options: tuple[str, ...]) -> str:
        """Prompt the user with a message and options, returning the selected option."""
        ...

    def mechanical_home(self): ...
    def visual_home(self): ...
    def calibrate_nozzle_offset(self, nozzle: str): ...

    def check_feeder_present(self, feeder_name: str) -> bool: ...
    def check_feeder_has_pick_xyz(self, feeder_name: str) -> bool: ...
    def move_to_feeder_pick_xyz(self, feeder_name: str): ...
    def save_feeder_pick_xyz(self, feeder_name: str): ...

    def measure_board_fiducial(self, board_name: str, fiducial_reference: str): ...
    def save_board_pose(self, board_name: str): ...


@dataclass(kw_only=True)
class PreflightWorkflow:
    actions: IPreflightWorkflowActions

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

    async def _prompt_yes_skip_or_cancel(self, message: str):
        # TODO: Handle cancel?
        return await self.actions.prompt(message, ("yes", "skip", "cancel")) == "yes"

    async def _prompt_yes_retry_or_cancel(self, message: str):
        # TODO: Handle cancel?
        return await self.actions.prompt(message, ("yes", "retry", "cancel")) == "yes"

    async def _prompt_retry_or_cancel(self, message: str):
        # TODO: Handle cancel?
        return await self.actions.prompt(message, ("retry", "cancel")) == "yes"

    async def _prompt_continue_skip_or_cancel(self, message: str):
        # TODO: Handle cancel?
        return await self.actions.prompt(message, ("continue", "skip", "cancel")) == "continue"

    async def _prompt_continue_or_cancel(self, message: str):
        # TODO: Handle cancel?
        return await self.actions.prompt(message, ("continue", "cancel")) == "continue"

    async def run(self):
        self.state = "running"

        if self.must_mechanical_home and await self._prompt_continue_or_cancel(
            "The machine needs to home the X, Y, & Z axes. Please ensure the Z axis is centered before continuing."
        ):
            self.state = "running_physical_home"
            self.actions.mechanical_home()
            self.must_visual_home = True

        if self.must_visual_home or await self._prompt_yes_skip_or_cancel("Check visual home?"):
            self.state = "checking_visual_home"

            while True:
                self.actions.visual_home()
                if await self._prompt_yes_skip_or_cancel("Did visual home succeed?"):
                    break

        if await self._prompt_yes_skip_or_cancel("Check nozzle offsets?"):
            for nozzle in ("left", "right"):
                while True:
                    self.state = ("checking_nozzle_offsets", nozzle)

                    self.actions.calibrate_nozzle_offset(nozzle)

                    if await self._prompt_yes_retry_or_cancel(f"Is {nozzle} nozzle centered?"):
                        break

        if self.must_check_feeders or await self._prompt_yes_skip_or_cancel("Check feeders?"):
            for feeder_name in self.feeders_to_check:
                self.state = ("checking_feeder", feeder_name)

                while True:
                    if self.actions.check_feeder_present(feeder_name):
                        break

                    await self._prompt_retry_or_cancel(f"Feeder {feeder_name} is not present, retry?")

                has_pick_xyz = self.actions.check_feeder_has_pick_xyz(feeder_name)

                if has_pick_xyz:
                    if not await self._prompt_yes_skip_or_cancel(f"Check {feeder_name} pick location?"):
                        continue
                    self.actions.move_to_feeder_pick_xyz(feeder_name)

                await self._prompt_continue_or_cancel(f"Jog to set the pick location for {feeder_name}")

                self.actions.save_feeder_pick_xyz(feeder_name)

                self.feeders_checked.add(feeder_name)

        for board_name, fiducial_names in self.boards_and_fiducials_to_check.items():
            self.state = ("checking_board", board_name)

            if not await self._prompt_yes_skip_or_cancel(f"Check {board_name} board pose?"):
                self.actions.save_board_pose(board_name)
                continue

            for fiducial_name in fiducial_names:
                while True:
                    self.state = ("checking_fiducial", board_name, fiducial_name)

                    self.actions.measure_board_fiducial(board_name, fiducial_name)

                    if await self._prompt_yes_skip_or_cancel(f"Is {board_name}:{fiducial_name} centered?"):
                        break

            self.actions.save_board_pose(board_name)

        self.state = "done"


type PromptOptions = tuple[str, ...]
type Prompt = tuple[str, PromptOptions]
type Answer = str


@dataclass
class PreflightWorkflowRunner:
    suspend_resume: SuspendResumeHelper[Prompt, Answer] = field(default_factory=SuspendResumeHelper[Prompt, Answer])

    async def prompt(self, message: str, options: PromptOptions) -> str:
        answer = await self.suspend_resume.suspend((message, options))
        return answer

    @property
    def current_prompt(self) -> Prompt | None:
        if self.is_complete() or self.was_cancelled():
            return None
        return self.suspend_resume.last_suspend_value(default=None)

    def start(self, workflow: PreflightWorkflow) -> Prompt | None:
        self.suspend_resume.create_task(workflow.run())
        return self.advance()

    def advance(self) -> Prompt | None:
        return self.suspend_resume.run_until_suspend(default=None)

    def answer_prompt(self, answer: Answer) -> Prompt | None:
        # TODO: Check options? Check to make sure it's actually suspended?
        self.suspend_resume.resume(answer)
        self.advance()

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

    def is_complete(self):
        task = self.suspend_resume.task
        return task is not None and task.done() and not task.cancelled() and not task.exception()

    def was_cancelled(self):
        return self.suspend_resume.task is not None and self.suspend_resume.task.cancelled()


def assert_prompt(
    prompt: Prompt | None, match_message: str, match_options: tuple[str | EllipsisType, ...] = ()
) -> None:
    assert prompt is not None, "expected prompt, got None"
    message, options = prompt

    assert re.search(match_message, message), f"prompt message {message!r} did not match {match_message!r}"

    if not match_options:
        return

    options_message_common = f"expected options to be {match_options!r}, got {options!r}"

    for match_option, option in zip_longest(match_options, options):
        if match_option is ...:
            break

        assert match_option is not None, f"{options_message_common}, expected is shorter"
        assert option is not None, f"{options_message_common}, expected is longer"
        assert re.search(match_option, option), (
            f"{options_message_common}, option {option!r} did not match {match_option!r}"
        )
