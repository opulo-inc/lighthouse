# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Implementation of the preflight workflow actions, the most complex part. :)"""

# TODO: Consider moving the parts of this that interact with `PickAndPlace` into another module and reducing this
# to largely an adapter. The actions that use `pnp` also interact with the `JobReport`, so it would make sense to keep
# those together, maybe some use-case types?

from __future__ import annotations

import contextlib
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import override

from loglady import Logger

from glimmer.common import logging
from glimmer.common.canvas2d import IImageBitmap, SupportsToImage
from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec2, Vec2Like
from glimmer.dogfood.core import workflow
from glimmer.dogfood.models import PhotonFeeders
from glimmer.dogfood.models.job import Job
from glimmer.dogfood.models.job_report import (
    CalibratedNozzleOffset,
    JobReport,
    ManuallyLocatedFiducial,
    MeasuredBoardPose,
    MeasuredFiducial,
    MechanicallyHomed,
    SetFeederPickXYZ,
    VisuallyHomed,
)
from glimmer.pnp._pnp_robots import BottomCameraCalibrationRobot
from glimmer.pnp.calibration.bottom_camera_calibration import BottomCameraCalibrator
from glimmer.pnp.errors import DetectionError, PickAndPlaceError
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.vision.fiducial_detection import FiducialDetector

from ._workflow_steps import IActions
from .types import (
    BoardToCheck,
    CameraName,
    FeederToCheck,
    FiducialToCheck,
    IProvider,
    Jogger,
    JoggerType,
    MeasurementState,
    NozzleName,
    NozzleToCheck,
    State,
)


