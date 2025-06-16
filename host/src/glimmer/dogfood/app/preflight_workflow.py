# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
import re
from collections.abc import Generator, Mapping, Sequence
from dataclasses import dataclass
from itertools import zip_longest
from types import EllipsisType
from typing import Literal, Protocol, TypeIs, override

from glimmer.common.geometry import Vec2Like
from glimmer.dogfood.core import workflow


@dataclass(kw_only=True)
class Workflow:
    model: IModel

    async def run(self) -> None:
        self.model.set_context()

        await self.check_mechanical_home()
        self.model.set_mechanical_home_checked()

        await self.check_visual_home()
        self.model.set_visual_home_checked()

        await self.check_nozzles()
        self.model.set_nozzle_offsets_checked()

        await self.check_feeders()
        self.model.set_feeders_checked()

        await self.check_boards()
        self.model.set_boards_checked()

        await self.check_flight()

    __call__ = run

    async def check_mechanical_home(self):
        self.model.set_context()

        if not self.model.must_mechanical_home():
            return

        await self._prompt_continue(PromptMessage.ask_mechanical_home)
        await self.model.mechanical_home()

    async def check_visual_home(self):
        self.model.set_context()

        if not self.model.must_visual_home() and not await self._prompt_yes_skip(PromptMessage.ask_visual_home):
            return

        self.model.set_context(camera="top", jogger="head")

        while True:
            result = await self.model.visual_home()

            if not result:
                await self._prompt_retry(PromptMessage.retry_visual_home)
                continue

            if await self._prompt_confirm_retry(PromptMessage.confirm_visually_homed):
                break

    async def check_nozzles(self):
        self.model.set_context()

        if not await self._prompt_yes_skip(PromptMessage.ask_check_nozzle_offsets):
            return

        for nozzle in ("left", "right"):
            await self.check_nozzle_offset(nozzle)

    async def check_nozzle_offset(self, nozzle: NozzleName):
        self.model.set_context(nozzle=nozzle, camera="bottom", jogger=nozzle)

        while True:
            result = await self.model.calibrate_nozzle_offset(nozzle)

            if not result:
                await self._prompt_retry(PromptMessage.retry_calibrate_nozzle_offset)
                continue

            if await self._prompt_confirm_retry(PromptMessage.confirm_nozzle_offset):
                break

    async def check_feeders(self):
        self.model.set_context()

        await self.model.initialize_feeders()

        if not self.model.must_check_feeders() and not await self._prompt_yes_skip(PromptMessage.ask_check_feeders):
            return

        for feeder_name in self.model.get_feeders_to_check():
            await self.check_feeder(feeder_name)

    async def check_feeder(self, feeder_name: str):
        self.model.set_context(nozzle="left", feeder_name=feeder_name)

        while True:
            if await self.model.check_feeder_present(feeder_name):
                break

            await self._prompt_retry(PromptMessage.ask_feeder_not_present)

        has_pick_xyz = await self.model.check_feeder_has_pick_xyz(feeder_name)

        if has_pick_xyz:
            should_check = await self._prompt_yes_skip(PromptMessage.ask_check_feeder_location)
            if not should_check:
                return

            await self.model.move_to_feeder_pick_xyz(feeder_name)

        # TODO: Get the nozzle from the part config
        self.model.set_context(nozzle="left", jogger="left", jogger_z=True, feeder_name=feeder_name)
        await self._prompt_confirm(PromptMessage.confirm_feeder_location)

        await self.model.save_feeder_pick_xyz(feeder_name)

    async def check_boards(self):
        self.model.set_context()

        for board_name, fiducial_names in self.model.get_boards_and_fiducials_to_check().items():
            await self.check_board(board_name, fiducial_names)

    async def check_board(self, board_name: str, fiducial_names: Sequence[str]):
        self.model.set_context(board_name=board_name)

        should_check = await self._prompt_yes_skip(PromptMessage.ask_check_boards)

        if not should_check:
            await self.model.save_board_pose(board_name)
            return

        for fiducial_name in fiducial_names:
            self.model.set_context(board_name=board_name, fiducial_name=fiducial_name, jogger="head", camera="top")

            while True:
                result = await self.model.measure_board_fiducial(board_name, fiducial_name)

                if not result:
                    await self._prompt_retry(PromptMessage.retry_fiducial_location)
                    continue

                confirmed = await self._prompt_confirm_retry(PromptMessage.confirm_fiducial_location)
                if confirmed:
                    break

        await self.model.save_board_pose(board_name)

    async def check_flight(self):
        self.model.set_context()

        if await self._prompt_continue(PromptMessage.ask_start_flight):
            self.model.set_complete()
            return

        self.model.set_cancelled()

    async def _prompt(self, message: PromptMessage, options: PromptOptions) -> PromptAnswer | None:
        return await self.model.prompt(message, options)

    async def _prompt_bool(self, message: PromptMessage, options: PromptOptions, true_option: PromptOption):
        return await self._prompt(message, options) == true_option

    async def _prompt_continue(self, message: PromptMessage):
        return await self._prompt_bool(message, ("continue",), "continue")

    async def _prompt_confirm(self, message: PromptMessage):
        return await self._prompt_bool(message, ("confirm",), "confirm")

    async def _prompt_confirm_retry(self, message: PromptMessage):
        return await self._prompt_bool(message, ("retry", "confirm"), "confirm")

    async def _prompt_yes_skip(self, message: PromptMessage):
        return await self._prompt_bool(message, ("skip", "yes"), "yes")

    async def _prompt_retry(self, message: PromptMessage):
        return await self._prompt_bool(message, ("retry",), "retry")


