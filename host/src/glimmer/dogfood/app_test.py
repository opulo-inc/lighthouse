# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from dataclasses import dataclass
from pathlib import Path
from types import EllipsisType
from typing import override

import pytest

import glimmer.simulator
from glimmer.cameraio import ICameraIO
from glimmer.common import resources
from glimmer.common.geometry import Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.itertools_ext import first
from glimmer.machineio import (
    IMachineIO,
    LumenMotionController,
    MachineIOStub,
    MarlinI2CIO,
    MarlinRS485IO,
)
from glimmer.photonio import PhotonIO
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.pnp_simulation import create_settings_from_simulator

from . import flight_workflow, preflight_workflow
from .app import DogfoodApp, ILumen
from .flight_simulation import FlightSimulation


@pytest.fixture
def simulator(virtual_serial_simulator) -> glimmer.simulator.Simulator:
    return virtual_serial_simulator


# TODO: Move this into machineio/simulator and/or machine LumenMachineIO work with this.
@pytest.fixture
def simulator_machineio(virtual_serial_simulator_gcodeio) -> MachineIOStub:
    gcodeio = virtual_serial_simulator_gcodeio
    i2cio = MarlinI2CIO(gcodeio)
    rs485io = MarlinRS485IO(gcodeio)
    return MachineIOStub(
        gcodeio=gcodeio,
        i2cio=i2cio,
        rs485io=rs485io,
        photonio=PhotonIO(rs485io),
        motion=LumenMotionController(gcodeio=gcodeio, i2cio=i2cio),
    )


@pytest.fixture
def lumen_factory(simulator: glimmer.simulator.Simulator, simulator_machineio: MachineIOStub) -> LumenFactoryFixture:
    simulator.reset()

    cameraio = glimmer.simulator.CameraIOShell(simulator_=simulator)

    settings = create_settings_from_simulator(simulator)

    pnp = PickAndPlace(
        motion=simulator_machineio.motion(),
        cameraio=cameraio,
        settings=settings,
    )

    lumen = LumenFactoryFixture(
        simulator=simulator,
        machineio=simulator_machineio,
        cameraio=pnp.cameraio,
        pnp=pnp,
    )

    return lumen


@dataclass
class LumenFactoryFixture(ILumen):
    simulator: glimmer.simulator.Simulator
    machineio: IMachineIO
    cameraio: ICameraIO
    pnp: PickAndPlace

    def __call__(self, settings) -> ILumen:
        # TODO: Do something with settings
        return self

    @override
    def connect(self):
        pass

    @override
    def disconnect(self):
        pass


@pytest.fixture
def app_factory(request, lumen_factory: LumenFactoryFixture) -> Generator[AppFactoryFixture]:
    factory = AppFactoryFixture(lumen_factory=lumen_factory)
    yield factory
    factory.cleanup()


@dataclass
class AppFactoryFixture:
    lumen_factory: LumenFactoryFixture
    app: DogfoodApp | None = None

    @property
    def pnp(self) -> PickAndPlace:
        return self.lumen_factory.pnp

    @property
    def simulator(self) -> glimmer.simulator.Simulator:
        return self.lumen_factory.simulator

    @property
    def sim_lumen(self) -> glimmer.simulator.Lumen:
        return self.simulator.lumen

    @property
    def sim_photon(self) -> glimmer.simulator.Photon:
        return self.simulator.lumen.photon

    def cleanup(self):
        if self.app is None:
            return
        self.app.shutdown()

    def __call__(
        self,
        *,
        config_path: Path | str,
    ) -> DogfoodApp:
        if isinstance(config_path, str):
            config_path = resources.path(f"configs/{config_path}")

        self.app = app = DogfoodApp(
            lumen_factory=self.lumen_factory,
            settings_path=config_path / "settings.toml",
            job_config_path=config_path / "job.toml",
            feeders_config_path=config_path / "feeders.toml",
        )

        app.startup()

        return app


