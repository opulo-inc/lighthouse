# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal, Protocol, cast

from .types import BoardToCheck, FeederToCheck, FiducialToCheck, IPrompt, NozzleName, NozzleToCheck
from .types import PromptMessage as M


@dataclass(kw_only=True)
class WorkflowSteps:
    prompt: IPrompt
    actions: IActions
    p: _PromptHelper = field(init=False, repr=False)

    def __post_init__(self):
        self.p = _PromptHelper(prompt=self.prompt)

    async def run(self) -> None:
        await self.check_mechanical_home()
        await self.check_visual_home()

        if await self.check_primary_nozzle():
            await self.check_bottom_camera()
            await self.check_other_nozzles()

        await self.check_feeders()
        await self.check_boards()
        await self.review()

    __call__ = run

    async def check_mechanical_home(self):
        await self.actions.on_start_check_mechanical_home()

        if self.actions.must_mechanical_home():
            continue_ = await self.p.continue_(M.ask_mechanical_home)
        else:
            continue_ = await self.p.yes_or_skip(M.ask_redo_mechanical_home)

        if not continue_:
            await self.actions.on_finish_check_mechanical_home(skipped=True)
            return

        await self.actions.mechanical_home()
        await self.actions.on_finish_check_mechanical_home(skipped=False)

    async def check_visual_home(self):
        await self.actions.on_start_check_visual_home()

        if not self.actions.must_visual_home() and not await self.p.yes_or_skip(M.ask_visual_home):
            await self.actions.on_finish_check_visual_home(skipped=True)
            return

        while True:
            result = await self.actions.visual_home()

            if not result:
                await self.p.retry(M.retry_visual_home)
                continue

            if await self.p.confirm_or_retry(M.confirm_visually_homed):
                break

        await self.actions.on_finish_check_visual_home(skipped=False)

    async def check_primary_nozzle(self):
        await self.actions.on_start_check_primary_nozzle()

        if not await self.p.yes_or_skip(M.ask_check_primary_nozzle_offset):
            await self.actions.on_finish_check_primary_nozzle(skipped=True)
            return False

        await self.check_nozzle_offset(self.actions.primary_nozzle_to_check())

        await self.actions.on_finish_check_primary_nozzle(skipped=False)

        return True

    async def check_bottom_camera(self):
        await self.actions.on_start_check_bottom_camera()

        if not await self.p.yes_or_skip(M.ask_check_bottom_camera):
            await self.actions.on_finish_check_bottom_camera(skipped=True)
            return

        await self.actions.calibrate_bottom_camera_position()

        await self.actions.on_finish_check_bottom_camera(skipped=False)

    async def check_other_nozzles(self):
        await self.actions.on_start_check_other_nozzles()

        if not await self.p.yes_or_skip(M.ask_check_other_nozzle_offsets):
            await self.actions.on_finish_check_other_nozzles(skipped=True)
            return

        for nozzle in self.actions.other_nozzles_to_check().values():
            await self.check_nozzle_offset(nozzle)

        await self.actions.on_finish_check_other_nozzles(skipped=False)

    async def check_nozzle_offset(self, nozzle: NozzleToCheck):
        await self.actions.on_start_check_nozzle(nozzle=nozzle)

        # Visual calibration
        while True:
            result = await self.actions.calibrate_nozzle_offset(nozzle)

            if not result:
                await self.p.retry(M.retry_calibrate_nozzle_offset)
                continue

            if await self.p.confirm_or_retry(M.confirm_nozzle_calibration):
                break

        # Checking against the homing fiducial/datum board.
        await self.actions.move_nozzle_to_datum(nozzle)
        await self.p.confirm(M.confirm_nozzle_on_datum)

        await self.actions.save_nozzle_offset(nozzle)

        await self.actions.on_finish_check_nozzle(nozzle=nozzle, skipped=False)

    async def check_feeders(self):
        await self.actions.on_start_check_feeders()

        feeders = self.actions.feeders_to_check()
        must_check_feeders = any(feeder.must_check() for feeder in feeders.values())

        if not must_check_feeders and not await self.p.yes_or_skip(M.ask_check_feeders):
            await self.actions.on_finish_check_feeders(skipped=True)
            return

        for feeder in self.actions.feeders_to_check().values():
            await self.check_feeder(feeder)

        await self.actions.on_finish_check_feeders(skipped=False)

    async def check_feeder(self, feeder: FeederToCheck):
        await self.actions.on_start_check_feeder(feeder)

        while True:
            if await self.actions.refresh_feeder_present(feeder):
                break

            await self.p.retry(M.ask_feeder_not_present)

        if feeder.pick_xyz is not None:
            should_check = await self.p.yes_or_skip(M.ask_check_feeder_location)
            if not should_check:
                await self.actions.on_finish_check_feeder(feeder, skipped=True)
                return

            await self.actions.move_to_feeder_pick_xyz(feeder)

        await self.p.confirm(M.confirm_feeder_location)

        await self.actions.save_feeder_pick_xyz(feeder)

        await self.actions.on_finish_check_feeder(feeder, skipped=False)

    async def check_boards(self):
        await self.actions.on_start_check_boards()

        # TODO: This should make a distinction between boards that need to be checked and those that can be optionally checked.
        for board in self.actions.boards_to_check().values():
            await self.check_board(board)

        await self.actions.on_finish_check_boards(skipped=False)

    async def check_board(self, board: BoardToCheck):
        await self.actions.on_start_check_board(board)

        should_check = await self.p.yes_or_skip(M.ask_check_board_pose)

        if not should_check:
            await self.actions.save_board_pose(board)
            await self.actions.on_finish_check_board(board, skipped=True)
            return

        for fiducial in board.fiducials.values():
            await self.check_fiducial(fiducial)

        await self.actions.save_board_pose(board)
        await self.actions.on_finish_check_board(board)

    async def check_fiducial(self, fiducial: FiducialToCheck):
        await self.actions.on_start_check_fiducial(fiducial)

        while True:
            result = await self.actions.measure_board_fiducial(fiducial)

            if not result:
                resp = await self.p.manual_or_retry(M.retry_fiducial_location)
            else:
                resp = await self.p.manual_or_retry_or_confirm(M.confirm_fiducial_location)

            match resp:
                case "retry":
                    continue
                case "manual":
                    await self.actions.manually_set_fiducial_location(fiducial)
                    break
                case "confirm":
                    break

        await self.actions.on_finish_check_fiducial(fiducial)

    async def review(self):
        await self.actions.on_start_review()
        continue_ = await self.p.continue_(M.ask_start_flight)
        await self.actions.on_finish_review(continue_=continue_)


