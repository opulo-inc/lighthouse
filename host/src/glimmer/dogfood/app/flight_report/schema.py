# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Annotated, Final, Literal

from loglady import CapturedException
from pydantic import Field
from ulid import ULID

from glimmer.common.geometry import Vec3
from glimmer.common.result import Result, map_either
from glimmer.common.schema import Schema, exception_to_schema
from glimmer.dogfood.app import feeders as feederspkg
from glimmer.dogfood.app import job as jobpkg
from glimmer.dogfood.app.flight import autopilot as ap
from glimmer.dogfood.app.flight import model as m
from glimmer.dogfood.app.managed_images.model import ImageOrRef, ImageRef

Job: Final = jobpkg.Job


class VersionInfo(Schema, frozen=True):
    version: str
    revision: str


class FlightUpdated(Schema, frozen=True):
    type: Literal["flight_updated"] = "flight_updated"

    autopilot_state: ap.AutopilotState | None = None
    state: m.State
    outcome: m.Outcome | None = None
    timespan: m.Timespan | None = None
    last_action: m.LastAction | None = None
    next_action: m.NextAction | None = None
    current_board: str | None = None
    current_placement: str | None = None
    paused_on: m.PausePoint | None = None
    completed_placements: int

    @classmethod
    def from_model(cls, model: m.Flight):
        return cls(
            state=model.state,
            outcome=model.outcome,
            timespan=model.timespan,
            last_action=model.last_action,
            next_action=model.next_action,
            current_board=model.current_board.name if model.current_board else None,
            current_placement=model.current_placement.name if model.current_placement else None,
            paused_on=model.paused_on.pause_point if model.paused_on else None,
            completed_placements=model.completed_placements,
        )


class BoardUpdated(Schema, frozen=True):
    type: Literal["board_updated"] = "board_updated"

    name: str
    state: m.BoardState
    outcome: m.BoardOutcome | None = None
    timespan: m.Timespan | None = None

    @classmethod
    def from_model(cls, model: m.Board):
        return cls(
            name=model.name,
            state=model.state,
            outcome=model.outcome,
            timespan=model.timespan,
        )


class PlacementUpdated(Schema, frozen=True):
    type: Literal["placement_updated"] = "placement_updated"

    name: str
    state: m.PlacementState
    outcome: m.PlacementOutcome | None = None
    failed_reason: m.FailedReason | None = None
    timespan: m.Timespan | None = None

    takeover_state: m.TakeoverState | None = None
    takeover_reason: m.TakeoverState | None = None

    feed_count: int
    feeder_name: str | None = None
    machine_feed_result: FeedResult | None = None
    operator_feed_result: FeedResult | None = None
    feed_timespan: m.Timespan | None = None

    pick_count: int
    machine_pick_result: PickResult | None = None
    operator_pick_result: PickResult | None = None
    adjusted_pick_position: Vec3 | None = None
    pick_timespan: m.Timespan | None = None

    target_part_pose: m.TargetPartPose | None = None
    machine_align_count: int
    machine_align_result: AlignResult | None = None
    operator_align_result: AlignResult | None = None
    adjusted_part_pose: m.PartPose | None = None
    adjusted_detection_options: m.DetectionOptions | None = None
    align_timespan: m.Timespan | None = None

    discard_count: int

    @classmethod
    def from_model(cls, model: m.Placement):
        return cls(
            name=model.name,
            state=model.state,
            outcome=model.outcome,
            failed_reason=model.failed_reason,
            timespan=model.timespan,
            takeover_state=model.takeover_state,
            takeover_reason=model.takeover_reason,
            feed_count=model.feed_count,
            feeder_name=model.feeder_name,
            machine_feed_result=map_either(
                model.machine_feed_result,
                lambda feed_info: feed_info,
                FeedError.from_model,
            ),
            operator_feed_result=map_either(
                model.operator_feed_result,
                lambda feed_info: feed_info,
                FeedError.from_model,
            ),
            feed_timespan=model.feed_timespan,
            pick_count=model.pick_count,
            machine_pick_result=map_either(
                model.machine_pick_result,
                lambda picked_part: picked_part,
                PickError.from_model,
            ),
            operator_pick_result=map_either(
                model.operator_pick_result,
                lambda picked_part: picked_part,
                PickError.from_model,
            ),
            adjusted_pick_position=model.adjusted_pick_position,
            pick_timespan=model.pick_timespan,
            target_part_pose=model.target_part_pose,
            machine_align_count=model.machine_align_count,
            machine_align_result=map_either(
                model.machine_align_result,
                AlignedPart.from_model,
                AlignError.from_model,
            ),
            operator_align_result=map_either(
                model.operator_align_result,
                AlignedPart.from_model,
                AlignError.from_model,
            ),
            adjusted_part_pose=model.adjusted_part_pose,
            adjusted_detection_options=model.adjusted_detection_options,
            align_timespan=model.align_timespan,
            discard_count=model.discard_count,
        )