def test_startup_with_basic_configs(app_factory: AppFactoryFixture):
    app = app_factory(config_path="ftp")

    jobcfg = app.get_job_config()
    assert len(jobcfg.boards) == 1
    assert len(first(jobcfg.boards.values()).placements) > 1

    feederscfg = app.get_feeders_config()
    assert len(feederscfg.feeders) > 1


preflight_prompts = preflight_workflow.PromptMessage


def assert_preflight_prompt(
    app: DogfoodApp,
    match_message: str,
    match_options: tuple[preflight_workflow.PromptMessage | str | EllipsisType, ...] = (),
    match_context: dict[str, str | EllipsisType] | None = None,
):
    __tracebackhide__ = True
    return preflight_workflow.assert_prompt(
        app.get_preflight_workflow_prompt(),
        match_message=match_message,
        match_options=match_options,
        match_context=match_context,
    )


def test_preflight_setup(app_factory: AppFactoryFixture):
    app = app_factory(config_path="ftp")

    app.set_job_board_enabled(board_name="ftp", enabled=False)
    assert app.get_job_config().boards["ftp"].is_enabled is False
    app.set_job_board_enabled(board_name="ftp", enabled=True)
    assert app.get_job_config().boards["ftp"].is_enabled is True

    app.set_job_board_placement_enabled(board_name="ftp", placement_reference="D2", enabled=False)
    assert app.get_job_config().boards["ftp"].placements["D2"].is_enabled is False
    app.set_job_board_placement_enabled(board_name="ftp", placement_reference="D2", enabled=True)
    assert app.get_job_config().boards["ftp"].placements["D2"].is_enabled is True

    app.set_feeders_config_feeder_enabled(feeder_name="photon:1", enabled=False)
    assert app.get_feeders_config().feeders["photon:1"].is_enabled is False
    app.set_feeders_config_feeder_enabled(feeder_name="photon:1", enabled=True)
    assert app.get_feeders_config().feeders["photon:1"].is_enabled is True

    app.set_feeders_config_feeder_part(feeder_name="photon:1", part_name="part1")
    assert app.get_feeders_config().feeders["photon:1"].part_name == "part1"
    app.set_feeders_config_feeder_pick_xyz(feeder_name="photon:1", pick_xyz=(42, 43, 44))
    assert app.get_feeders_config().feeders["photon:1"].pick_xyz == (42, 43, 44)


def test_preflight_homing(app_factory: AppFactoryFixture, lumen_factory: LumenFactoryFixture):
    app = app_factory(config_path="empty")
    pnp = lumen_factory.pnp

    assert pnp.is_homed() is False
    assert pnp.is_xy_calibrated() is False

    app.start_preflight_workflow()

    assert_preflight_prompt(app, preflight_prompts.ask_physical_home, ("continue", ...))

    app.answer_preflight_workflow_prompt("continue")

    assert pnp.is_homed() is True, "should have mechanically homed"
    assert pnp.is_xy_calibrated() is True, "should have visually homed"

    assert (image := app.get_visual_home_image()) is not None, "should have grabbed an image of the datum board"
    image.timeline.save_chart("visual-home.png")

    app.answer_preflight_workflow_prompt("cancel")

    # Restart the preflight workflow. Now that the machine is homed, it shouldn't require it to be done again.
    app.start_preflight_workflow()

    assert_preflight_prompt(app, preflight_prompts.ask_visual_home, ("yes", "skip", ...))


