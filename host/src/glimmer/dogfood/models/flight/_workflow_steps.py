# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol, cast

from glimmer.common.geometry import Angle, Vec2, Vec3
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

        for n, board in enumerate(boards.values(), 1):
            await self._report_progress(
                M.on_board,
                board_name=board.name,
                n=str(n),
                count=str(len(boards)),
            )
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

        for n, (reference, placement) in enumerate(placements.items(), 1):
            await self._report_progress(
                M.on_placement,
                board_name=board.name,
                placement_reference=reference,
                n=str(n),
                count=str(len(placements)),
            )

            await self.run_placement(placement)

        self.actions.on_board_finished(board)

    async def run_placement(self, placement: PlaceablePlacement):
        report_context = dict(
            board_name=placement.board_name,
            placement_reference=placement.reference,
            part_name=placement.part.name,
            nozzle=placement.part.nozzle,
        )

        self.actions.on_placement_started(placement)

        await self.feed_and_pick(placement.part, report_context)

        continue_placement = await self.align(placement, report_context)

        if continue_placement:
            await self.place(placement, report_context)
        else:
            # TODO: Have a callback for on_align_failed
            await self.discard(placement)

        self.actions.on_placement_finished(placement)

    async def feed_and_pick(self, part: PartConfig, report_context: dict[str, str]):
        await self._report_progress(M.feeding_part, **report_context)

        pick_xyz = await self.actions.feed_part(part.name)

        await self._report_progress(M.picking_part, **(report_context | dict(pick_xyz=f"{pick_xyz::sh}")))

        await self.actions.pick(part.nozzle, pick_xyz)

    async def align(self, placement: PlaceablePlacement, report_context: dict[str, str]) -> bool:
        if placement.part.use_visual_align:
            return await self.visual_align(placement, report_context=report_context)

        return await self.nonvisual_align(placement, report_context=report_context)

    async def visual_align(self, placement: PlaceablePlacement, report_context: dict[str, str]):
        part = placement.part
        nozzle = part.nozzle
        target_rotation = placement.pose.world_rotation

        await self._report_progress(M.visually_aligning_part, **report_context)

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

    async def nonvisual_align(self, placement: PlaceablePlacement, report_context: dict[str, str]) -> bool:
        part = placement.part
        nozzle = part.nozzle
        target_rotation = placement.pose.world_rotation

        await self._report_progress(M.nonvisually_aligning_part, **report_context)

        success = await self.actions.nonvisual_align(nozzle=nozzle, part_config=part, target_rotation=target_rotation)

        return success

    async def place(self, placement: PlaceablePlacement, report_context: dict[str, str]):
        nozzle = placement.part.nozzle
        thickness = placement.part.thickness
        target_position = placement.pose.world_position

        await self._report_progress(M.placing_part, **report_context)
        await self.actions.place(nozzle, target_position, thickness)

    async def discard(self, placement: PlaceablePlacement):
        await self.actions.discard(placement.part.nozzle)

    async def _report_progress(self, message: M, **context):
        await self.actions.set_context(context)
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
    async def feed_part(self, part_name: str) -> Vec3: ...
    async def pick(self, nozzle: str, xyz: Vec3) -> None: ...
    async def visual_align(self, nozzle: str, part_config: PartConfig, target_rotation: Angle) -> bool: ...
    async def nonvisual_align(self, nozzle: str, part_config: PartConfig, target_rotation: Angle) -> bool: ...
    async def manual_align(self, nozzle: str, part_config: PartConfig, target_rotation: Angle): ...
    async def place(self, nozzle: str, xy: Vec2, thickness: float) -> None: ...
    async def discard(self, nozzle: str) -> None: ...
    async def set_complete(self): ...

    def on_board_started(self, board: Board) -> None: ...
    def on_board_finished(self, board: Board) -> None: ...
    def on_placement_started(self, placement: PlaceablePlacement) -> None: ...
    def on_placement_finished(self, placement: PlaceablePlacement) -> None: ...
