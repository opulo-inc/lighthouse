# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import re
from dataclasses import dataclass, field
from itertools import zip_longest
from types import EllipsisType
from typing import Protocol

from glimmer.common.aio.suspend_resume import SuspendResumeHelper

from .job import JobConfig


class IPreflightWorkflowActions(Protocol):
    async def prompt(self, message: str, options: tuple[str, ...]) -> str:
        """Prompt the user with a message and options, returning the selected option."""
        ...

    def mechanical_home(self): ...
    def visual_home(self): ...
    def calibrate_nozzle_offset(self, nozzle: str): ...
    def calibrate_fiducial(self, board: str, reference: str): ...


@dataclass
class PreflightWorkflow:
    job_config: JobConfig
    actions: IPreflightWorkflowActions
    must_mechanical_home: bool = False
    must_visual_home: bool = False
    visual_home_checked: bool = False
    nozzle_offsets_checked: bool = False
    feeders_checked: bool = False
    board_poses_checked: bool = False

    # TODO: This should be an enum or a least a fully fleshed type.
    state: tuple[str, ...] | str = "not_started"

    async def _prompt_yes_skip_or_cancel(self, message: str):
        # TODO: Handle cancel?
        return await self.actions.prompt(message, ("yes", "skip", "cancel")) == "yes"

    async def _prompt_yes_retry_or_cancel(self, message: str):
        # TODO: Handle cancel?
        return await self.actions.prompt(message, ("yes", "retry", "cancel")) == "yes"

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

        # TODO: Implement feeder check
        if await self._prompt_yes_skip_or_cancel("Check feeders?"):
            pass

        if await self._prompt_yes_skip_or_cancel("Check board poses?"):
            for board_name, board_config in self.job_config.boards.items():
                self.state = ("checking_boards", board_name)

                if not await self._prompt_yes_skip_or_cancel(f"Check {board_name} pose?"):
                    continue

                fiducials = board_config.fiducials()

                for fiducial in fiducials:
                    while True:
                        self.state = ("checking_fiducial", board_name, fiducial.info.reference)

                        self.actions.calibrate_fiducial(board_name, fiducial.info.reference)

                        if await self._prompt_yes_skip_or_cancel(f"Is {fiducial.info.reference} centered?"):
                            break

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