def test_preflight_nozzle_offset_calibration(app_factory: AppFactoryFixture, lumen_factory: LumenFactoryFixture):
    app = app_factory(config_path="empty")
    pnp = lumen_factory.pnp

    pnp.set_homed()
    pnp.set_xy_calibrated()

    original_left_offset, original_right_offset = (
        pnp.settings.nozzles["left"].offset,
        pnp.settings.nozzles["right"].offset,
    )
    pnp.settings.nozzles["left"].offset += Vec2(0.5, -0.5)
    pnp.settings.nozzles["right"].offset += Vec2(0.5, -0.5)

    app.start_preflight_workflow()

    # skip visual home
    assert_preflight_prompt(app, preflight_prompts.ask_visual_home)
    app.answer_preflight_workflow_prompt("skip")

    assert_preflight_prompt(app, preflight_prompts.ask_check_nozzle_offsets, ("yes", "skip", ...))
    app.answer_preflight_workflow_prompt("yes")

    assert_preflight_prompt(app, preflight_prompts.confirm_nozzle_offset, ("yes", "retry", ...), dict(nozzle="left"))

    assert pnp.settings.nozzles["left"].offset.is_close(original_left_offset, 1e-3), (
        "should have calibrated left nozzle offset back to the true offset"
    )
    left_image = app.get_nozzle_offset_calibration_image()
    assert left_image is not None, "should have grabbed an image of the left nozzle"
    left_image.timeline.save_chart("left.png")

    app.answer_preflight_workflow_prompt("yes")
    assert_preflight_prompt(app, preflight_prompts.confirm_nozzle_offset, ("yes", "retry", ...), dict(nozzle="right"))

    assert pnp.settings.nozzles["right"].offset.is_close(original_right_offset, 1e-3), (
        "should have calibrated right nozzle offset back to the true offset"
    )
    right_image = app.get_nozzle_offset_calibration_image()
    assert right_image is not None, "should have grabbed an image of the right nozzle"
    right_image.timeline.save_chart("right.png")


def test_preflight_check_feeders(app_factory: AppFactoryFixture):
    app = app_factory(config_path="preflight-feeders")
    pnp = app_factory.pnp
    sim_photon = app_factory.sim_photon
    pnp.set_homed()
    pnp.set_xy_calibrated()

    sim_photon.set_all_feeders_present(present=False)

    app.start_preflight_workflow()

    # skip visual home and nozzle offsets
    assert_preflight_prompt(app, preflight_prompts.ask_visual_home)
    app.answer_preflight_workflow_prompt("skip")
    assert_preflight_prompt(app, preflight_prompts.ask_check_nozzle_offsets)
    app.answer_preflight_workflow_prompt("skip")

    # Should immediately go to checking photon:1, as it's enabled but not present.
    assert_preflight_prompt(app, preflight_prompts.ask_feeder_not_present, ("retry", ...), dict(feeder_name="photon:1"))

    # Add photon:1 to the simulator. It should now be present, so it should advance to checking the pick xyz
    sim_photon.feeders[1].present = True
    app.answer_preflight_workflow_prompt("retry")
    assert_preflight_prompt(
        app, preflight_prompts.ask_check_feeder_location, ("yes", "skip", ...), dict(feeder_name="photon:1")
    )
    app.answer_preflight_workflow_prompt("yes")
    assert_preflight_prompt(
        app, preflight_prompts.confirm_feeder_location, ("continue", ...), dict(feeder_name="photon:1")
    )

    # Should have moved to the pick location for photon:1
    pick_xyz = app.get_feeders_config().feeders["photon:1"].pick_xyz
    assert pick_xyz is not None, "should have a pick location for photon:1"
    assert pnp.nozzle_position("left") == Vec3(pick_xyz)

    # Jog the position slightly, save it, and re-check.
    app.jog_nozzle("left", (1, 2, 3))
    jogged_xyz = app.get_nozzle_position("left")

    pick_xyz = app.get_feeders_config().feeders["photon:1"].pick_xyz
    assert pick_xyz is not None, "should have a pick location for photon:1"
    assert jogged_xyz != Vec3(pick_xyz), "should have moved the nozzle away from the pick location"

    app.answer_preflight_workflow_prompt("continue")

    pick_xyz = app.get_feeders_config().feeders["photon:1"].pick_xyz
    assert pick_xyz is not None, "should have a pick location for photon:1"
    assert Vec3(pick_xyz) == jogged_xyz, "the feeder pick location should have been updated"

    # It should now be checking the second feeder.
    assert_preflight_prompt(app, preflight_prompts.ask_feeder_not_present, ("retry", ...), dict(feeder_name="photon:2"))

    # Add photon:2 to the simulator. Since there's no pick location set, it should proceed past the "check location"
    # prompt to the "set location" prompt.
    sim_photon.feeders[2].present = True
    app.answer_preflight_workflow_prompt("retry")
    assert_preflight_prompt(
        app, preflight_prompts.confirm_feeder_location, ("continue", ...), dict(feeder_name="photon:2")
    )

    app.jog_nozzle("left", (3, 2, 1))
    jogged_xyz = app.get_nozzle_position("left")
    app.answer_preflight_workflow_prompt("continue")

    pick_xyz = app.get_feeders_config().feeders["photon:2"].pick_xyz
    assert pick_xyz is not None, "should have a pick location for photon:2"
    assert Vec3(pick_xyz) == jogged_xyz, "the feeder pick location should have been updated"

    # The third feeder in the config is disabled, so it should skip it. For this set of configuration, there's no boards
    # so it'll skip to the end.
    assert app.get_preflight_workflow_prompt() is None, "should have completed the preflight workflow"


