# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, SupportsFloat, override

import pytest
from rich import print

from glimmer.common import resources
from glimmer.common.geometry import Vec2, Vec2Like, Vec3
from glimmer.common.itertools_ext import first
from glimmer.machineio import LumenMotionController, MarlinI2CIO
from glimmer.pnp.board_pose_measurement import BoardPoseMeasurer
from glimmer.pnp.board_posed_placements import BoardPosedPlacements
from glimmer.pnp.placement_info import PlacementInfo
from glimmer.pnp.vision.fiducial_detection import FiducialDetector
from glimmer.pnp.vision.part_detection import PartDetector
from glimmer.simulator import CameraIOShell, LumenModel, Simulator

from .pnp import PickAndPlace
from .types import PickAndPlaceSettings


@pytest.fixture
def simulator(virtual_serial_simulator) -> Simulator:
    return virtual_serial_simulator


@pytest.fixture
def lumen(simulator: Simulator) -> LumenModel:
    return simulator.lumen


@pytest.fixture
def pnp(simulator: Simulator, virtual_serial_simulator_gcodeio) -> PickAndPlace:
    # TODO: Move all this somewhere else so it can be shared with pnp_simulation_test.py
    lumen = simulator.lumen
    gcodeio = virtual_serial_simulator_gcodeio

    simulator.reset()

    motion = LumenMotionController(
        gcodeio=gcodeio,
        i2cio=MarlinI2CIO(gcodeio),
    )
    cameraio = CameraIOShell(simulator_=simulator)

    settings = PickAndPlaceSettings()
    settings.homing_fiducial_position = lumen.datum_xy()
    settings.pick_dwell_time = 0
    settings.place_dwell_time = 0

    settings.bottom_camera.settle_time = 0
    settings.bottom_camera.position = lumen.bottom_camera.xy()
    settings.bottom_camera.pixels_per_mm = lumen.bottom_camera.pixels_per_mm
    settings.bottom_camera.flip_y = lumen.bottom_camera.flip_y
    settings.bottom_camera.image_size = lumen.bottom_camera.image_size

    settings.top_camera.settle_time = 0
    settings.top_camera.pixels_per_mm = lumen.top_camera.pixels_per_mm
    settings.top_camera.flip_y = lumen.top_camera.flip_y
    settings.top_camera.image_size = lumen.top_camera.image_size

    settings.nozzles["left"].offset = Vec2(lumen.left_nozzle.offset)
    settings.nozzles["right"].offset = Vec2(lumen.right_nozzle.offset)

    pnp = PickAndPlace(
        motion=motion,
        cameraio=cameraio,
        settings=settings,
    )

    pnp.set_homed()
    pnp.set_xy_calibrated()
    return pnp


class IFeeder(Protocol):
    def pick_xyz(self) -> Vec3: ...
    def feed(self) -> bool: ...


@dataclass(kw_only=True)
class SimpleSimulatedFeeder(IFeeder):
    lumen: LumenModel
    part: str
    pick_xy: Vec2Like

    @override
    def pick_xyz(self) -> Vec3:
        return Vec3(self.pick_xy, self.lumen.workplane_z)

    @override
    def feed(self) -> bool:
        xyz = self.pick_xyz()
        self.lumen.add_part(self.part, position=xyz.xy, z_bottom=xyz.z)
        return True


@dataclass
class Job:
    boards: dict[str, Board] = field(default_factory=dict)
    feeders: dict[str, Feeder] = field(default_factory=dict)
    parts: dict[str, Part] = field(default_factory=dict)

    @classmethod
    def create_from_tomldata(cls, data: dict):
        job = cls()

        for part_data in data.get("parts", []):
            part = Part(**part_data)
            job.parts[part.name] = part

        for board_data in data.get("boards", []):
            placements = {}
            for placement_data in board_data.pop("placements", []):
                placement = Placement(
                    info=PlacementInfo(
                        reference=placement_data["reference"],
                        value=placement_data["value"],
                        package=placement_data.get("package", ""),
                        position=Vec2(placement_data["position"]),
                        rotation=placement_data["rotation"],
                        side=placement_data.get("side", "top"),
                    ),
                    part=placement_data.get("part"),
                    is_enabled=placement_data.get("is_enabled", True),
                    is_fiducial=placement_data.get("is_fiducial", False),
                )
                placements[placement.info.reference] = placement

            board = Board(placements=placements, **board_data)
            job.boards[board.name] = board

        for feeder_data in data.get("feeders", []):
            feeder = Feeder(**feeder_data)
            job.feeders[feeder.name] = feeder

        return job


@dataclass
class Feeder:
    name: str
    part: str
    type: str
    virtual_feeder_xy: Vec2Like
    virtual_feeder_part: str


