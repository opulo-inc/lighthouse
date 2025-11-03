# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TypeGuard

from glimmer.common.geometry import Vec3
from glimmer.common.geometry.angle import Angle
from glimmer.common.geometry.vec2 import Vec2
from glimmer.dogfood.app.feeders import photon_feeders
from glimmer.dogfood.framework import Err, Ok, Result
from glimmer.pnp.errors import PickAndPlaceError
from glimmer.pnp.part_alignment import PartAlignmentResult
from glimmer.pnp.placement_pose import PlacementPose
from glimmer.pnp.vision.part_detection import PartDetectionError


@dataclass(kw_only=True, frozen=True, slots=True)
class PlacementInfo:
    name: str
    board_name: str
    part: PartInfo
    pose: PlacementPose


@dataclass(kw_only=True, frozen=True, slots=True)
class PartInfo:
    # NOTE: PartInfo is used:
    # * By ConfigAdapter to consume PartConfig.
    # * By IProvider as the DTO between flight and external modules.
    name: str
    nozzle: str
    thickness: float
    detection_options: DetectionOptions
    rotation_in_tape: Angle


@dataclass(kw_only=True, frozen=True, slots=True)
class DetectionOptions:
    # NOTE: While there are a limited number of fields here, in the future it might make sense to expose more knobs for
    # part detection, so having a separate type is useful. See `PartDetector`.
    # NOTE/TODO: It might eventually make sense to share this type with pnp? Maybe `PartDetector` could just be
    # `PartDetectionOptions`
    size: Vec2 | float
    light_sensitivity: float

    @property
    def diameter(self):
        match self.size:
            case Vec2() as v:
                return max(v)
            case int() | float() as d:
                return d


# TODO: These are tightly coupled to Photon right now, but in the future these will be more generic containers for feed
# results from various different types of feeders.
type FeedOk = Ok[photon_feeders.FedPart]
type FeedErr = Err[photon_feeders.PhotonError]
type FeedResult = FeedOk | FeedErr

type PickResult = Result[None]

type VisualPartAlignment = PartAlignmentResult


@dataclass(kw_only=True, frozen=True, slots=True)
class ManualPartAlignment:
    offset: Vec2
    """The offset from nozzle center to part center."""
    rotation: Angle
    """The absolute rotation of the nozzle"""


# TODO: HACK: This exists solely to avoid keeping images in memory, we should figure out a better solution for this.
@dataclass(kw_only=True, frozen=True, slots=True)
class VisualPartAlignmentStub:
    offset: Vec2
    rotation: Angle
    detection_options: DetectionOptions | None


class PartDetectionErrorStub(Exception):  # noqa: N818
    pass


type AlignOk = Ok[VisualPartAlignment | ManualPartAlignment | VisualPartAlignmentStub]
type AlignErr = Err[PartDetectionError | PartDetectionErrorStub | PickAndPlaceError | Exception]
type AlignResult = AlignOk | AlignErr


@dataclass(kw_only=True, frozen=True, slots=True)
class InitialPlacement:
    info: PlacementInfo

    def as_feeding(self) -> FeedingPlacement:
        return FeedingPlacement(previous=self, info=self.info)


@dataclass(kw_only=True, frozen=True, slots=True)
class _PlacementCommon[PrevT]:
    previous: PrevT
    info: PlacementInfo


@dataclass(kw_only=True, frozen=True, slots=True)
class FeedingPlacement(_PlacementCommon[InitialPlacement]):
    def as_fed(self, feed_result: FeedResult) -> FedPlacement | FeedFailedPlacement:
        match feed_result:
            case Ok(fed_part):
                return FedPlacement(
                    previous=self.previous,
                    info=self.info,
                    feed_result=feed_result,
                    feeder_name=fed_part.feeder_name,
                    pick_xyz=fed_part.pick_xyz,
                )
            case Err():
                return FeedFailedPlacement(
                    previous=self.previous,
                    info=self.info,
                    feed_result=feed_result,
                )


@dataclass(kw_only=True, frozen=True, slots=True)
class FedPlacement(_PlacementCommon[InitialPlacement]):
    feeder_name: str
    pick_xyz: Vec3
    feed_result: FeedOk

    def with_pick_xyz(self, pick_xyz: Vec3):
        return replace(self, pick_xyz=pick_xyz)

    def as_picking(self) -> PickingPlacement:
        return PickingPlacement(previous=self, info=self.info)

    def as_before_feed(self) -> InitialPlacement:
        return InitialPlacement(info=self.info)

    def as_picked(self, pick_result: PickResult) -> PickedPlacement | PickFailedPlacement:
        match pick_result:
            case Ok():
                return PickedPlacement(
                    previous=self,
                    info=self.info,
                    pick_result=pick_result,
                )
            case Err():
                return PickFailedPlacement(
                    previous=self,
                    info=self.info,
                    pick_result=pick_result,
                )