class IActions(Protocol):
    def must_mechanical_home(self) -> bool: ...
    async def on_start_check_mechanical_home(self) -> None: ...
    async def on_finish_check_mechanical_home(self, *, skipped: bool) -> None: ...
    async def mechanical_home(self): ...

    def must_visual_home(self) -> bool: ...
    async def on_start_check_visual_home(self) -> None: ...
    async def on_finish_check_visual_home(self, *, skipped: bool) -> None: ...
    async def visual_home(self) -> bool: ...

    def primary_nozzle_to_check(self) -> NozzleToCheck: ...
    def other_nozzles_to_check(self) -> Mapping[NozzleName, NozzleToCheck]: ...
    async def on_start_check_primary_nozzle(self) -> None: ...
    async def on_finish_check_primary_nozzle(self, *, skipped: bool) -> None: ...
    async def on_start_check_other_nozzles(self) -> None: ...
    async def on_finish_check_other_nozzles(self, *, skipped: bool) -> None: ...
    async def on_start_check_nozzle(self, nozzle: NozzleToCheck) -> None: ...
    async def on_finish_check_nozzle(self, nozzle: NozzleToCheck, *, skipped: bool = False) -> None: ...
    async def calibrate_nozzle_offset(self, nozzle: NozzleToCheck) -> bool: ...
    async def move_nozzle_to_datum(self, nozzle: NozzleToCheck) -> None: ...
    async def save_nozzle_offset(self, nozzle: NozzleToCheck) -> None: ...

    async def on_start_check_bottom_camera(self) -> None: ...
    async def on_finish_check_bottom_camera(self, *, skipped: bool) -> None: ...
    async def calibrate_bottom_camera_position(self): ...

    def feeders_to_check(self) -> Mapping[str, FeederToCheck]: ...
    async def on_start_check_feeders(self) -> None: ...
    async def on_start_check_feeder(self, feeder: FeederToCheck) -> None: ...
    async def on_finish_check_feeder(self, feeder: FeederToCheck, *, skipped: bool = False) -> None: ...
    async def on_finish_check_feeders(self, *, skipped: bool) -> None: ...
    async def refresh_feeder_present(self, feeder: FeederToCheck) -> bool: ...
    async def move_to_feeder_pick_xyz(self, feeder: FeederToCheck) -> None: ...
    async def save_feeder_pick_xyz(self, feeder: FeederToCheck) -> None: ...

    def boards_to_check(self) -> Mapping[str, BoardToCheck]: ...
    async def on_start_check_boards(self) -> None: ...
    async def on_start_check_board(self, board: BoardToCheck) -> None: ...
    async def on_start_check_fiducial(self, fiducial: FiducialToCheck) -> None: ...
    async def on_finish_check_fiducial(self, fiducial: FiducialToCheck) -> None: ...
    async def on_finish_check_board(self, board: BoardToCheck, *, skipped: bool = False) -> None: ...
    async def on_finish_check_boards(self, *, skipped: bool) -> None: ...
    async def measure_board_fiducial(self, fiducial: FiducialToCheck) -> bool: ...
    async def manually_set_fiducial_location(self, fiducial: FiducialToCheck) -> None: ...
    async def save_board_pose(self, board: BoardToCheck) -> None: ...

    async def on_start_review(self) -> None: ...
    async def on_finish_review(self, *, continue_: bool) -> None: ...


@dataclass(kw_only=True, frozen=True)
class _PromptHelper:
    prompt: IPrompt

    async def continue_(self, message: M):
        return await self.prompt.bool(message, ("continue",), "continue")

    async def confirm(self, message: M):
        return await self.prompt.bool(message, ("confirm",), "confirm")

    async def confirm_or_retry(self, message: M):
        return await self.prompt.bool(message, ("retry", "confirm"), "confirm")

    async def yes_or_skip(self, message: M):
        return await self.prompt.bool(message, ("skip", "yes"), "yes")

    async def retry(self, message: M):
        return await self.prompt.bool(message, ("retry",), "retry")

    async def manual_or_retry(self, message: M) -> Literal["manual", "retry"]:
        # TODO: It's probably possible to have prompt be generic against options, obviating the need for cast.
        response = await self.prompt.prompt(message, ("manual", "retry"))
        return cast(Literal["manual", "retry"], response)

    async def manual_or_retry_or_confirm(self, message: M) -> Literal["manual", "retry", "confirm"]:
        response = await self.prompt.prompt(message, ("manual", "retry", "confirm"))
        return cast(Literal["manual", "retry", "confirm"], response)
