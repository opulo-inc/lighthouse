# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.machineio import MachineIOStub, MarlinI2CIO, MarlinRS485IO
from glimmer.machineio.gcodeio import IGCodeIO
from glimmer.machineio.lumen_motion_controller import LumenMotionController
from glimmer.photonio import PhotonIO
from glimmer.simulator.simulator import Simulator


@dataclass(kw_only=True)
class MachineIOShell(MachineIOStub):
    simulator: Simulator

    @classmethod
    def create_from_simulator_gcodeio(cls, simulator: Simulator, gcodeio: IGCodeIO) -> MachineIOShell:
        """Create a MachineIOShell from a simulator GCodeIO instance."""
        i2cio = MarlinI2CIO(gcodeio)
        rs485io = MarlinRS485IO(gcodeio)
        photonio = PhotonIO(rs485io)
        motion = LumenMotionController(gcodeio=gcodeio, i2cio=i2cio)

        return MachineIOShell(
            simulator=simulator,
            gcodeio_=gcodeio,
            i2cio_=i2cio,
            rs485io_=rs485io,
            photonio_=photonio,
            motion_=motion,
        )