@dataclass(kw_only=True, frozen=True, slots=True)
class FeedFailedPlacement(_PlacementCommon[InitialPlacement]):
    feed_result: FeedErr

    def as_before_feed(self) -> InitialPlacement:
        return self.previous


@dataclass(kw_only=True, frozen=True, slots=True)
class PickingPlacement(_PlacementCommon[FedPlacement]):
    def as_picked(self, pick_result: PickResult) -> PickedPlacement | PickFailedPlacement:
        return self.previous.as_picked(pick_result=pick_result)


@dataclass(kw_only=True, frozen=True, slots=True)
class PickedPlacement(_PlacementCommon[FedPlacement]):
    pick_result: PickResult

    def as_aligning(self) -> AligningPlacement:
        return AligningPlacement(previous=self, info=self.info)

    def as_aligned(
        self,
        align_result: AlignResult,
        detection_options: DetectionOptions | None = None,
    ) -> AlignedPlacement | AlignFailedPlacement:
        match align_result:
            case Ok():
                return AlignedPlacement(
                    previous=self,
                    info=self.info,
                    align_result=align_result,
                    detection_options=detection_options,
                )
            case Err():
                return AlignFailedPlacement(
                    previous=self,
                    info=self.info,
                    align_result=align_result,
                    detection_options=detection_options,
                )

    def as_before_pick(self) -> FedPlacement:
        return self.previous

    def as_discarding(self, reason: str | None = None) -> DiscardingPlacement:
        return DiscardingPlacement(previous=self, info=self.info, reason=reason)


@dataclass(kw_only=True, frozen=True, slots=True)
class PickFailedPlacement(_PlacementCommon[FedPlacement]):
    pick_result: PickResult

    def as_before_pick(self) -> FedPlacement:
        return self.previous

    def as_discarding(self, reason: str | None = None) -> DiscardingPlacement:
        return DiscardingPlacement(previous=self, info=self.info, reason=reason)


@dataclass(kw_only=True, frozen=True, slots=True)
class AligningPlacement(_PlacementCommon[PickedPlacement]):
    def as_before_pick(self) -> FedPlacement:
        return self.previous.as_before_pick()

    def as_aligned(
        self, align_result: AlignResult, detection_options: DetectionOptions | None = None
    ) -> AlignedPlacement | AlignFailedPlacement:
        return self.previous.as_aligned(align_result=align_result, detection_options=detection_options)


@dataclass(kw_only=True, frozen=True, slots=True)
class AlignedPlacement(_PlacementCommon[PickedPlacement]):
    previous: PickedPlacement
    align_result: AlignOk

    # NOTE: These are the actual detection options used, since they may be different from the options in PartInfo.
    detection_options: DetectionOptions | None

    @property
    def aligned_part(self):
        return self.align_result.value

    # TODO: HACK: This exists solely to avoid keeping images in memory, we should figure out a better solution for this.
    def _strip_images(self) -> AlignedPlacement:
        match self.aligned_part:
            case PartAlignmentResult() as result:
                return replace(
                    self,
                    align_result=Ok(
                        VisualPartAlignmentStub(
                            offset=result.final_step.nozzle_position,
                            rotation=result.final_step.nozzle_rotation,
                            detection_options=self.detection_options,
                        )
                    ),
                )
            case _:
                return self

    def as_aligning(self) -> AligningPlacement:
        return AligningPlacement(previous=self.previous, info=self.info)

    def as_aligned(
        self, align_result: AlignResult, detection_options: DetectionOptions | None = None
    ) -> AlignedPlacement | AlignFailedPlacement:
        return self.previous.as_aligned(align_result=align_result, detection_options=detection_options)

    def as_before_align(self) -> PickedPlacement:
        return self.previous

    def as_before_pick(self) -> FedPlacement:
        return self.previous.as_before_pick()

    def as_placing(self) -> PlacingPlacement:
        return PlacingPlacement(previous=self._strip_images(), info=self.info)

    def as_placed(self) -> PlacedPlacement:
        return PlacedPlacement(previous=self._strip_images(), info=self.info)

    def as_discarding(self, reason: str | None = None) -> DiscardingPlacement:
        return DiscardingPlacement(previous=self._strip_images(), info=self.info, reason=reason)