@dataclass()
class Runner(workflow.Runner[Workflow, workflow.IEvent, workflow.HandlerAction]):
    def continue_until_prompt(self) -> Generator[workflow.HandlerAction]:
        yield from self.continue_until(lambda a: workflow.ishandleraction(a, name="prompt:suspend"))


class IModel(Protocol):
    async def prompt(self, message: PromptMessage, options: PromptOptions) -> PromptAnswer: ...

    def set_context(
        self,
        *,
        camera: CameraName | None = None,
        jogger: JoggerName | None = None,
        jogger_z: bool = False,
        nozzle: NozzleName | None = None,
        board_name: str | None = None,
        feeder_name: str | None = None,
        fiducial_name: str | None = None,
    ): ...
    def set_current_action(self, action: str): ...

    def set_mechanical_home_checked(self) -> None: ...
    def set_visual_home_checked(self) -> None: ...
    def set_nozzle_offsets_checked(self) -> None: ...
    def set_feeders_checked(self) -> None: ...
    def set_boards_checked(self) -> None: ...
    def set_complete(self) -> None: ...
    def set_cancelled(self) -> None: ...

    def get_boards_and_fiducials_to_check(self) -> Mapping[str, Sequence[str]]: ...
    def get_feeders_to_check(self) -> Sequence[str]: ...
    def must_mechanical_home(self) -> bool: ...
    def must_visual_home(self) -> bool: ...
    def must_check_feeders(self) -> bool: ...

    async def mechanical_home(self): ...
    async def visual_home(self) -> bool: ...
    async def calibrate_nozzle_offset(self, nozzle: str) -> bool: ...

    async def initialize_feeders(self) -> bool: ...
    async def check_feeder_present(self, feeder_name: str) -> bool: ...
    async def check_feeder_has_pick_xyz(self, feeder_name: str) -> bool: ...
    async def move_to_feeder_pick_xyz(self, feeder_name: str) -> None: ...
    async def save_feeder_pick_xyz(self, feeder_name: str) -> None: ...

    async def measure_board_fiducial(self, board_name: str, fiducial_reference: str) -> bool: ...
    async def save_board_pose(self, board_name: str) -> None: ...


class BaseModel(IModel):
    state: State

    @workflow.action
    @override
    def prompt(self, message: PromptMessage, options: PromptOptions) -> Generator[None, None, PromptAnswer | None]:
        self.state.prompt_options = options
        self.state.prompt_message = message

        yield

        return _check_answer_and_clear_prompt(self.state)

    def answer_prompt(self, answer: PromptAnswer | str):
        _check_and_set_prompt_answer(self.state, answer)

    @override
    def set_current_action(self, action: str | None):
        self.state.current_action = action

    @override
    def set_context(
        self,
        *,
        camera: CameraName | None = None,
        jogger: JoggerName | None = None,
        jogger_z: bool = False,
        nozzle: NozzleName | None = None,
        board_name: str | None = None,
        feeder_name: str | None = None,
        fiducial_name: str | None = None,
    ):
        self.state.current_camera = camera
        self.state.current_jogger = jogger
        self.state.current_jogger_z = jogger_z
        self.state.current_nozzle = nozzle
        self.state.current_board_name = board_name
        self.state.current_feeder_name = feeder_name
        self.state.current_fiducial_name = fiducial_name

    @override
    def set_mechanical_home_checked(self):
        self.state.mechanical_home_checked = True

    @override
    def set_visual_home_checked(self):
        self.state.visual_home_checked = True

    @override
    def set_nozzle_offsets_checked(self):
        self.state.nozzle_offsets_checked = True

    @override
    def set_feeders_checked(self):
        self.state.feeders_checked = True

    @override
    def set_boards_checked(self):
        self.state.boards_checked = True

    @override
    def set_complete(self):
        self.state.complete = True

    @override
    def set_cancelled(self):
        self.state.cancelled = True


