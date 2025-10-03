# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import typing
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Final, Literal, cast

from glimmer.common.canvas2d.types import IImageBitmap
from glimmer.common.geometry import Angle, Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.string_case import to_snake_case
from glimmer.dogfood.framework.result import Err, Ok
from glimmer.pnp.part_alignment import PartAlignmentResult
from glimmer.pnp.vision.part_detection import PartDetectionError

from .placement import (
    AlignedPlacement,
    AlignFailedPlacement,
    AlignResult,
    CancelledPlacement,
    DetectionOptions,
    DiscardedPlacement,
    FedPlacement,
    FeedFailedPlacement,
    FeedResult,
    InitialPlacement,
    Placement,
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
    board_xyr: tuple[Vec2, Angle]
    world_xyr: tuple[Vec2, Angle]

    feed_result: FeedResult | None = None
    pick_xyz: Vec3 | None = None
    feeder_name: str | None = None

    align_result: AlignResult | None = None
    align_result_image: IImageBitmap | None = None
    detection_options: DetectionOptions | None = None

    cancelled_reason: str | None = None
    cancelled_from: PlacementStateName | None = None

    @classmethod
    def create(cls, placement: Placement) -> PlacementSummary:
        info = placement.info

        feed_result, pick_xyz, feeder_name = _pluck_feed_result(placement)
        align_result, align_result_image, detection_options = _pluck_align_result(placement)
        cancelled_reason, cancelled_from = _pluck_cancelled_info(placement)

        return cls(
            state=PlacementTypeToStateName[type(placement)],
            name=info.name,
            board_name=info.board_name,
            part_name=info.part.name,
            nozzle=info.part.nozzle,
            board_xyr=(info.pose.local_position, info.pose.local_rotation),
            world_xyr=(info.pose.world_position, info.pose.world_rotation),
            feed_result=feed_result,
            pick_xyz=pick_xyz,
            feeder_name=feeder_name,
            align_result=align_result,
            align_result_image=align_result_image,
            detection_options=detection_options,
            cancelled_reason=cancelled_reason,
            cancelled_from=cancelled_from,
        )


PlacementTypeToStateName: Final[Mapping[type[Placement], PlacementStateName]] = cast(
    Mapping[type[Placement], PlacementStateName],
    {
        placement_type: to_snake_case(placement_type.__name__).removesuffix("_placement")
        for placement_type in typing.get_args(Placement.__value__)
    },
)


def _pluck_align_result(
    placement: Placement,
) -> tuple[AlignResult | None, IImageBitmap | None, DetectionOptions | None]:
    align_placement = _dig(placement, AlignedPlacement, AlignFailedPlacement)

    if align_placement is None:
        return None, None, placement.info.part.detection_options

    result = align_placement.align_result

    match result:
        case Ok(value=PartAlignmentResult() as value):
            image = value.annotated_image.to_image()
        case Err(PartDetectionError() as err):
            image = err.image
        case _:
            image = None

    return result, image, align_placement.detection_options


def _pluck_feed_result(placement: Placement) -> tuple[FeedResult | None, Vec3 | None, str | None]:
    feed_placement = _dig(placement, FedPlacement, FeedFailedPlacement)

    if feed_placement is None:
        return None, None, None

    result = feed_placement.feed_result

    match result:
        case Ok(value):
            pick_xyz = value.pick_xyz
            feeder_name = value.feeder_name
        # TODO: If PhotonFeeders gave us feeder information in the error, we could pluck it here.
        case _:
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