def test_preflight_check_board_poses(app_factory: AppFactoryFixture):
    app = app_factory(config_path="preflight-boards")
    pnp = app_factory.pnp
    sim_lumen = app_factory.sim_lumen
    pnp.set_homed()
    pnp.set_xy_calibrated()

    # Add the board to the simulator.
    sim_lumen.add_board("ftp", position=(300, 200), rotation=0)

    app.start_preflight_workflow()

    # skip visual home, nozzle offsets, and feeders.
    assert_preflight_prompt(app, preflight_prompts.ask_visual_home)
    app.answer_preflight_workflow_prompt("skip")
    assert_preflight_prompt(app, preflight_prompts.ask_check_nozzle_offsets)
    app.answer_preflight_workflow_prompt("skip")
    assert_preflight_prompt(app, preflight_prompts.ask_check_feeders)
    app.answer_preflight_workflow_prompt("skip")

    # Should now be checking the board pose for the first board (ftp).
    assert_preflight_prompt(app, preflight_prompts.ask_check_boards, ("yes", "skip", ...), dict(board_name="ftp"))
    app.answer_preflight_workflow_prompt("yes")

    # Should now be confirming the fiducial locations.
    for n in range(1, 4):
        fiducial_name = f"FID{n}"
        assert_preflight_prompt(
            app,
            preflight_prompts.confirm_fiducial_location,
            ("yes", "retry", ...),
            dict(board_name="ftp", fiducial_name=fiducial_name),
        )

        fid_image = app.get_fiducial_image()
        assert fid_image is not None, f"should have grabbed an image of {fiducial_name}"
        fid_image.timeline.save_chart(f"{fiducial_name}.png")

        app.answer_preflight_workflow_prompt("yes")

    assert app.get_preflight_workflow_prompt() is None, "should have completed the preflight workflow"

    pose = app.get_measured_board_pose("ftp")
    assert pose is not None
    assert pose.world_position.is_close(Vec2(300, 200), 1e-3), (
        "should have set the board position close to the simulated board position"
    )
    assert pose.world_rotation.degrees == pytest.approx(0, 1e-1, 1e-1), (
        "should have set the board rotation close to the simulated board rotation"
    )


flight_progress = flight_workflow.ProgressMessage


def assert_flight_progress(
    app: DogfoodApp,
    match_message: str,
    **match_context: str | EllipsisType,
):
    __tracebackhide__ = True
    return flight_workflow.assert_progress(
        app.get_flight_workflow_progress(),
        match_message=match_message,
        match_context=match_context,
    )