@dataclass(kw_only=True)
class State:
    prompt_message: PromptMessage | None = None
    prompt_options: PromptOptions | None = None
    prompt_answer: PromptAnswer | None = None

    current_nozzle: NozzleName | None = None
    current_feeder_name: str | None = None
    current_board_name: str | None = None
    current_fiducial_name: str | None = None
    current_jogger: JoggerName | None = None
    current_jogger_z: bool = False
    current_camera: CameraName | None = None

    # TODO: This technically shouldn't be here, as the workflow nor the base model needs to know about these, however,
    # the activity's implementation of IModel does.
    current_action: str | None = None
    current_detection_error: str | None = None
    last_measurement_position: Vec2Like | None = None
    was_jogged: bool = False

    mechanical_home_checked: bool = False
    visual_home_checked: bool = False
    nozzle_offsets_checked: bool = False
    feeders_checked: bool = False
    boards_checked: bool = False
    complete: bool = False
    cancelled: bool = False


type NozzleName = Literal["left", "right"]
type JoggerName = Literal["left", "right", "head"]
type CameraName = Literal["top", "bottom"]
type PromptOption = Literal["cancel", "yes", "confirm", "skip", "retry", "continue"]
type PromptOptions = tuple[PromptOption, ...]
type PromptAnswer = PromptOption


class PromptMessage(enum.StrEnum):
    ask_mechanical_home = enum.auto()
    ask_visual_home = enum.auto()
    retry_visual_home = enum.auto()
    confirm_visually_homed = enum.auto()
    ask_check_nozzle_offsets = enum.auto()
    retry_calibrate_nozzle_offset = enum.auto()
    confirm_nozzle_offset = enum.auto()
    ask_check_feeders = enum.auto()
    ask_feeder_not_present = enum.auto()
    ask_check_feeder_location = enum.auto()
    confirm_feeder_location = enum.auto()
    ask_check_boards = enum.auto()
    ask_check_board_pose = enum.auto()
    retry_fiducial_location = enum.auto()
    confirm_fiducial_location = enum.auto()
    ask_start_flight = enum.auto()


class InvalidAnswerError(Exception):
    """Answer to workflow prompt is invalid."""


def _check_prompt_answer(
    answer: PromptAnswer | str | None, *, message: PromptMessage | None, options: PromptOptions | None
) -> TypeIs[PromptAnswer]:
    if message is None:
        msg = "No prompt to answer"
        raise InvalidAnswerError(msg)

    if not options:
        msg = "No valid options"
        raise InvalidAnswerError(msg)

    if answer is None:
        msg = "Expected an answer, got None"
        raise InvalidAnswerError(msg)

    if answer not in options:
        msg = f"Invalid answer {answer!r} for prompt {message!r}, expected one of {', '.join(options)}"
        raise InvalidAnswerError(msg)

    return True


def _check_and_set_prompt_answer(state: State, answer: PromptAnswer | str):
    if not _check_prompt_answer(answer, message=state.prompt_message, options=state.prompt_options):
        raise AssertionError()
    state.prompt_answer = answer


def _check_answer_and_clear_prompt(state: State):
    answer = state.prompt_answer

    if not _check_prompt_answer(answer, message=state.prompt_message, options=state.prompt_options):
        raise AssertionError()

    state.prompt_message = None
    state.prompt_options = None
    state.prompt_answer = None

    return answer


def assert_prompt(
    state: State,
    match_message: PromptMessage | str,
    match_options: tuple[PromptOption | str | EllipsisType, ...] = (),
    match_context: dict[str, str | EllipsisType] | None = None,
) -> None:
    __tracebackhide__ = True

    assert state.prompt_message is not None, "expected prompt, got None"
    message, options = state.prompt_message, state.prompt_options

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

    if match_context:
        for key, match_value in match_context.items():
            assert hasattr(state, key), f"state does not have a property named {key!r}"
            value = getattr(state, key)

            if match_value is ...:
                assert value is not None, f"expected {key} to not be None"
                continue

            assert value == match_value, f"expected {key} to be {match_value!r}, got {value!r}"
