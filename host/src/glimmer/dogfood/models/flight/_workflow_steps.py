# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol, cast

from glimmer.common.geometry import Angle, Vec3
from glimmer.dogfood.models import PartConfig
from glimmer.dogfood.models.job import Board, PlaceablePlacement

from .types import IPrompt, ProgressContext
from .types import ProgressMessage as M


@dataclass(kw_only=True)
class WorkflowSteps:
    prompt: IPrompt
    actions: IActions

    async def run(self) -> None:
        # Work through the job one board at a time.
        boards = self.actions.boards()

        for board in boards.values():
            await self.run_board(board)

        # Finally, park the machine
        await self._report_progress(M.parking)
        await self.actions.park()

        await self._report_progress(M.done)
        await self.actions.set_complete()

    __call__ = run

    async def run_board(self, board: Board):
        placements = board.placeable_placements

        self.actions.on_board_started(board)
        await self._report_progress(M.on_board)

        for placement in placements.values():
            await self.run_placement(placement)

        self.actions.on_board_finished(board)

    async def run_placement(self, placement: PlaceablePlacement):
        self.actions.on_placement_started(placement)
        await self._report_progress(M.on_placement)

        await self.feed_and_pick(placement.part)

        continue_placement = await self.align(placement)

        if continue_placement:
            await self.place(placement)
        else:
            # TODO: Have a callback for on_align_failed
            await self.discard(placement)

        self.actions.on_placement_finished(placement)

    async def feed_and_pick(self, part: PartConfig):
        self.actions.on_feed_part_started(part)

        await self._report_progress(M.feeding_part)
        pick_xyz = await self.actions.feed_part(part)

        self.actions.on_feed_part_finished(part, pick_xyz)

        await self._report_progress(M.picking_part)
        await self.actions.pick(part.nozzle, pick_xyz)

    async def align(self, placement: PlaceablePlacement) -> bool:
        if placement.part.use_visual_align:
            return await self.visual_align(placement)

        return await self.nonvisual_align(placement)

    async def visual_align(self, placement: PlaceablePlacement):
        part = placement.part
        nozzle = part.nozzle
        target_rotation = placement.pose.world_rotation

        await self._report_progress(M.visually_aligning_part)

        while True:
            result = await self.actions.visual_align(nozzle=nozzle, part_config=part, target_rotation=target_rotation)

            if not result:
                resp = await self.prompt.prompt(M.retry_visual_align, ("skip", "manual", "retry"))
            else:
                resp = await self.prompt.prompt(M.confirm_visual_align, ("skip", "manual", "retry", "confirm"))

            match resp:
                case "skip":
                    return False
                case "retry":
                    continue
                case "confirm":
                    break
                case "manual":
                    await self.actions.manual_align(nozzle=nozzle, part_config=part, target_rotation=target_rotation)
                    break
                case _:
                    raise ValueError

        return True

    async def nonvisual_align(self, placement: PlaceablePlacement) -> bool:
        part = placement.part
        nozzle = part.nozzle
        target_rotation = placement.pose.world_rotation

        await self._report_progress(M.nonvisually_aligning_part)

        success = await self.actions.nonvisual_align(nozzle=nozzle, part_config=part, target_rotation=target_rotation)

        return success

    async def place(self, placement: PlaceablePlacement):
        nozzle = placement.part.nozzle

        xyz = await self.actions.get_place_xyz(placement)
        self.actions.on_place_started(placement, xyz)
        await self._report_progress(M.placing_part)
        await self.actions.place(nozzle, xyz)

    async def discard(self, placement: PlaceablePlacement):
        await self.actions.discard(placement.part.nozzle)

    async def _report_progress(self, message: M):
        return await self.prompt.bool(message, ("continue",), "continue")

    async def _manual_or_retry_or_skip(self, message: M) -> Literal["manual", "retry"]:
        # TODO: It's probably possible to have prompt be generic against options, obviating the need for cast.
        response = await self.prompt.prompt(message, ("manual", "retry"))
        return cast(Literal["manual", "retry"], response)

    async def _manual_or_retry_or_confirm(self, message: M) -> Literal["manual", "retry", "confirm"]:
        response = await self.prompt.prompt(message, ("manual", "retry", "confirm"))
        return cast(Literal["manual", "retry", "confirm"], response)


class IActions(Protocol):
    def boards(self) -> dict[str, Board]: ...

    async def set_context(self, context: ProgressContext): ...

    async def park(self) -> None: ...
    async def feed_part(self, part_config: PartConfig) -> Vec3: ...
    async def pick(self, nozzle: str, xyz: Vec3) -> None: ...
    async def visual_align(self, nozzle: str, part_config: PartConfig, target_rotation: Angle) -> bool: ...
    async def nonvisual_align(self, nozzle: str, part_config: PartConfig, target_rotation: Angle) -> bool: ...
    async def manual_align(self, nozzle: str, part_config: PartConfig, target_rotation: Angle): ...
    async def get_place_xyz(self, placement: PlaceablePlacement) -> Vec3: ...
    async def place(self, nozzle: str, xyz: Vec3) -> None: ...
    async def discard(self, nozzle: str) -> None: ...
    async def set_complete(self): ...

    def on_board_started(self, board: Board) -> None: ...
    def on_board_finished(self, board: Board) -> None: ...
    def on_placement_started(self, placement: PlaceablePlacement) -> None: ...
    def on_placement_finished(self, placement: PlaceablePlacement) -> None: ...
    def on_feed_part_started(self, part_config: PartConfig) -> None: ...
    def on_feed_part_finished(self, part_config: PartConfig, pick_xyz: Vec3) -> None: ...
    def on_place_started(self, placement: PlaceablePlacement, place_xyz: Vec3) -> None: ...
    def on_place_finished(self, placement: PlaceablePlacement) -> None: ...