type EntryValue = FlightUpdated | BoardUpdated | PlacementUpdated


class Entry(Schema, frozen=True):
    ulid: ULID = Field(default_factory=ULID)
    value: Annotated[EntryValue, Field(discriminator="type")]


class FeedError(Schema, frozen=True):
    reason: m.FeedFailedReason
    message: str
    error: CapturedException | None = None

    @classmethod
    def from_model(cls, feed_error: m.FeedError):
        return cls(
            reason=feed_error.reason,
            message=feed_error.message,
            error=exception_to_schema(feed_error.error),
        )


type FeedInfo = feederspkg.FeedInfo
type FeedResult = Result[FeedInfo, FeedError]


class PickError(Schema, frozen=True):
    reason: m.PickFailedReason
    message: str
    error: CapturedException | None = None

    @classmethod
    def from_model(cls, pick_error: m.PickError):
        return cls(
            reason=pick_error.reason,
            message=pick_error.message,
            error=exception_to_schema(pick_error.error, stack_limit=5),
        )


type PickResult = Result[m.PickedPart, PickError]


class AlignedPart(Schema, frozen=True):
    by: m.AlignedBy
    pose: m.PartPose
    detection_options: m.DetectionOptions | None = None
    original_image: str | None = None
    annotated_image: str | None = None

    @classmethod
    def from_model(cls, aligned_part: m.AlignedPart):
        match aligned_part:
            case m.MachineAlignedPart():
                return cls(
                    by=aligned_part.by,
                    pose=aligned_part.pose,
                    detection_options=aligned_part.detection_options,
                    original_image=_image_ref(aligned_part.original_image),
                    annotated_image=_image_ref(aligned_part.annotated_image),
                )
            case m.OperatorAlignedPart():
                return cls(
                    by=aligned_part.by,
                    pose=aligned_part.pose,
                )


class AlignError(Schema, frozen=True):
    by: m.AlignedBy
    message: str
    pose: m.PartPose | None = None
    error: CapturedException | None = None
    original_image: str | None = None
    annotated_image: str | None = None

    @classmethod
    def from_model(cls, align_error: m.AlignError):
        match align_error:
            case m.MachineAlignError():
                return cls(
                    by=align_error.by,
                    pose=align_error.pose,
                    message=align_error.message,
                    error=exception_to_schema(align_error.error, stack_limit=5),
                    original_image=_image_ref(align_error.original_image),
                    annotated_image=_image_ref(align_error.annotated_image),
                )
            case m.OperatorAlignError():
                return cls(
                    by=align_error.by,
                    message=align_error.message,
                )


type AlignResult = Result[AlignedPart, AlignError]


def _image_ref(image: ImageOrRef | None) -> str | None:
    match image:
        case ImageRef(ulid=ulid):
            return str(ulid)
        case _:
            return None