def test_flight_workflow_single_placement(app_factory: AppFactoryFixture):
    config_path = resources.path("configs/ftp")
    flight_sim = FlightSimulation.create_from_tomldata(
        simulator=app_factory.simulator, tomldata=resources.read_toml(config_path / "simulation.toml")
    )
    app = app_factory(config_path=config_path)
    pnp = app_factory.pnp
    pnp.set_homed()
    pnp.set_xy_calibrated()

    # Setup the simulator for testing the full job. This adds the board and feeders to the simulator among other things.
    # The simulator config file sets up the board and feeder positions to match the rough positions in the job config,
    # so we can skip the preflight workflow.
    flight_sim.setup_simulator()

    app.start_preflight_workflow()
    app.skip_preflight_workflow()

    app.start_flight_workflow()
    app.advance_flight_workflow()
    assert_flight_progress(app, flight_progress.on_board, board_name="ftp")
    app.advance_flight_workflow()
    assert_flight_progress(app, flight_progress.on_placement, board_name="ftp", placement_reference="D1")
    app.advance_flight_workflow()
    assert_flight_progress(
        app,
        flight_progress.feeding_part,
        board_name="ftp",
        placement_reference="D1",
        part_name="LED_1",
        nozzle="left",
    )
    app.advance_flight_workflow()
    assert_flight_progress(
        app,
        flight_progress.picking_part,
        board_name="ftp",
        placement_reference="D1",
        part_name="LED_1",
        nozzle="left",
        pick_xyz=...,
    )
    app.advance_flight_workflow()
    assert_flight_progress(
        app,
        flight_progress.visually_aligning_part,
        board_name="ftp",
        placement_reference="D1",
        part_name="LED_1",
        nozzle="left",
    )
    app.advance_flight_workflow()
    assert_flight_progress(
        app,
        flight_progress.placing_part,
        board_name="ftp",
        placement_reference="D1",
        part_name="LED_1",
        nozzle="left",
    )

    # Continuing now will go to the next part.
    app.advance_flight_workflow()
    assert_flight_progress(app, flight_progress.on_placement, board_name="ftp", placement_reference="D2")

    # Check simulator state and make sure a part was grabbed and placed.

    board_config = app.get_job_config().boards["ftp"]
    parts_and_poses = [
        ("LED_1", board_config.placements["D1"].pose()),
    ]

    result = flight_sim.check_board_placements(
        "ftp",
        parts_and_poses,
    )

    result.assert_self()
    result.save_images()

    # Check the job report

    job_report = app.get_job_report()
    # should have: board start, placement start, feed, pick, align, place, placement finish
    assert len(job_report.timeline) == 7


@pytest.mark.parametrize("config_name", ["ftp", "ring-light"])
def test_flight_workflow_full_job(config_name: str, app_factory: AppFactoryFixture):
    config_path = resources.path(f"configs/{config_name}")
    flight_sim = FlightSimulation.create_from_tomldata(
        simulator=app_factory.simulator, tomldata=resources.read_toml(config_path / "simulation.toml")
    )
    app = app_factory(config_path=config_path)
    pnp = app_factory.pnp
    pnp.set_homed()
    pnp.set_xy_calibrated()

    # Setup the simulator for testing the full job. This adds the board and feeders to the simulator among other things.
    # The simulator config file sets up the board and feeder positions to match the rough positions in the job config,
    # so we can skip the preflight workflow.
    flight_sim.setup_simulator()

    app.start_preflight_workflow()
    app.skip_preflight_workflow()

    app.start_flight_workflow()
    app.advance_flight_workflow()
    assert_flight_progress(app, flight_progress.on_board, board_name=config_name)

    # Continue the job all the way until the end.
    while True:
        status = app.advance_flight_workflow()
        assert status is not None
        if status.message == flight_progress.done:
            break

    # Check placements.

    board_config = app.get_job_config().boards[config_name]
    parts_and_placements = [
        (p.part, p.pose()) for p in board_config.placeable_placements().values() if p.part is not None
    ]

    result = flight_sim.check_board_placements(
        config_name,
        parts_and_placements,
    )

    result.save_images()
    result.assert_self()
