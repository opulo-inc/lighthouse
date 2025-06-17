# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Protocol

from ._prompt import IPrompt
from .types import NozzleName, PromptMessage

M = PromptMessage


@dataclass(kw_only=True)
class Workflow:
    prompt: IPrompt
    actions: IActions
    p: _PromptHelper = field(init=False, repr=False)

    def __post_init__(self):
        self.p = _PromptHelper(prompt=self.prompt)

    async def run(self) -> None:
        await self.check_mechanical_home()
        await self.check_visual_home()
        await self.check_nozzles()
        await self.check_feeders()
        await self.check_boards()
        await self.check_flight()

    __call__ = run

    async def check_mechanical_home(self):
        if not self.actions.must_mechanical_home():
            await self.actions.on_mechanical_home_checked(skipped=True)
            return

        await self.p.continue_(M.ask_mechanical_home)
        await self.actions.mechanical_home()
        await self.actions.on_mechanical_home_checked(skipped=False)

    async def check_visual_home(self):
        if not self.actions.must_visual_home() and not await self.p.yes_or_skip(M.ask_visual_home):
            await self.actions.on_visual_home_checked(skipped=True)
            return

        while True:
            result = await self.actions.visual_home()

            if not result:
                await self.p.retry(M.retry_visual_home)
                continue

            if await self.p.confirm_or_retry(M.confirm_visually_homed):
                break

        await self.actions.on_visual_home_checked(skipped=False)

    async def check_nozzles(self):
        if not await self.p.yes_or_skip(M.ask_check_nozzle_offsets):
            await self.actions.on_nozzles_checked(skipped=True)
            return

        for nozzle in ("left", "right"):
            await self.check_nozzle_offset(nozzle)

        await self.actions.on_nozzles_checked(skipped=False)

    async def check_nozzle_offset(self, nozzle: NozzleName):
        await self.actions.set_prompt_context(nozzle=nozzle)

        while True:
            result = await self.actions.calibrate_nozzle_offset(nozzle)

            if not result:
                await self.p.retry(M.retry_calibrate_nozzle_offset)
                continue

            if await self.p.confirm_or_retry(M.confirm_nozzle_offset):
                break

        await self.actions.on_nozzle_offset_checked(nozzle=nozzle, skipped=False)

    async def check_feeders(self):
        await self.actions.initialize_feeders()

        if not self.actions.must_check_feeders() and not await self.p.yes_or_skip(M.ask_check_feeders):
            await self.actions.on_feeders_checked(skipped=True)
            return

        for feeder_name in self.actions.get_feeders_to_check():
            await self.check_feeder(feeder_name)

        await self.actions.on_feeders_checked(skipped=False)

    async def check_feeder(self, feeder_name: str):
        await self.actions.set_prompt_context(feeder_name=feeder_name)

        while True:
            if await self.actions.check_feeder_present(feeder_name):
                break

            await self.p.retry(M.ask_feeder_not_present)

        has_pick_xyz = await self.actions.check_feeder_has_pick_xyz(feeder_name)

        if has_pick_xyz:
            should_check = await self.p.yes_or_skip(M.ask_check_feeder_location)
            if not should_check:
                await self.actions.on_feeder_checked(feeder_name=feeder_name, skipped=True)
                return

            await self.actions.move_to_feeder_pick_xyz(feeder_name)

        await self.p.confirm(M.confirm_feeder_location)

        await self.actions.save_feeder_pick_xyz(feeder_name)
        await self.actions.on_feeder_checked(feeder_name=feeder_name, skipped=False)

    async def check_boards(self):
        # TODO: This should make a distinction between boards that need to be checked and those that can be optionally checked.
        for board_name, fiducial_names in self.actions.get_boards_and_fiducials_to_check().items():
            await self.check_board(board_name, fiducial_names)

        await self.actions.on_boards_checked(skipped=False)

    async def check_board(self, board_name: str, fiducial_names: Sequence[str]):
        await self.actions.set_prompt_context(board_name=board_name)

        should_check = await self.p.yes_or_skip(M.ask_check_board_pose)

        if not should_check:
            await self.actions.save_board_pose(board_name)
            await self.actions.on_board_checked(board_name=board_name, skipped=True)
            return

        for fiducial_name in fiducial_names:
            await self.actions.set_prompt_context(board_name=board_name, fiducial_name=fiducial_name)

            while True:
                result = await self.actions.measure_board_fiducial(board_name, fiducial_name)

                if not result:
                    await self.p.retry(M.retry_fiducial_location)
                    continue

                confirmed = await self.p.confirm_or_retry(M.confirm_fiducial_location)
                if confirmed:
                    break

        await self.actions.save_board_pose(board_name)
        await self.actions.on_board_checked(board_name=board_name, skipped=False)

    async def check_flight(self):
        continue_ = await self.p.continue_(M.ask_start_flight)
        await self.actions.on_flight_checked(continue_=continue_)


class IActions(Protocol):
    def get_boards_and_fiducials_to_check(self) -> Mapping[str, Sequence[str]]: ...
    def get_feeders_to_check(self) -> Sequence[str]: ...
    def must_mechanical_home(self) -> bool: ...
    def must_visual_home(self) -> bool: ...
    def must_check_feeders(self) -> bool: ...

    # TODO: Consider moving this into Prompt, possibly as a generic?
    async def set_prompt_context(
        self,
        nozzle: str | None = None,
        board_name: str | None = None,
        feeder_name: str | None = None,
        fiducial_name: str | None = None,
    ) -> None: ...
    async def on_mechanical_home_checked(self, *, skipped: bool) -> None: ...
    async def on_visual_home_checked(self, *, skipped: bool) -> None: ...
    async def on_nozzle_offset_checked(self, *, nozzle: NozzleName, skipped: bool) -> None: ...
    async def on_nozzles_checked(self, *, skipped: bool) -> None: ...
    async def on_feeder_checked(self, *, feeder_name: str, skipped: bool) -> None: ...
    async def on_feeders_checked(self, *, skipped: bool) -> None: ...
    async def on_board_checked(self, *, board_name: str, skipped: bool) -> None: ...
    async def on_boards_checked(self, *, skipped: bool) -> None: ...
    async def on_flight_checked(self, *, continue_: bool) -> None: ...

    async def mechanical_home(self): ...
    async def visual_home(self) -> bool: ...
    async def calibrate_nozzle_offset(self, nozzle: NozzleName) -> bool: ...

    async def initialize_feeders(self) -> bool: ...
    async def check_feeder_present(self, feeder_name: str) -> bool: ...
    async def check_feeder_has_pick_xyz(self, feeder_name: str) -> bool: ...
    async def move_to_feeder_pick_xyz(self, feeder_name: str) -> None: ...
    async def save_feeder_pick_xyz(self, feeder_name: str) -> None: ...

    async def measure_board_fiducial(self, board_name: str, fiducial_reference: str) -> bool: ...
    async def save_board_pose(self, board_name: str) -> None: ...


@dataclass(kw_only=True, frozen=True)
class _PromptHelper:
    prompt: IPrompt

    async def continue_(self, message: PromptMessage):
        return await self.prompt.bool(message, ("continue",), "continue")

    async def confirm(self, message: PromptMessage):
        return await self.prompt.bool(message, ("confirm",), "confirm")

    async def confirm_or_retry(self, message: PromptMessage):
        return await self.prompt.bool(message, ("retry", "confirm"), "confirm")

    async def yes_or_skip(self, message: PromptMessage):
        return await self.prompt.bool(message, ("skip", "yes"), "yes")

    async def retry(self, message: PromptMessage):
        return await self.prompt.bool(message, ("retry",), "retry")
