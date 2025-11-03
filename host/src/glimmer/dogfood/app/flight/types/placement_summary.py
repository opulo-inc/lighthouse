# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import typing
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Final, Literal, cast

from glimmer.common.canvas2d.types import IImageBitmap
from glimmer.common.geometry import Angle, Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.string_case import to_snake_case
from glimmer.dogfood.framework.result import Err, Ok, Result
from glimmer.pnp.part_alignment import PartAlignmentResult
from glimmer.pnp.vision.part_detection import PartDetectionError

from .placement import (
    AlignedPlacement,
    AlignFailedPlacement,
    CancelledPlacement,
    DetectionOptions,
    DiscardedPlacement,
    FedPlacement,
    FeedFailedPlacement,
    FeedResult,
    InitialPlacement,
    ManualPartAlignment,
    Placement,
    VisualPartAlignmentStub,
)

type PlacementStateName = Literal[
    "initial",
    "feeding",
    "fed",
    "feed_failed",
    "picking",
    "pick_failed",
    "picked",
    "aligning",
    "align_failed",
    "aligned",
    "placing",
    "placed",
    "discarding",
    "discarded",
    "cancelled",
]


@dataclass(kw_only=True, frozen=True, slots=True)
class PlacementSummary:
    state: PlacementStateName
    name: str
    board_name: str
    part_name: str
    nozzle: str
    rotation_in_tape: Angle
    board_xyr: tuple[Vec2, Angle]
    world_xyr: tuple[Vec2, Angle]

    feed_result: FeedResult | None = None
    pick_xyz: Vec3 | None = None
    feeder_name: str | None = None

    align_result: AlignSummaryResult | None = None
    detection_options: DetectionOptions | None = None

    cancelled_reason: str | None = None
    cancelled_from: PlacementStateName | None = None

    @classmethod
    def create(cls, placement: Placement) -> PlacementSummary:
        info = placement.info

        feed_result, pick_xyz, feeder_name = _pluck_feed_result(placement)
        align_result, detection_options = _pluck_align_result(placement)
        cancelled_reason, cancelled_from = _pluck_cancelled_info(placement)

        return cls(
            state=get_placement_state_name(placement),
            name=info.name,
            board_name=info.board_name,
            part_name=info.part.name,
            nozzle=info.part.nozzle,
            rotation_in_tape=info.part.rotation_in_tape,
            board_xyr=(info.pose.local_position, info.pose.local_rotation),
            world_xyr=(info.pose.world_position, info.pose.world_rotation),
            feed_result=feed_result,
            pick_xyz=pick_xyz,
            feeder_name=feeder_name,
            align_result=align_result,
            detection_options=detection_options,
            cancelled_reason=cancelled_reason,
            cancelled_from=cancelled_from,
        )


# NOTE: These are used to reduce the amount of data sent to the client, since the raw PartAlignmentResult /
# PartDetectionError classes are *beefy* when serializing.
@dataclass(kw_only=True, frozen=True, slots=True)
class AlignSummary:
    method: Literal["visual", "manual"]
    offset: Vec2
    rotation: Angle
    detection_options: DetectionOptions
    image: IImageBitmap | None


@dataclass(kw_only=True, frozen=True, slots=True)
class AlignErrorSummary(Exception):  # noqa: N818
    args: tuple[Any, ...]
    detection_options: DetectionOptions
    image: IImageBitmap | None


type AlignSummaryResult = Result[AlignSummary, AlignErrorSummary]


PlacementTypeToStateName: Final[Mapping[type[Placement], PlacementStateName]] = cast(
    Mapping[type[Placement], PlacementStateName],
    {
        placement_type: to_snake_case(placement_type.__name__).removesuffix("_placement")
        for placement_type in typing.get_args(Placement.__value__)
    },
)


def get_placement_state_name(placement: Placement) -> PlacementStateName:
    return PlacementTypeToStateName[type(placement)]


def _pluck_align_result(
    placement: Placement,
) -> tuple[AlignSummaryResult | None, DetectionOptions | None]:
    align_placement = _dig(placement, AlignedPlacement, AlignFailedPlacement)

    if align_placement is None:
        return None, placement.info.part.detection_options

    summary = _create_align_summary(align_placement)

    return summary, align_placement.detection_options


def _create_align_summary(
    placement: AlignedPlacement | AlignFailedPlacement,
) -> Result[AlignSummary, AlignErrorSummary]:
    result = placement.align_result
    detection_options = placement.detection_options or placement.info.part.detection_options

    match result:
        case Ok(value=PartAlignmentResult() as value):
            return Ok(
                AlignSummary(
                    method="visual",
                    offset=value.final_step.nozzle_position,
                    rotation=value.final_step.nozzle_rotation,
                    detection_options=detection_options,
                    image=value.annotated_image.to_image(),
                )
            )
        # TODO: HACK: This exists solely to avoid keeping images in memory, we should figure out a better solution for this.
        case Ok(value=VisualPartAlignmentStub() as value):
            return Ok(
                AlignSummary(
                    method="visual",
                    offset=value.offset,
                    rotation=value.rotation,
                    detection_options=detection_options,
                    image=None,
                )
            )
        case Ok(value=ManualPartAlignment() as value):
            return Ok(
                AlignSummary(
                    method="manual",
                    offset=value.offset,
                    rotation=value.rotation,
                    detection_options=detection_options,
                    image=None,
                )
            )
        case Err(PartDetectionError() as err):
            return Err(
                AlignErrorSummary(
                    args=err.args,
                    detection_options=detection_options,
                    image=err.image.timeline.last_annotation().to_image(),
                )
            )
        case Err(err):
            return Err(
                AlignErrorSummary(
                    args=err.args,
                    detection_options=detection_options,
                    image=None,
                )
            )
        case _:
            msg = f"unknown align result, {result!r}"
            raise ValueError(msg)


def _pluck_feed_result(placement: Placement) -> tuple[FeedResult | None, Vec3 | None, str | None]:
    feed_placement = _dig(placement, FedPlacement, FeedFailedPlacement)

    if feed_placement is None:
        return None, None, None

    result = feed_placement.feed_result

    match feed_placement:
        case FedPlacement():
            pick_xyz = feed_placement.pick_xyz
            feeder_name = feed_placement.feeder_name
        case FeedFailedPlacement():
            # TODO: If PhotonFeeders gave us feeder information in the error, we could pluck it here.
            pick_xyz = None
            feeder_name = None

    return result, pick_xyz, feeder_name


def _pluck_cancelled_info(placement: Placement):
    match placement:
        case CancelledPlacement():
            return placement.reason, _pluck_cancelled_previous(placement)
        case _:
            return None, None


def _pluck_cancelled_previous(placement: CancelledPlacement):
    previous = placement.previous
    if isinstance(previous, DiscardedPlacement):
        previous = previous.previous
    return PlacementTypeToStateName[type(previous)]


def _walk(placement: Placement):
    while True:
        match placement:
            case InitialPlacement():
                yield placement
                return
            case _:
                yield placement
                placement = placement.previous


def _dig[T: Placement](placement: Placement, *placement_types: type[T]) -> T | None:
    for p in _walk(placement):
        if isinstance(p, placement_types):
            return p

    return None
