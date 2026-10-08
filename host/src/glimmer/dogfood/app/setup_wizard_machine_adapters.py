# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.cameraio.cameraio import ICameraIO
from glimmer.cameraio.errors import CameraError
from glimmer.common.result import Err, Ok
from glimmer.dogfood.app import setup_wizard
from glimmer.dogfood.app.setup_wizard import camera_connection, machine_connection
from glimmer.machineio.gcodeio import GCodeIOError
from glimmer.machineio.machineio import IMachineIO
from glimmer.pnp import PickAndPlace

from . import check_machine_adapters as cma


def create_machine(machineio: IMachineIO, pnp: PickAndPlace) -> setup_wizard.Machine:
    return setup_wizard.Machine(
        machine_connection=MachineConnectionMachine(machineio=machineio),
        camera_connection=CameraConnectionMachine(cameraio=pnp.cameraio),
        mechanical_home=cma.MechanicalHomeMachine(pnp=pnp),
        visual_home=cma.VisualHomeMachine(pnp=pnp),
        primary_nozzle=cma.PrimaryNozzleMachine(pnp=pnp),
        bottom_camera=cma.BottomCameraMachine(pnp=pnp),
        secondary_nozzle=cma.SecondaryNozzleMachine(pnp=pnp),
    )


@dataclass
class MachineConnectionMachine(machine_connection.IMachine):
    machineio: IMachineIO

    @override
    def connection_status(self) -> machine_connection.ConnectionStatus:
        if not self.machineio.gcodeio().state().connected:
            return Err(GCodeIOError("Machine not connected"))

        try:
            return Ok(self.machineio.motion().read_firmware_info())
        except (GCodeIOError, TimeoutError) as err:
            return Err(err)

    @override
    def connect(self, port: str | None) -> machine_connection.ConnectionStatus:
        try:
            self.machineio.connect(port)
            return self.connection_status()
        except GCodeIOError as e:
            return Err(e)


@dataclass
class CameraConnectionMachine(camera_connection.IMachine):
    cameraio: ICameraIO

    @override
    def top_camera_status(self) -> camera_connection.ConnectionStatus:
        state = self.cameraio.state().top

        if state.is_streaming and state.stream_url:
            return Ok(state.stream_url)

        return Err(state.stream_error or CameraError("unknown error"))

    @override
    def bottom_camera_status(self) -> camera_connection.ConnectionStatus:
        state = self.cameraio.state().bottom

        if state.is_streaming and state.stream_url:
            return Ok(state.stream_url)

        return Err(state.stream_error or CameraError("unknown error"))

    @override
    def connect_top_camera(self, device: str | None = None) -> camera_connection.ConnectionStatus:
        self.cameraio.connect_camera("top", device)
        return self.top_camera_status()

    @override
    def connect_bottom_camera(self, device: str | None = None) -> camera_connection.ConnectionStatus:
        self.cameraio.connect_camera("bottom", device)
        return self.bottom_camera_status()