@dataclass(kw_only=True, frozen=True, slots=True)
class AlignFailedPlacement(_PlacementCommon[PickedPlacement]):
    align_result: AlignErr
    detection_options: DetectionOptions | None

    @property
    def align_error(self):
        return self.align_result.error

    # TODO: HACK: This exists solely to avoid keeping images in memory, we should figure out a better solution for this.
    def _strip_images(self) -> AlignFailedPlacement:
        match self.align_error:
            case PartDetectionError() as err:
                return replace(self, align_result=Err(PartDetectionErrorStub(err.args[0])))
            case _:
                return self

    def as_aligning(self) -> AligningPlacement:
        return AligningPlacement(previous=self.previous, info=self.info)

    def as_aligned(
        self, align_result: AlignResult, detection_options: DetectionOptions | None = None
    ) -> AlignedPlacement | AlignFailedPlacement:
        return self.previous.as_aligned(align_result=align_result, detection_options=detection_options)

    def as_before_align(self) -> PickedPlacement:
        return self.previous

    def as_before_pick(self) -> FedPlacement:
        return self.previous.as_before_pick()

    def as_discarding(self, reason: str | None = None) -> DiscardingPlacement:
        return DiscardingPlacement(previous=self._strip_images(), info=self.info, reason=reason)


@dataclass(kw_only=True, frozen=True, slots=True)
class PlacingPlacement(_PlacementCommon[AlignedPlacement]):
    def as_placed(self) -> PlacedPlacement:
        return self.previous.as_placed()


@dataclass(kw_only=True, frozen=True, slots=True)
class PlacedPlacement(_PlacementCommon[AlignedPlacement]):
    pass


type DiscardablePlacement = PickedPlacement | PickFailedPlacement | AlignedPlacement | AlignFailedPlacement


def is_discardable(placement: Placement) -> TypeGuard[DiscardablePlacement]:
    return isinstance(placement, DiscardablePlacement.__value__)


@dataclass(kw_only=True, frozen=True, slots=True)
class DiscardingPlacement(_PlacementCommon[DiscardablePlacement]):
    reason: str | None = None

    def as_discarded(self):
        return DiscardedPlacement(previous=self.previous, info=self.info, reason=self.reason)


@dataclass(kw_only=True, frozen=True, slots=True)
class DiscardedPlacement(_PlacementCommon[DiscardablePlacement]):
    reason: str | None = None

    def as_before_feed(self) -> InitialPlacement:
        return InitialPlacement(info=self.previous.info)

    def as_before_pick(self) -> FedPlacement:
        return self.previous.as_before_pick()


type CancellablePlacement = (
    InitialPlacement
    | FeedingPlacement
    | FedPlacement
    | FeedFailedPlacement
    | PickingPlacement
    | PickFailedPlacement
    | PickedPlacement
    | AligningPlacement
    | AlignFailedPlacement
    | AlignedPlacement
    | PlacingPlacement
    | PlacedPlacement
    | DiscardingPlacement
    | DiscardedPlacement
)


def is_cancellable(placement: Placement) -> TypeGuard[CancellablePlacement]:
    return isinstance(placement, CancellablePlacement.__value__)


@dataclass(kw_only=True, frozen=True, slots=True)
class CancelledPlacement(_PlacementCommon[CancellablePlacement]):
    reason: str | None = None


type Placement = (
    InitialPlacement
    | FeedingPlacement
    | FedPlacement
    | FeedFailedPlacement
    | PickingPlacement
    | PickFailedPlacement
    | PickedPlacement
    | AligningPlacement
    | AlignFailedPlacement
    | AlignedPlacement
    | PlacingPlacement
    | PlacedPlacement
    | DiscardingPlacement
    | DiscardedPlacement
    | CancelledPlacement
)

type AlignablePlacement = PickedPlacement | AlignedPlacement | AlignFailedPlacement


def is_alignable(placement: Placement) -> TypeGuard[AlignablePlacement]:
    return isinstance(placement, AlignablePlacement.__value__)


type CompletedPlacement = CancelledPlacement | PlacedPlacement


def is_completed(placement: Placement) -> TypeGuard[CompletedPlacement]:
    return isinstance(placement, CompletedPlacement.__value__)


type FailedPlacement = FeedFailedPlacement | PickFailedPlacement | AlignFailedPlacement


def is_failed(placement: Placement) -> TypeGuard[FailedPlacement]:
    return isinstance(placement, FailedPlacement.__value__)


type SupportsAsBeforeFeed = FedPlacement | FeedFailedPlacement | DiscardedPlacement


def supports_as_before_feed(placement: Placement) -> TypeGuard[SupportsAsBeforeFeed]:
    return isinstance(placement, SupportsAsBeforeFeed.__value__)


type SupportsAsBeforePick = (
    PickedPlacement | PickFailedPlacement | AlignedPlacement | AlignFailedPlacement | DiscardedPlacement
)


def supports_as_before_pick(placement: Placement) -> TypeGuard[SupportsAsBeforePick]:
    return isinstance(placement, SupportsAsBeforePick.__value__)


type SupportsAsBeforeAlign = AlignedPlacement | AlignFailedPlacement


def supports_as_before_align(placement: Placement) -> TypeGuard[SupportsAsBeforeAlign]:
    return isinstance(placement, SupportsAsBeforeAlign.__value__)
