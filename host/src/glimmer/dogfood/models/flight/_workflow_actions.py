# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from loglady import Logger

from glimmer.common import logging
from glimmer.common.events import Emitter
from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.dogfood.core import workflow
from glimmer.dogfood.models import PartConfig, PhotonFeeders
from glimmer.dogfood.models.job import Board, Job, PlaceablePlacement
from glimmer.dogfood.models.job_report import (
    FedPart,
    FinishedBoard,
    FinishedPlacement,
    JobReport,
    ManuallyAlignedPart,
    NonvisuallyAlignedPart,
    PickedPart,
    PlacedPart,
    StartedBoard,
    StartedPlacement,
    VisuallyAlignedPart,
)
from glimmer.dogfood.models.jogger import Jogger, JoggerType
from glimmer.pnp.errors import DetectionError, PickAndPlaceError
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.vision.part_detection import PartDetector

from ._workflow_steps import IActions
from .types import IProvider, MeasurementState, ProgressContext, State


@dataclass(kw_only=True)
class WorkflowActions(IActions):
    provider: IProvider = field(repr=False)

    # TODO: Consider making state immutable.
    state: State = field(repr=False)
    on_state_changed: Emitter[State] = field(init=False, repr=False, default_factory=Emitter)

    jogger: Jogger | None = field(init=False, default=None, repr=False)

    _log: Logger = field(init=False, repr=False, default_factory=lambda: logging.bind(prefix="preflight.actions"))

    def notify_state_changed(self):
        self.state.jogger = self.jogger.state if self.jogger is not None else None
        self.on_state_changed.fire(self.state)

    def create_jogger(self, type: JoggerType, **kwargs):
        self.jogger = Jogger.create(self.pnp, type=type, **kwargs)
        self.jogger.on_state_changed.event(lambda _: self.notify_state_changed())

    def clear_jogger(self):
        self.jogger = None

    @property
    def job(self) -> Job:
        return self.provider.job

    @property
    def feeders(self) -> PhotonFeeders:
        return self.provider.feeders

    @property
    def pnp(self) -> PickAndPlace:
        return self.provider.pnp

    @property
    def report(self) -> JobReport:
        return self.job.report

    @override
    def boards(self) -> dict[str, Board]:
        return self.job.enabled_boards

    @workflow.action
    @override
    def set_context(self, context: ProgressContext):
        self.state.context = context
        self.notify_state_changed()

    @workflow.action
    @override
    async def set_complete(self):
        self.state.complete = True
        self.notify_state_changed()

    @override
    def on_board_started(self, board: Board) -> None:
        self.state.context.board_name = board.name
        self.report.add(StartedBoard(board_name=board.name, board_pose=board.pose))

    @override
    def on_board_finished(self, board: Board) -> None:
        self.report.add(FinishedBoard(board_name=board.name))

    @override
    def on_placement_started(self, placement: PlaceablePlacement) -> None:
        self.state.part = placement.part
        self.state.context.placement_reference = placement.reference
        self.state.context.part_name = placement.part.name
        self.state.context.nozzle = placement.part.nozzle
        self.report.add(
            StartedPlacement(
                board_name=placement.board_name,
                placement_reference=placement.reference,
                placement_pose=placement.pose,
            )
        )

    @override
    def on_placement_finished(self, placement: PlaceablePlacement) -> None:
        self.state.context.placement_reference = None
        self.state.context.nozzle = None
        self.state.context.part_name = None
        self.state.context.feeder_name = None
        self.state.context.pick_xyz = None
        self.state.context.place_xyz = None
        self.state.part = None
        self.report.add(
            FinishedPlacement(
                board_name=placement.board_name,
                placement_reference=placement.reference,
            )
        )

    @workflow.action
    @override
    def park(self) -> None:
        self.pnp.move_xy(*self.pnp.settings.homing_fiducial_position, safe_z=True)

    @override
    def on_feed_part_started(self, part_config: PartConfig) -> None:
        feeder = self.feeders.feeder_for_part(part_config.name)
        if feeder is not None:
            self.state.context.feeder_name = feeder.name

    @override
    def on_feed_part_finished(self, part_config: PartConfig, pick_xyz: Vec3) -> None:
        self.state.context.pick_xyz = pick_xyz

    @workflow.action
    @override
    def feed_part(self, part_config: PartConfig) -> Vec3:
        result = self.feeders.feed_part(part_config.name)
        self.state.context.feeder_name = result.feeder_name
        self.report.add(
            FedPart(
                board_name=self.state.context.board_name or "",
                placement_reference=self.state.context.placement_reference or "",
                feeder_name=result.feeder_name,
                pick_xyz=result.pick_xyz,
            )
        )
        return result.pick_xyz

    @workflow.action
    @override
    def pick(self, nozzle: str, xyz: Vec3) -> None:
        self.state.context.nozzle = nozzle
        self.state.context.pick_xyz = xyz
        self.pnp.pick_part(nozzle=nozzle, x=xyz.x, y=xyz.y, z=xyz.z)
        self.report.add(
            PickedPart(
                board_name=self.state.context.board_name or "",
                placement_reference=self.state.context.placement_reference or "",
                nozzle=nozzle,
                feeder_name=self.state.context.feeder_name or "",
                pick_xyz=xyz,
            )
        )

    @workflow.action
    @override
    def visual_align(self, nozzle: str, part_config: PartConfig, target_rotation: Angle) -> bool:
        assert self.state.part == part_config

        part = self.state.part
        assert part is not None

        detector = PartDetector(
            part_diameter_mm=part.diameter,
            light_sensitivity=part.light_sensitivity,
        )

        self.create_jogger(JoggerType.part_xyr)
        self.state.measurement = None
        self.notify_state_changed()

        try:
            result = self.pnp.align_part(
                nozzle=nozzle,
                detector=detector,
                target_rotation=target_rotation,
            )
        except DetectionError as err:
            err.save_chart("failed.png")
            # TODO: This should be added to the report and to the job.
            self._log.error(msg="Failed to visually align part", nozzle=nozzle, part=part_config)
            self.provider.set_vision_snapshot(err.image)
            self.state.measurement = MeasurementState(has_image=True, error=str(err))
            return False
        except PickAndPlaceError as err:
            # TODO: This should be added to the report and to the job.
            self._log.error(msg="Failed to visually align part", nozzle=nozzle, part=part_config)
            self.state.measurement = MeasurementState(error=str(err))
            return False
        finally:
            self.notify_state_changed()

        self.state.measurement = MeasurementState(has_image=True)

        self.report.add(
            VisuallyAlignedPart.create_from_result(
                part=part_config,
                board_name=self.state.context.board_name or "",
                placement_reference=self.state.context.placement_reference or "",
                nozzle=nozzle,
                result=result,
                part_pose=self.pnp.get_part_pose(nozzle) or (Vec2.zero(), Angle(degrees=0)),
            )
        )

        self.provider.set_vision_snapshot(result.annotated_image)

        return True

    @workflow.action
    @override
    def manual_align(self, nozzle: str, part_config: PartConfig, target_rotation: Angle):
        self.pnp.capture_aligned_part_pose(nozzle=nozzle)
        self.report.add(
            ManuallyAlignedPart(
                part=part_config,
                board_name=self.state.context.board_name or "",
                placement_reference=self.state.context.placement_reference or "",
                nozzle=nozzle,
                part_pose=self.pnp.get_part_pose(nozzle) or (Vec2.zero(), Angle(degrees=0)),
                target_rotation=target_rotation,
                nozzle_position=self.pnp.nozzle_position(nozzle).xy,
                nozzle_rotation=self.pnp.nozzle_rotation("left"),
            )
        )

    @workflow.action
    @override
    def nonvisual_align(self, nozzle: str, part_config: PartConfig, target_rotation: Angle) -> bool:
        self.pnp.rotate_nozzle(nozzle=nozzle, rotation=target_rotation)
        self.pnp.capture_unaligned_part_pose(nozzle=nozzle)
        self.report.add(
            NonvisuallyAlignedPart(
                part=part_config,
                board_name=self.state.context.board_name or "",
                placement_reference=self.state.context.placement_reference or "",
                nozzle=nozzle,
                part_pose=self.pnp.get_part_pose(nozzle) or (Vec2.zero(), Angle(degrees=0)),
                target_rotation=target_rotation,
                nozzle_position=self.pnp.nozzle_position(nozzle).xy,
                nozzle_rotation=self.pnp.nozzle_rotation("left"),
            )
        )
        return True

    @override
    def on_place_started(self, placement: PlaceablePlacement, place_xyz: Vec3) -> None:
        self.clear_jogger()
        self.state.context.place_xyz = place_xyz

    @override
    def on_place_finished(self, placement: PlaceablePlacement) -> None:
        pass

    @workflow.action
    @override
    def get_place_xyz(self, placement: PlaceablePlacement) -> Vec3:
        thickness = placement.part.thickness
        xy = placement.pose.world_position
        xyz = Vec3(xy.x, xy.y, self.pnp.settings.workplane_z + thickness)
        return xyz

    @workflow.action
    @override
    def place(self, nozzle: str, xyz: Vec3) -> None:
        self.pnp.place_posed_part(
            nozzle=nozzle,
            x=xyz.x,
            y=xyz.y,
            z=xyz.z,
        )
        self.report.add(
            PlacedPart(
                board_name=self.state.context.board_name or "",
                placement_reference=self.state.context.placement_reference or "",
                nozzle=nozzle,
                place_xyz=xyz,
            )
        )

    @workflow.action
    @override
    def discard(self, nozzle: str) -> None:
        self.pnp.discard_part(nozzle=nozzle)
        # TODO: Add to report