@dataclass(kw_only=True, slots=True)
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
    def report(self) -> JobReport:
        return self.provider.job.report

    @property
    def feeders(self) -> PhotonFeeders:
        return self.provider.feeders

    @property
    def pnp(self) -> PickAndPlace:
        return self.provider.pnp

    #
    # Check mechanical home step
    #

    @workflow.action
    @override
    def on_start_check_mechanical_home(self) -> None:
        self.state.progression.check_mechanical_home = "pending"
        self.notify_state_changed()

    @workflow.action
    @override
    def on_finish_check_mechanical_home(self, *, skipped: bool) -> None:
        self.state.progression.check_mechanical_home = "skipped" if skipped else "complete"
        self.state.progression.check_visual_home = "pending"
        self.notify_state_changed()

    @override
    def must_mechanical_home(self) -> bool:
        return not self.pnp.is_homed()

    @workflow.action
    @override
    def mechanical_home(self):
        self.pnp.home()
        self.report.add(MechanicallyHomed())

    #
    # Check visual home step
    #

    @workflow.action
    @override
    def on_start_check_visual_home(self) -> None:
        self.state.progression.check_visual_home = "pending"
        self.create_jogger(JoggerType.head_xy, initial_xyz=(*self.pnp.settings.homing_fiducial_position, 0))
        self.notify_state_changed()

    @workflow.action
    @override
    def on_finish_check_visual_home(self, *, skipped: bool = False) -> None:
        self.state.progression.check_visual_home = "skipped" if skipped else "complete"
        self.clear_jogger()
        self.state.measurement = None
        self.notify_state_changed()

    @override
    def must_visual_home(self) -> bool:
        return not self.pnp.is_xy_calibrated()

    @workflow.action
    @override
    def visual_home(self) -> bool:
        assert self.jogger is not None

        with self._measurement_context(camera="top") as ctx:
            try:
                result = self.pnp.calibrate_xy(
                    use_current_position=self.jogger.state.was_jogged,
                )

            except (PickAndPlaceError, DetectionError) as err:
                # TODO: This should still be added to the report.
                ctx.error = err
                return False

            else:
                ctx.result_image = result.annotated_image
                ctx.position = result.final_position
                self.report.add(VisuallyHomed.create_from_result(result))
                return True

    #
    # Check nozzles / bottom camera step
    #

    @workflow.action
    @override
    def on_start_check_primary_nozzle(self) -> None:
        self.state.progression.check_nozzles = "pending"
        self.state.check_nozzles.nozzles = {
            "left": NozzleToCheck(name="left", offset=self.pnp.settings.nozzles["left"].offset),
            "right": NozzleToCheck(name="right", offset=self.pnp.settings.nozzles["right"].offset),
        }
        self.notify_state_changed()

    @workflow.action
    @override
    def on_finish_check_primary_nozzle(self, *, skipped: bool):
        self.notify_state_changed()

    @workflow.action
    @override
    def on_start_check_other_nozzles(self) -> None:
        self.notify_state_changed()

    @override
    def primary_nozzle_to_check(self) -> NozzleToCheck:
        return self.state.check_nozzles.nozzles["left"]

    @override
    def other_nozzles_to_check(self) -> Mapping[NozzleName, NozzleToCheck]:
        return {k: v for k, v in self.state.check_nozzles.nozzles.items() if k != "left"}

    @workflow.action
    @override
    def on_start_check_nozzle(self, nozzle: NozzleToCheck) -> None:
        self.state.check_nozzles.nozzle = nozzle
        self.create_jogger(
            JoggerType.nozzle_xy,
            nozzle=nozzle.name,
            initial_xyz=(*self.pnp.bottom_camera_position(), self.pnp.settings.bottom_camera.focal_plane_z),
        )
        self.notify_state_changed()

    @workflow.action
    @override
    def calibrate_nozzle_offset(self, nozzle: NozzleToCheck) -> bool:
        assert self.jogger is not None

        if not self.jogger.state.was_jogged:
            self.pnp.move_nozzle_to_bottom_camera(nozzle.name)
            self.jogger.capture_initial_position()
            use_current_position = False
        else:
            use_current_position = True

        with self._measurement_context(camera="bottom") as ctx:
            try:
                result = self.pnp.calibrate_nozzle_offset(
                    nozzle.name,
                    use_current_position=use_current_position,
                )

            except (PickAndPlaceError, DetectionError) as err:
                # TODO: This should still be added to the report.
                ctx.finish(err)
                return False

            else:
                # TODO: pnp.calibrate_nozzle_offset should return offset in the result so we don't have to dig for it.
                nozzle.offset = self.pnp.settings.nozzles[nozzle.name].offset
                ctx.finish(result.annotated_image, final_position=result.final_position)
                self.report.add(
                    CalibratedNozzleOffset.create_from_result(result=result, nozzle=nozzle.name, offset=nozzle.offset)
                )

        return True

    @workflow.action
    @override
    def move_nozzle_to_datum(self, nozzle: NozzleToCheck) -> None:
        datum_xy = self.pnp.settings.homing_fiducial_position
        datum_z = self.pnp.settings.workplane_z

        self.pnp.move_nozzle_xy(nozzle.name, *datum_xy, safe_z=True)
        self.pnp.move_nozzle_z(nozzle.name, datum_z)
        self.create_jogger(
            JoggerType.nozzle_xyz,
            nozzle=nozzle.name,
            initial_xyz=(*datum_xy, datum_z),
        )

        self.state.measurement = None
        self.notify_state_changed()

    @workflow.action
    @override
    def save_nozzle_offset(self, nozzle: NozzleToCheck) -> None:
        if self.jogger is not None and self.jogger.state.was_jogged:
            match self.jogger.state.type:
                case JoggerType.nozzle_xy:
                    # Adjusted offset during visual calibration
                    camera_xy: Vec2 = self.pnp.bottom_camera_position()
                    calibrated_offset = self.pnp.settings.nozzles[nozzle.name].offset
                    manual_offset = camera_xy - self.pnp.head_position()

                case JoggerType.nozzle_xyz:
                    # Adjust offset during datum board check
                    datum_xy: Vec2 = self.pnp.settings.homing_fiducial_position
                    calibrated_offset = self.pnp.settings.nozzles[nozzle.name].offset
                    manual_offset = datum_xy - self.pnp.head_position()

                case _:
                    msg = "invalid jogger type"
                    raise AssertionError(msg)

            self._log.info(
                "manually setting nozzle offset",
                nozzle=nozzle.name,
                calibrated_offset=calibrated_offset,
                manual_offset=manual_offset,
            )

            self.pnp.settings.nozzles[nozzle.name].offset = manual_offset

        # If checking the left nozzle, set the workplane Z to the nozzle's Z.
        if nozzle.name == "left":
            self.pnp.settings.workplane_z = self.pnp.nozzle_position("left").z
            self._log.info("set workplane z from left nozzle", workplane_z=self.pnp.settings.workplane_z)

        nozzle.offset = self.pnp.settings.nozzles[nozzle.name].offset

        self.state.check_nozzles.nozzles[nozzle.name] = nozzle
        self.state.measurement = None
        self.clear_jogger()
        self.notify_state_changed()

    @workflow.action
    @override
    def on_finish_check_nozzle(self, nozzle: NozzleToCheck, *, skipped: bool = False) -> None:
        nozzle.was_checked = True
        self.state.check_nozzles.nozzles[nozzle.name] = nozzle
        self.state.check_nozzles.nozzle = None
        self.state.measurement = None
        self.clear_jogger()
        self.notify_state_changed()

    @workflow.action
    @override
    def on_finish_check_other_nozzles(self, *, skipped: bool) -> None:
        self.state.progression.check_nozzles = "skipped" if skipped else "complete"
        self.state.check_nozzles.nozzle = None
        self.notify_state_changed()

    @workflow.action
    @override
    def on_start_check_bottom_camera(self):
        self.notify_state_changed()

    @workflow.action
    @override
    def on_finish_check_bottom_camera(self, *, skipped: bool):
        self.notify_state_changed()

    @workflow.action
    @override
    async def calibrate_bottom_camera_position(self):
        robot = BottomCameraCalibrationRobot(self.pnp, "left")
        cal = BottomCameraCalibrator(robot)

        cal.step_1_seek_nozzle_to_camera_center()
        cal.step_2_measure_camera_transform()
        cal.step_3_apply_results()

        # TODO: Add this to the job report.

    #
    # Check feeders step
    #

    @workflow.action
    @override
    def on_start_check_feeders(self) -> None:
        self.state.progression.check_feeders = "pending"
        self.provider.initialize_feeders()
        self.state.check_feeders.feeders = {
            feeder.name: FeederToCheck(
                name=feeder.name,
                is_present=feeder.is_present(),
                pick_xyz=feeder.pick_xyz,
                part_name=feeder.part_name,
                # TODO: The nozzle should be easier to get
                nozzle=self.job.config.job.parts[feeder.part_name].nozzle,
            )
            for feeder in self.feeders.enabled_feeders()
            if feeder.part_name is not None
        }
        self.notify_state_changed()

    @override
    def feeders_to_check(self) -> Mapping[str, FeederToCheck]:
        return self.state.check_feeders.feeders

    @workflow.action
    @override
    def on_start_check_feeder(self, feeder: FeederToCheck) -> None:
        self.state.check_feeders.feeder = feeder
        self.create_jogger(JoggerType.pick_xyz, nozzle=feeder.nozzle)
        self.notify_state_changed()

    @workflow.action
    @override
    def refresh_feeder_present(self, feeder: FeederToCheck) -> bool:
        actual_feeder = self.feeders.feeders[feeder.name]

        feeder.is_present = actual_feeder.initialize()

        self.state.check_feeders.feeders[feeder.name] = feeder
        self.notify_state_changed()
        return feeder.is_present

    @workflow.action
    @override
    def move_to_feeder_pick_xyz(self, feeder: FeederToCheck):
        xyz = feeder.pick_xyz or self.pnp.nozzle_position(feeder.nozzle)

        self.pnp.move_nozzle_xy(feeder.nozzle, *xyz.xy, safe_z=True)
        self.pnp.move_nozzle_z(feeder.nozzle, xyz.z)
        self.create_jogger(JoggerType.pick_xyz, nozzle=feeder.nozzle, initial_xyz=xyz)

        self.notify_state_changed()

    @workflow.action
    @override
    def save_feeder_pick_xyz(self, feeder: FeederToCheck):
        feeders_config = self.job.config.feeders
        feeder_config = feeders_config.feeders[feeder.name]
        actual_feeder = self.feeders.feeders[feeder.name]

        pick_xyz = self.pnp.nozzle_position(feeder.nozzle)

        # TODO: This should probably be handled by a feeders model/domain.
        feeder.pick_xyz = pick_xyz
        feeder_config.pick_xyz = pick_xyz
        actual_feeder.pick_xyz = pick_xyz

        self.report.add(SetFeederPickXYZ(feeder_name=feeder.name, pick_xyz=pick_xyz))
        self.state.check_feeders.feeders[feeder.name] = feeder
        self.notify_state_changed()

    @workflow.action
    @override
    def on_finish_check_feeder(self, feeder: FeederToCheck, *, skipped: bool = False) -> None:
        feeder.was_checked = not skipped
        self.state.check_feeders.feeders[feeder.name] = feeder
        self.state.check_feeders.feeder = None
        self.clear_jogger()
        self.notify_state_changed()

    @workflow.action
    @override
    def on_finish_check_feeders(self, *, skipped: bool = False) -> None:
        self.state.progression.check_feeders = "skipped" if skipped else "complete"
        self.state.check_feeders.feeder = None
        self.clear_jogger()
        self.notify_state_changed()

    #
    # Check boards step
    #

    @workflow.action
    @override
    def on_start_check_boards(self) -> None:
        self.state.progression.check_boards = "pending"
        self.state.check_boards.boards = {
            board.name: BoardToCheck(
                name=board.name,
                fiducials={
                    fiducial_name: FiducialToCheck(
                        board_name=board.name,
                        name=fiducial_name,
                        diameter=fiducial.diameter,
                        light_sensitivity=fiducial.light_sensitivity,
                    )
                    for fiducial_name, fiducial in board.enabled_fiducials.items()
                },
                rough_pose=board.rough_pose,
                measured_pose=board.measured_pose,
            )
            for board in self.job.enabled_boards.values()
        }
        self.notify_state_changed()

    @override
    def boards_to_check(self) -> Mapping[str, BoardToCheck]:
        return self.state.check_boards.boards

    @workflow.action
    @override
    def on_start_check_board(self, board: BoardToCheck) -> None:
        self.state.check_boards.board = board
        self.notify_state_changed()

    @workflow.action
    @override
    def on_start_check_fiducial(self, fiducial: FiducialToCheck) -> None:
        self.state.check_boards.fiducial = fiducial
        self.create_jogger(
            JoggerType.head_xy,
        )
        self.notify_state_changed()

    @workflow.action
    @override
    def on_finish_check_fiducial(self, fiducial: FiducialToCheck) -> None:
        self.state.check_boards.fiducial = None
        self.clear_jogger()
        self.state.measurement = None
        self.notify_state_changed()

    @workflow.action
    @override
    def measure_board_fiducial(self, fiducial: FiducialToCheck) -> bool:
        jogger = self.jogger
        assert jogger is not None

        job_board = self.job.boards[fiducial.board_name]

        # NOTE: This is kind gross right now because fiducial can be mutated outside of the normal flow by the user
        # changing the light sensitivity or diameter. This assertion is a trap in the event that we end up re-assigning
        # the fiducial instead of mutating it. If we switch to immutable state or a valuetype for fiducial, this will
        # break.
        assert fiducial is self.state.check_boards.fiducial

        rough_pose = job_board.get_rough_fiducial_pose(fiducial.name)
        rough_position = rough_pose.world_position

        detector = FiducialDetector(
            diameter_mm=fiducial.diameter,
            light_sensitivity=fiducial.light_sensitivity,
        )
        seeker = self.pnp.create_fiducial_seeker(detection_fn=detector)

        starting_position = rough_position if not jogger.state.was_jogged else self.pnp.head_position()
        jogger.set_initial_position((*starting_position, 0))

        self._log.info(
            "measuring board fiducial",
            board=fiducial.board_name,
            fiducial=fiducial.name,
            diameter_mm=fiducial.diameter,
            light_sensitivity=fiducial.light_sensitivity,
            starting_position=starting_position,
        )

        with self._measurement_context("top") as ctx:
            try:
                result = seeker.seek(starting_position=starting_position)

            except (PickAndPlaceError, DetectionError) as err:
                # TODO: This should still be added to the report.
                ctx.finish(err)
                return False

            else:
                world_position = result.final_position
                ctx.finish(result.annotated_image, final_position=result.final_position)

        job_board.add_fiducial_measurement(
            fiducial_name=fiducial.name,
            world_position=world_position,
        )
        self.report.add(
            MeasuredFiducial.create_from_result(
                result=result,
                board_name=fiducial.board_name,
                fiducial_name=fiducial.name,
            )
        )

        return True

    @workflow.action
    @override
    def manually_set_fiducial_location(self, fiducial: FiducialToCheck) -> None:
        job_board = self.job.boards[fiducial.board_name]
        assert fiducial is self.state.check_boards.fiducial
        rough_pose = job_board.get_rough_fiducial_pose(fiducial.name)
        rough_position = rough_pose.world_position
        final_position = self.pnp.head_position()

        self._log.info(
            "manually setting fiducial location",
            board=fiducial.board_name,
            fiducial=fiducial.name,
            position=final_position,
        )

        job_board.add_fiducial_measurement(
            fiducial_name=fiducial.name,
            world_position=final_position,
        )
        self.report.add(
            ManuallyLocatedFiducial(
                board_name=fiducial.board_name,
                fiducial_name=fiducial.name,
                starting_position=rough_position,
                final_position=final_position,
            )
        )

    @workflow.action
    @override
    def save_board_pose(self, board: BoardToCheck):
        actual_board = self.job.boards[board.name]

        if actual_board.can_calculate_pose():
            pose = actual_board.calculate_pose()
        else:
            pose = actual_board.rough_pose
            # TODO: This should be added to the report as a different type.

        self.report.add(MeasuredBoardPose(board_name=board.name, board_pose=pose))

        board.measured_pose = pose
        self.state.check_boards.boards[board.name] = board
        self.notify_state_changed()

    @workflow.action
    @override
    def on_finish_check_board(self, board: BoardToCheck, *, skipped: bool = False) -> None:
        board.was_checked = not skipped
        self.state.check_boards.boards[board.name] = board
        self.state.check_boards.board = None
        self.notify_state_changed()

    @workflow.action
    @override
    def on_finish_check_boards(self, *, skipped: bool = False) -> None:
        self.state.progression.check_boards = "skipped" if skipped else "complete"
        self.state.check_boards.board = None
        self.notify_state_changed()

    #
    # Review step
    #

    @workflow.action
    @override
    def on_start_review(self) -> None:
        self.state.progression.check_flight = "pending"
        self.notify_state_changed()

    @workflow.action
    @override
    def on_finish_review(self, *, continue_: bool) -> None:
        self.state.progression.check_flight = "complete" if continue_ else "skipped"
        self.state.completed = continue_
        self.state.cancelled = not continue_
        self.notify_state_changed()

    @contextlib.contextmanager
    def _measurement_context(self, camera: CameraName):
        ctx = _MeasurementContext()

        self.state.measurement = None
        self.notify_state_changed()

        try:
            yield ctx

        finally:
            if (image := ctx.image) is not None:
                self.provider.set_vision_snapshot(image)

            if self.jogger is not None:
                self.jogger.update_state()
                if ctx.error is not None:
                    self.jogger.jog_back_to_initial_position()

            self.state.measurement = MeasurementState(
                camera=camera,
                position=ctx.position,
                error=str(ctx.error) if ctx.error else None,
                has_image=ctx.image is not None,
            )

            self.notify_state_changed()


@dataclass(kw_only=True)
class _MeasurementContext:
    position: Vec2 | None = None
    result_image: IImageBitmap | SupportsToImage | None = None
    error: PickAndPlaceError | DetectionError | None = None

    @property
    def image(self) -> IImageBitmap | SupportsToImage | None:
        if self.result_image is not None:
            return self.result_image
        if self.error is not None and isinstance(self.error, DetectionError):
            return self.error.image
        return None

    @property
    def error_image(self) -> IImageBitmap | SupportsToImage | None:
        if self.error is not None and isinstance(self.error, DetectionError):
            return self.error.image
        return None

    def finish(
        self,
        image_or_error: IImageBitmap | SupportsToImage | PickAndPlaceError | DetectionError,
        final_position: Vec2Like | None = None,
    ):
        match image_or_error:
            case Exception():
                self.error = image_or_error
            case SupportsToImage() | IImageBitmap():
                self.result_image = image_or_error

        self.position = Vec2(final_position) if final_position is not None else None
