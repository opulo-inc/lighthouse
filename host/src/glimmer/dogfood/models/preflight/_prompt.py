# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Generic, reusable prompt model for workflows."""
# TODO: Move this into dogfood.core.workflow?

from __future__ import annotations

import re
from dataclasses import dataclass, field
from itertools import zip_longest
from types import EllipsisType
from typing import Protocol, TypeIs, override

from glimmer.dogfood.core import workflow


class InvalidAnswerError(Exception):
    """Answer to workflow prompt is invalid."""


type Options = tuple[str, ...]


# TODO: Make this immutable
@dataclass(kw_only=True)
class State:
    message: str | None = None
    options: Options | None = None
    answer: str | None = None


class IPrompt(Protocol):
    async def prompt(self, message: str, options: Options) -> str: ...

    async def bool(self, message: str, options: Options, true_option: str) -> bool:
        return await self.prompt(message, options) == true_option


@dataclass(kw_only=True)
class Prompt(IPrompt):
    state: State = field(default_factory=State, init=False, repr=True)

    @workflow.action
    @override
    def prompt(self, message: str, options: Options):
        self.state.options = options
        self.state.message = message

        yield

        return self._check_answer_and_clear_prompt()

    def answer(self, answer: str):
        self._check_and_set_prompt_answer(answer)

    def _check_and_set_prompt_answer(self, answer: str):
        if not self._check_prompt_answer(answer):
            raise AssertionError()
        self.state.answer = answer

    def _check_prompt_answer(self, answer: str | None) -> TypeIs[str]:
        if self.state.message is None:
            msg = "No prompt to answer"
            raise InvalidAnswerError(msg)

        if not self.state.options:
            msg = "No valid options"
            raise InvalidAnswerError(msg)

        if answer is None:
            msg = "Expected an answer, got None"
            raise InvalidAnswerError(msg)

        if answer not in self.state.options:
            msg = f"Invalid answer {answer!r} for prompt {self.state.message!r}, expected one of {', '.join(self.state.options)}"
            raise InvalidAnswerError(msg)

        return True

    def _check_answer_and_clear_prompt(self):
        answer = self.state.answer

        if not self._check_prompt_answer(answer):
            raise AssertionError()

        self.state.message = None
        self.state.options = None
        self.state.answer = None

        return answer


def assert_prompt(
    state: State,
    match_message: str,
    match_options: tuple[str | EllipsisType, ...] = (),
) -> None:
    __tracebackhide__ = True

    assert state.message is not None, "expected prompt, got None"
    message, options = state.message, state.options

    assert message == match_message, f"prompt message {message!r} did not match {match_message!r}"

    if match_options:
        options_message_common = f"expected options to be {match_options!r}, got {options!r}"

        assert options, f"{options_message_common}, actual is empty"

        for n, (match_option, option) in enumerate(zip_longest(match_options, options)):
            if match_option is ...:
                break

            assert match_option is not None, f"{options_message_common}, expected is shorter"
            assert option is not None, f"{options_message_common}, expected is longer"
            assert re.search(match_option, option), (
                f"{options_message_common}, expected options[{n}] to be {match_option!r} but got {option!r}"
            )