@dataclass
class Board:
    name: str = ""
    placements: dict[str, Placement] = field(default_factory=dict)
    rough_position: Vec2Like | None = None
    rough_rotation: Vec2Like | None = None

    def fiducials(self) -> list[Placement]:
        return [p for p in self.placements.values() if p.is_fiducial]


@dataclass
class Placement:
    info: PlacementInfo
    part: str | None
    is_enabled: bool = True
    is_fiducial: bool = False


@dataclass
class Part:
    name: str
    thickness: float
    size: Vec2Like | float
    light_sensitivity: float = 0.1

    def radius(self):
        if isinstance(self.size, SupportsFloat):
            return self.size / 2
        return max(self.size) / 2


def test_rough_impl_sketch(pnp: PickAndPlace, lumen: LumenModel, simulator: Simulator):
    # Setup simulator
    # lumen.add_board("ftp", position=(250, 200))
    lumen.add_board("hydrogen", position=(300, 200), rotation=3)

    simulator.visualizer.render_overview().save("overview.png")

    # Load job
    # job = Job.create_from_tomldata(resources.read_toml("job-ftp.toml"))
    job = Job.create_from_tomldata(resources.read_toml("job-hydrogen.toml"))

    # Setup feeders
    feeders_by_part: dict[str, IFeeder] = {}

    for feeder_info in job.feeders.values():
        assert feeder_info.type == "virtual", "only virtual feeders implemented at the moment"
        feeders_by_part[feeder_info.part] = SimpleSimulatedFeeder(
            lumen=lumen,
            part=feeder_info.virtual_feeder_part,
            pick_xy=feeder_info.virtual_feeder_xy,
        )

    # Initialize motion
    pnp.home()
    pnp.calibrate_xy()
    pnp.calibrate_nozzle_offset(nozzle="left")

    # Triangulate board
    assert len(job.boards) == 1, "only one board at a time at the moment"

    board_info = first(job.boards.values())
    assert board_info.rough_position is not None, "rough position required"

    rough_board_position = Vec2(board_info.rough_position)
    # TODO: Maybe use BoardPosedPlacement with the rough pose (position + rotation) to do this instead of this?
    rough_fiducial_positions = [
        (p.info.reference, Vec2(p.info.position), rough_board_position + Vec2(p.info.position))
        for p in board_info.fiducials()
    ]
    assert len(rough_fiducial_positions) >= 3, "3 or more fiducials required"

    measurer = BoardPoseMeasurer()

    for ref, board_position, rough_position in rough_fiducial_positions:
        detector = FiducialDetector(diameter_mm=1.1, light_sensitivity=0.8)
        seeker = pnp.create_fiducial_seeker(detection_fn=detector, save_timelines=True)

        try:
            measurer.measure_fiducial(
                ref=ref,
                seeker=seeker,
                board_position=board_position,
                approx_world_position=rough_position,
            )
        except:
            simulator.visualizer.render_overview().save("overview.png")
            raise

    board_pose = measurer.estimate_board_pose()

    # Pose placements
    placement_infos = {p.info.reference: p.info for p in board_info.placements.values()}
    placement_poses = BoardPosedPlacements(board_pose=board_pose, placements=placement_infos.values())

    # Feed, pick, align, and place items
    for reference, placement in board_info.placements.items():
        if not placement.is_enabled or placement.part is None:
            continue

        part = job.parts.get(placement.part)
        # TODO: Have Job validate this.
        # assert part is not None, f"placement {reference} does not have a valid part {placement.part}"
        if part is None:
            continue

        # Feed
        feeder = feeders_by_part.get(part.name)
        # TODO: Have Job validate this.
        # assert feeder is not None, f"part {part.name} requires a feeder"
        if feeder is None:
            continue

        assert feeder.feed(), "feeder must feed a part to continue"

        # Pick
        pick_xyz = feeder.pick_xyz()
        pnp.pick_part("left", pick_xyz.x, pick_xyz.y, pick_xyz.z)

        # Align
        pose = placement_poses[reference]
        target_rotation = pose.world_rotation()
        detector = PartDetector(
            # TODO: make PartDetector's part_radius use mm instead of pixels.
            part_radius=part.radius() * pnp.settings.bottom_camera.pixels_per_mm * 1.1,
            light_sensitivity=part.light_sensitivity,
        )

        # TODO: Check result
        result = pnp.align_part(
            nozzle="left",
            detector=detector,
            target_rotation=target_rotation,
        )
        result.create_timeline_chart().save(f"{reference}.png")

        # Place
        target_position = pose.world_position()
        pnp.place_posed_part(
            "left",
            target_position.x,
            target_position.y,
            pnp.settings.workplane_z,
        )

    # Capture result
    lumen.move_to_datum()
    board_view = simulator.visualizer.render_board()
    board_view.save("board.png")
