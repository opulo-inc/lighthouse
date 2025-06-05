# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass

from glimmer.cameraio.cameraio import ICameraIO
from glimmer.common.fura import IWorkerContext
from glimmer.dogfood.dogfood_activity import DogfoodActivity
from glimmer.machineio import IMachineIO, LumenMachineIO
from glimmer.pnp import PickAndPlace

from .externals import ILumen
from .settings import Settings


def setup(worker: IWorkerContext, settings: Settings, cameraio: ICameraIO):
    # MachineIO is gcodeio, rs485io, i2cio, photonio, motion, and for now, pnp
    machineio = LumenMachineIO(settings=settings.machineio)
    pnp = PickAndPlace(
        motion=machineio.motion(),
        cameraio=cameraio,
        settings=settings.pnp,
    )
    lumen = Lumen(machineio=machineio, cameraio=cameraio, pnp=pnp)
    activity = DogfoodActivity(lumen=lumen)

    worker.call_soon(machineio.startup)
    worker.listen("on_stop", machineio.shutdown)
    worker.listen("on_stop", activity.shutdown)

    worker.register_command("dogfood.get_job_config", activity.get_job_config)
    worker.register_command("dogfood.get_job_report", activity.get_job_report)
    worker.register_command("dogfood.get_feeders_config", activity.get_feeders_config)
    worker.register_command("dogfood.get_board_pose", activity.get_board_pose)
    worker.register_command("dogfood.get_measured_board_pose", activity.get_measured_board_pose)
    worker.register_command("dogfood.set_job_board_enabled", activity.set_job_board_enabled)
    worker.register_command("dogfood.set_job_board_placement_enabled", activity.set_job_board_placement_enabled)
    worker.register_command("dogfood.set_feeders_config_feeder_enabled", activity.set_feeders_config_feeder_enabled)
    worker.register_command("dogfood.set_feeders_config_feeder_part", activity.set_feeders_config_feeder_part)
    worker.register_command("dogfood.set_feeders_config_feeder_pick_xyz", activity.set_feeders_config_feeder_pick_xyz)
    worker.register_command("dogfood.start_preflight_workflow", activity.start_preflight_workflow)
    worker.register_command("dogfood.get_preflight_workflow_prompt", activity.get_preflight_workflow_prompt)
    worker.register_command("dogfood.answer_preflight_workflow_prompt", activity.answer_preflight_workflow_prompt)
    worker.register_command("dogfood.skip_preflight_workflow", activity.skip_preflight_workflow)
    worker.register_command("dogfood.get_visual_home_image", activity.get_visual_home_image)
    worker.register_command("dogfood.get_nozzle_offset_calibration_image", activity.get_nozzle_offset_calibration_image)
    worker.register_command("dogfood.get_fiducial_image", activity.get_fiducial_image)
    worker.register_command("dogfood.get_head_position", activity.get_head_position)
    worker.register_command("dogfood.jog_head", activity.jog_head)
    worker.register_command("dogfood.get_nozzle_position", activity.get_nozzle_position)
    worker.register_command("dogfood.jog_nozzle", activity.jog_nozzle)
    worker.register_command("dogfood.jog_feeder", activity.jog_feeder)
    worker.register_command("dogfood.start_flight_workflow", activity.start_flight_workflow)
    worker.register_command("dogfood.advance_flight_workflow", activity.advance_flight_workflow)
    worker.register_command("dogfood.cancel_flight_workflow", activity.cancel_flight_workflow)
    worker.register_command("dogfood.get_flight_workflow_progress", activity.get_flight_workflow_progress)

    return machineio


@dataclass
class Lumen(ILumen):
    machineio: IMachineIO
    cameraio: ICameraIO
    pnp: PickAndPlace
