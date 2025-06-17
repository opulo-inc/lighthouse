# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Implementation of the preflight workflow actions, the most complex part. :)"""

# TODO: Consider moving the parts of this that interact with `PickAndPlace` into another module and reducing this
# to largely an adapter. The actions that use `pnp` also interact with the `JobReport`, so it would make sense to keep
# those together, maybe some use-case types?

from __future__ import annotations

from collections.abc import Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import override

from glimmer.common.canvas2d import IImageBitmap, SupportsToImage
from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec2
from glimmer.dogfood.core import workflow
from glimmer.dogfood.models import PhotonFeeders
from glimmer.dogfood.models.job import Job
from glimmer.dogfood.models.job_report import (
    CalibratedNozzleOffset,
    JobReport,
    MeasuredBoardPose,
    MeasuredFiducial,
    MechanicallyHomed,
    SetFeederPickXYZ,
    VisuallyHomed,
)
from glimmer.pnp.errors import DetectionError, PickAndPlaceError
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.vision.fiducial_detection import FiducialDetector

from ._workflow import IActions
from .types import CameraName, IProvider, Jogger, Measurement, NozzleName, PromptContext, State


@dataclass(kw_only=True)
class WorkflowActions(IActions):
    provider: IProvider = field(repr=False)

    # TODO: Consider making state immutable.
    state: State = field(repr=False)
    on_state_changed: Emitter[State] = field(init=False, repr=False, default_factory=Emitter)

    def notify_state_changed(self):
        self.on_state_changed.fire(self.state)

    @property
    def job(self) -> Job:
        return self.provider.job

    @property
    def report(self) -> JobReport:
        return self.provider.job.report

    @property
    def feeders(self) -> PhotonFeeders:
        return self.provider.feeders

    @property
    def pnp(self) -> PickAndPlace:
        return self.provider.pnp

    # Accessors

    @override
    def get_boards_and_fiducials_to_check(self) -> Mapping[str, Sequence[str]]:
        boards = self.job.enabled_boards_without_measured_pose
        return {board.name: list(board.enabled_fiducials.keys()) for board in boards.values()}

    @override
    def get_feeders_to_check(self) -> Sequence[str]:
        return [feeder.name for feeder in self.feeders.enabled_feeders()]

    @override
    def must_check_feeders(self) -> bool:
        return any(self.feeders.enabled_but_not_ready_feeders())

    @override
    def must_mechanical_home(self) -> bool:
        return not self.pnp.is_homed()

    @override
    def must_visual_home(self) -> bool:
        return not self.pnp.is_xy_calibrated()

    # Callbacks

    @workflow.action
    @override
    def set_prompt_context(
        self,
        nozzle: str | None = None,
        board_name: str | None = None,
        feeder_name: str | None = None,
        fiducial_name: str | None = None,
    ) -> None:
        self.state.prompt_context = PromptContext(
            nozzle=nozzle,
            board_name=board_name,
            feeder_name=feeder_name,
            fiducial_name=fiducial_name,
        )
        self.notify_state_changed()

    @workflow.action
    @override
    def on_mechanical_home_checked(self, *, skipped: bool) -> None:
        self.state.steps.check_mechanical_home = "skipped" if skipped else "complete"
        self.state.steps.check_visual_home = "pending"
        self.notify_state_changed()

    @workflow.action
    @override
    def on_visual_home_checked(self, *, skipped: bool) -> None:
        self.state.steps.check_visual_home = "skipped" if skipped else "complete"
        self.state.steps.check_nozzles = "pending"
        self._clear_measurement()
        self.notify_state_changed()

    @workflow.action
    @override
    def on_nozzle_offset_checked(self, *, nozzle: NozzleName, skipped: bool) -> None:
        if not skipped:
            self.state.checked_nozzles.add(nozzle)
        self._clear_measurement()
        self.notify_state_changed()

    @workflow.action
    @override
    def on_nozzles_checked(self, *, skipped: bool) -> None:
        self.state.steps.check_nozzles = "skipped" if skipped else "complete"
        self.state.steps.check_feeders = "pending"
        self.notify_state_changed()

    @workflow.action
    @override
    def on_feeder_checked(self, *, feeder_name: str, skipped: bool) -> None:
        if not skipped:
            self.state.checked_feeders.add(feeder_name)
        self._clear_measurement()
        self.notify_state_changed()

    @workflow.action
    @override
    def on_feeders_checked(self, *, skipped: bool) -> None:
        self.state.steps.check_feeders = "skipped" if skipped else "complete"
        self.state.steps.check_boards = "pending"
        self._clear_measurement()
        self.notify_state_changed()

    @workflow.action
    @override
    def on_board_checked(self, *, board_name: str, skipped: bool) -> None:
        if not skipped:
            self.state.checked_boards.add(board_name)
        self._clear_measurement()
        self.notify_state_changed()

    @workflow.action
    @override
    def on_boards_checked(self, *, skipped: bool) -> None:
        self.state.steps.check_boards = "skipped" if skipped else "complete"
        self.state.steps.check_flight = "pending"
        self._clear_measurement()
        self.notify_state_changed()

    @workflow.action
    @override
    def on_flight_checked(self, *, continue_: bool) -> None:
        self.state.steps.check_flight = "complete" if continue_ else "skipped"
        self.notify_state_changed()

    # Actions

    @workflow.action
    @override
    def mechanical_home(self):
        self.pnp.home()
        self.report.add(MechanicallyHomed())

    @contextmanager
    def _measurement_context(self, camera: CameraName, jogger: Jogger):
        was_jogged = self._start_measurement(jogger=jogger)
        ctx = _MeasurementContext(was_jogged=was_jogged, camera=camera, jogger=jogger)

        try:
            yield ctx
        finally:
            self._finish_measurement(ctx)

    def _start_measurement(self, jogger: Jogger) -> bool:
        was_jogged = self.state.jogger.was_jogged if self.state.jogger else False
        self.state.jogger = jogger
        self.state.measurement = None
        self.notify_state_changed()
        return was_jogged

    def _finish_measurement(self, context: _MeasurementContext):
        if context.position is None:
            match name := context.jogger.name:
                case "head":
                    context.position = self.pnp.head_position()
                case "left" | "right":
                    context.position = self.pnp.nozzle_position(name).xy

        if (image := context.image_or_error_image) is not None:
            self.provider.set_vision_snapshot(image)

        self.state.jogger = context.jogger
        self.state.measurement = context.to_measurement()

        self.notify_state_changed()

    def _clear_measurement(self):
        self.state.jogger = None
        self.state.measurement = None
        self.notify_state_changed()

    @workflow.action
    @override
    def visual_home(self) -> bool:
        with self._measurement_context(camera="top", jogger=Jogger.create_head_xy()) as ctx:
            try:
                result = self.pnp.calibrate_xy(use_current_position=ctx.was_jogged)

            except (PickAndPlaceError, DetectionError) as err:
                # TODO: This should still be added to the report.
                ctx.error = err
                return False

            else:
                ctx.image = result.annotated_image
                ctx.position = result.final_position
                self.report.add(VisuallyHomed.create_from_result(result))
                return True

    @workflow.action
    @override
    def calibrate_nozzle_offset(self, nozzle: NozzleName) -> bool:
        with self._measurement_context(camera="bottom", jogger=Jogger.create_nozzle_xy(nozzle)) as ctx:
            try:
                result = self.pnp.calibrate_nozzle_offset(nozzle, use_current_position=ctx.was_jogged)

            except (PickAndPlaceError, DetectionError) as err:
                # TODO: This should still be added to the report.
                ctx.error = err
                return False

            else:
                ctx.image = result.annotated_image
                ctx.position = result.final_position
                self.report.add(CalibratedNozzleOffset.create_from_result(result=result, nozzle=nozzle))

        return True

    @workflow.action
    @override
    def measure_board_fiducial(self, board_name: str, fiducial_reference: str) -> bool:
        fiducial = self.job.boards[board_name].config.fiducials[fiducial_reference]
        rough_pose = self.job.boards[board_name].get_rough_fiducial_pose(fiducial_reference)
        rough_position = rough_pose.world_position

        detector = FiducialDetector(
            diameter_mm=fiducial.diameter,
            light_sensitivity=fiducial.light_sensitivity,
        )
        seeker = self.pnp.create_fiducial_seeker(detection_fn=detector)

        with self._measurement_context("top", Jogger.create_head_xy()) as ctx:
            starting_position = rough_position if not ctx.was_jogged else self.pnp.head_position()

            try:
                result = seeker.seek(starting_position=starting_position)

            except (PickAndPlaceError, DetectionError) as err:
                # TODO: This should still be added to the report.
                ctx.error = err
                return False

            world_position = result.final_position
            ctx.image = result.annotated_image
            ctx.position = world_position

        self.job.boards[board_name].add_fiducial_measurement(
            fiducial_name=fiducial_reference,
            world_position=world_position,
        )
        self.report.add(
            MeasuredFiducial.create_from_result(
                result=result, board_name=board_name, fiducial_reference=fiducial_reference
            )
        )

        return True

    @workflow.action
    @override
    def save_board_pose(self, board_name: str):
        pose = self.job.boards[board_name].calculate_pose()
        self.report.add(MeasuredBoardPose(board_name=board_name, board_pose=pose))
        self.notify_state_changed()

    @workflow.action
    @override
    def initialize_feeders(self) -> bool:
        self.provider.initialize_feeders()
        return True

    @workflow.action
    @override
    def check_feeder_present(self, feeder_name: str) -> bool:
        feeder = self.feeders.feeders[feeder_name]

        if feeder.is_present():
            return True

        # if it's not already present, try to initialize it and check again.
        result = feeder.initialize()

        self.notify_state_changed()
        return result

    @workflow.action
    @override
    def check_feeder_has_pick_xyz(self, feeder_name: str) -> bool:
        feeder = self.feeders.feeders[feeder_name]
        return feeder.pick_xyz is not None

    @workflow.action
    @override
    def move_to_feeder_pick_xyz(self, feeder_name: str):
        feeder = self.feeders.feeders[feeder_name]

        xyz = feeder.pick_xyz
        assert xyz is not None, "feeder must have a pick XYZ defined"

        # TODO: The feeder should keep this information handy.
        if feeder.part_name and (part := self.job.config.job.parts.get(feeder.part_name)) is not None:
            nozzle = part.nozzle
        else:
            nozzle = "left"

        self.state.jogger = Jogger.create_nozzle_xyz(nozzle=nozzle)
        self.notify_state_changed()

        self.pnp.move_nozzle_xy(nozzle, *xyz.xy, safe_z=True)
        self.pnp.move_nozzle_z(nozzle, xyz.z)
        self.notify_state_changed()

    @workflow.action
    @override
    def save_feeder_pick_xyz(self, feeder_name: str):
        feeders_config = self.job.config.feeders
        feeder_config = feeders_config.feeders[feeder_name]
        feeder = self.feeders.feeders[feeder_name]

        pick_xyz = self.pnp.nozzle_position("left")

        # TODO: This should probably be handled by a feeders model/domain.
        feeder_config.pick_xyz = pick_xyz
        feeder.pick_xyz = pick_xyz

        self.report.add(SetFeederPickXYZ(feeder_name=feeder_name, pick_xyz=pick_xyz))
        self.notify_state_changed()


@dataclass(kw_only=True)
class _MeasurementContext:
    was_jogged: bool
    camera: CameraName
    jogger: Jogger
    image: SupportsToImage | None = None
    error: PickAndPlaceError | DetectionError | None = None
    position: Vec2 | None = None

    @property
    def image_or_error_image(self) -> IImageBitmap | SupportsToImage | None:
        if self.image is not None:
            return self.image
        if self.error is not None and isinstance(self.error, DetectionError):
            return self.error.image
        return None

    def to_measurement(self) -> Measurement:
        return Measurement(
            camera=self.camera,
            position=self.position or Vec2(0, 0),
            error=str(self.error) if self.error else None,
            has_image=self.image_or_error_image is not None,
        )
