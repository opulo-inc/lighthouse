# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from loglady import Logger

from glimmer.common import logging
from glimmer.common.geometry import Vec3
from glimmer.dogfood.framework import Err, Ok

from .provider import IProvider
from .repository import Repository
from .types import Board
from .types.placement import (
    AlignablePlacement,
    AlignedPlacement,
    AlignFailedPlacement,
    AligningPlacement,
    AlignResult,
    CancellablePlacement,
    CancelledPlacement,
    DetectionOptions,
    DiscardablePlacement,
    DiscardedPlacement,
    FedPlacement,
    FeedFailedPlacement,
    InitialPlacement,
    PickedPlacement,
    PickFailedPlacement,
    PlacedPlacement,
    Placement,
    SupportsAsBeforeAlign,
    SupportsAsBeforeFeed,
    SupportsAsBeforePick,
    is_cancellable,
    is_discardable,
    supports_as_before_feed,
)


@dataclass(kw_only=True, slots=True, frozen=True)
class Actions:
    provider: IProvider
    repository: Repository

    log: Logger = field(
        default_factory=lambda: logging.bind(prefix="flight.actions"),
        init=False,
        repr=False,
        hash=False,
    )

    def _placement_log(self, placement: Placement) -> Logger:
        return self.log.bind(
            board=placement.info.board_name,
            placement=placement.info.name,
            part=placement.info.part.name,
        )

    def _save[P: Placement](self, placement: P) -> P:
        self.repository.save_placement(placement)
        return placement

    def start_board(self, board: Board) -> Board:
        board = board.as_in_progress()
        return self.repository.save_board(board)

    def feed(self, placement: InitialPlacement) -> FedPlacement | FeedFailedPlacement:
        log = self._placement_log(placement)

        feeding = placement.as_feeding()
        self._save(feeding)

        result = self.provider.feed(feeding.info.part)

        match result:
            case Ok(fed):
                log.success(
                    "successfully fed part",
                    feeder_name=fed.feeder_name,
                    pick_xyz=fed.pick_xyz,
                )
            case Err(err):
                log.error("feed failed", err=err)

        fed = feeding.as_fed(result)

        return self._save(fed)

    def clear_feed(self, placement: DiscardablePlacement | SupportsAsBeforeFeed) -> InitialPlacement:
        if is_discardable(placement):
            placement = self.discard(placement)

        # This should always be true, but the type checker isn't quite smart enough to figure out that the if statement above narrows the type.
        assert supports_as_before_feed(placement)

        initial = placement.as_before_feed()

        return self._save(initial)

    def pick(self, placement: FedPlacement) -> PickedPlacement | PickFailedPlacement:
        log = self._placement_log(placement).bind(feeder_name=placement.feeder_name, pick_xyz=placement.pick_xyz)

        picking = placement.as_picking()
        self._save(picking)

        result = self.provider.pick(picking.info.part, picking.previous.pick_xyz)

        match result:
            case Ok():
                log.success("successfully picked part")
            case Err(err):
                log.error("pick failed", err=err)

        picked = picking.as_picked(result)
        return self._save(picked)

    def clear_pick(self, placement: SupportsAsBeforePick) -> FedPlacement:
        if is_discardable(placement):
            placement = self.discard(placement)

        fed = placement.as_before_pick()

        return self._save(fed)

    def manual_pick(self, placement: SupportsAsBeforePick, pick_xyz: Vec3) -> PickedPlacement | PickFailedPlacement:
        fed = placement.as_before_pick()
        fed = fed.with_pick_xyz(pick_xyz)

        # TODO: We currently unconditionally save the pick xyz back to the provider when manually picking a part,
        # in the future, it might make sense to have saving this be optional.
        self.provider.save_pick_xyz(
            feeder_name=fed.feeder_name,
            pick_xyz=pick_xyz,
        )

        # TODO: it might make sense to eventually have a ManualPickResult type?
        picked = fed.as_picking().as_picked(Ok(None))

        return self._save(picked)

    def align(self, placement: AlignablePlacement) -> AlignedPlacement | AlignFailedPlacement:
        log = self._placement_log(placement)

        aligning = placement.as_aligning()
        self._save(aligning)

        detection_options = self.repository.get_detection_options(aligning)

        result = self.provider.visual_align(
            part_info=aligning.info.part,
            pose=aligning.info.pose,
            detection_options=detection_options,
        )

        match result:
            case Ok(value):
                log.success("successfully aligned part", result=value)
            case Err(err):
                log.error("align failed", err=err)

        return self.set_aligned(
            placement=aligning,
            result=result,
            detection_options=detection_options,
        )

    def manual_align(self, placement: AlignablePlacement) -> AlignedPlacement | AlignFailedPlacement:
        log = self._placement_log(placement)
        result = self.provider.manual_align(
            part_info=placement.info.part,
            pose=placement.info.pose,
        )

        match result:
            case Ok(value):
                log.success("manually aligned part", result=value)
            case Err(err):
                log.error("manual align failed", err=err)

        return self.set_aligned(
            placement=placement,
            result=result,
            detection_options=None,
        )

    def set_aligned(
        self,
        placement: AlignablePlacement | AligningPlacement,
        result: AlignResult,
        detection_options: DetectionOptions | None,
    ) -> AlignedPlacement | AlignFailedPlacement:
        aligned = placement.as_aligned(result, detection_options=detection_options)

        return self._save(aligned)

    def clear_align(self, placement: SupportsAsBeforeAlign) -> PickedPlacement:
        picked = placement.as_before_align()
        return self._save(picked)

    def place(self, placement: AlignedPlacement) -> PlacedPlacement:
        log = self._placement_log(placement)

        placing = placement.as_placing()
        self._save(placing)

        self.provider.place(placing.info.part, placing.info.pose)

        log.success(
            "placed",
            xy=placement.info.pose.world_position,
            r=placement.info.pose.world_rotation,
        )

        placed = placing.as_placed()

        return self._save(placed)

    def discard(self, placement: DiscardablePlacement) -> DiscardedPlacement:
        log = self._placement_log(placement)

        discarding = placement.as_discarding()
        self._save(discarding)

        self.provider.discard(discarding.info.part)

        log.info("discarded")

        discarded = discarding.as_discarded()
        return self._save(discarded)

    def cancel_placement(self, placement: CancellablePlacement, reason: str | None = None) -> CancelledPlacement | None:
        log = self._placement_log(placement)

        is_current_placement = self.repository.is_placement_same_as_current_placement(placement)

        if is_current_placement and is_discardable(placement):
            log.info("cancelling current placement, discarding first...")
            placement = self.discard(placement)

        cancelled = CancelledPlacement(previous=placement, info=placement.info, reason=reason)

        log.info("cancelled placement", reason=reason)

        return self._save(cancelled)

    def cancel_board(self, board: Board) -> Board:
        log = self.log.bind(board_name=board.name)
        match board.state:
            case Board.State.COMPLETED:
                log.warning("can't cancel board, already completed")
                return board

            case Board.State.CANCELLED:
                log.warning("can't cancel board, already cancelled")
                return board

            case Board.State.IN_PROGRESS:
                log.info("cancelling in-progress board...")

            case Board.State.NOT_STARTED:
                log.info("cancelling board...")

        for placement in board.placements.values():
            if is_cancellable(placement):
                self.cancel_placement(placement)

        board = self.repository.get_board(board.name)
        board = board.as_cancelled()
        board = self.repository.save_board(board)

        log.info("cancelled board and all its placements")
        return board

    def cancel_all(self):
        log = self.log

        boards = self.repository.boards

        log.info(f"cancelling {len(boards)} boards...")

        for board in boards.values():
            self.cancel_board(board)

        log.info("finished cancelling all boards")
