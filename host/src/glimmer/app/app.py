# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import dataclasses
import time

from glimmer.app.registry import REGISTRY
from glimmer.common import logging
from glimmer.common.system_info import system_info
from glimmer.project.rpc import ProjectRPC
from glimmer.project.subsystem import ProjectSubsystem
from glimmer.services.dispatcher import DispatcherSubsystem
from glimmer.services.gcodeio import GCodeIOSubsystem
from glimmer.services.gcodeio.rpc import GCodeIORPC
from glimmer.services.machine.rpc import MachineRPC
from glimmer.services.machine.subsystem import MachineSubsystem
from glimmer.services.photon.rpc import PhotonRPC
from glimmer.services.photon.subsystem import PhotonSubsystem
from glimmer.services.rpc import RPCServerSubsystem
from glimmer.services.rpc.host import HostRPC
from glimmer.services.settings.rpc import SettingsRPC
from glimmer.services.settings.subsystem import SettingsSubsystem

log = logging.bind(prefix="app")


@dataclasses.dataclass
class Subsystems:
    dispatcher: DispatcherSubsystem
    gcodeio: GCodeIOSubsystem
    settings: SettingsSubsystem
    machine: MachineSubsystem
    photon: PhotonSubsystem
    project: ProjectSubsystem
    rpc: RPCServerSubsystem

    def __iter__(self):
        for f in dataclasses.fields(self):
            yield getattr(self, f.name)


class App:
    """The top-level application class for Glimmer.

    This is the main task overseeing *all* of Glimmer's various subsystems. App
    is responsible for:
    - Configuring any application-wide settings, such as logging and data persistence
    - Starting the RPC server
    - Starting the machine manager
    - Starting the machine vision manager
    - Managing all background threads
    """

    subsystems: Subsystems

    def __init__(self):
        super().__init__()

        dispatcher_ss = DispatcherSubsystem()
        REGISTRY.register_value(DispatcherSubsystem, dispatcher_ss)
        gcode_ss = GCodeIOSubsystem()
        REGISTRY.register_value(GCodeIOSubsystem, gcode_ss)

        machine = MachineSubsystem()

        self.subsystems = Subsystems(
            dispatcher=dispatcher_ss,
            gcodeio=gcode_ss,
            settings=SettingsSubsystem(),
            machine=machine,
            photon=PhotonSubsystem(),
            project=ProjectSubsystem(),
            rpc=RPCServerSubsystem(),
        )

    def setup(self):
        log.info("hang tight, setting up subsystems...")

        sysinfo = system_info()

        log.debug(
            "system information:",
            hostname=sysinfo.hostname,
            platform=sysinfo.platform,
            python=sysinfo.python_version,
            cpu_cores=sysinfo.cpu_cores,
            memory=sysinfo.memory,
        )

        for ss in self.subsystems:
            ss.setup()
            log.debug(f"{ss.name()} setup")

        self.subsystems.rpc.register(
            HostRPC(),
            SettingsRPC(subsystem=self.subsystems.settings),
            GCodeIORPC(subsystem=self.subsystems.gcodeio),
            MachineRPC(machine=self.subsystems.machine),
            PhotonRPC(subsystem=self.subsystems.photon),
            ProjectRPC(project_subsys=self.subsystems.project),
        )

    def start(self):
        log.info("starting all subsystems...")

        for ss in self.subsystems:
            ss.start()
            log.debug(f"{ss.name()} started")

        log.success("glimmer is ready!")

    def run(self):
        while True:
            for ss in self.subsystems:
                if ss.stopped and ss.error:
                    raise ss.error

            time.sleep(5)

    def stop(self):
        log.info("stopping all subsystems...")

        for ss in self.subsystems:
            ss.stop()
            log.debug(f"{ss.name()} stopped")

        log.success("all subsystems shutdown successfully")
