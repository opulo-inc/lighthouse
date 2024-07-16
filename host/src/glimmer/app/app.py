# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import time

from blinker import Signal

import glimmer.project.subsystem
import glimmer.services.dispatcher
import glimmer.services.gcodeio.service
import glimmer.services.machine.subsystem
import glimmer.services.photon.subsystem
import glimmer.services.rpc.subsystem
import glimmer.services.settings.subsystem
from glimmer.app.registry import REGISTRY
from glimmer.common import logging
from glimmer.common.subsystem import AbstractSubsystem
from glimmer.common.system_info import system_info

_SUBSYSTEMS = [
    glimmer.services.dispatcher,
    glimmer.services.settings.subsystem,
    glimmer.services.rpc.subsystem,
    glimmer.services.gcodeio.service,
    glimmer.services.machine.subsystem,
    glimmer.services.photon.subsystem,
    glimmer.project.subsystem,
]

log = logging.bind(prefix="app")


class SubsystemContext:
    def __init__(self, registry) -> None:
        super().__init__()
        self.registry = registry
        self.on_start = Signal()
        self.on_stop = Signal()
        self.rpcs = []

    def register_subsystem(self, key, service):
        self.registry.register_value(key, service)

    def register_rpc(self, rpc):
        self.rpcs.append(rpc)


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

    subsystems: list[AbstractSubsystem]

    def __init__(self):
        super().__init__()
        self.subsystems = []

    def setup(self):
        sysinfo = system_info()

        log.debug(
            "system information:",
            hostname=sysinfo.hostname,
            platform=sysinfo.platform,
            python=sysinfo.python_version,
            cpu_cores=sysinfo.cpu_cores,
            memory=sysinfo.memory,
        )

        log.info("hang tight, setting up subsystems...")
        context = SubsystemContext(REGISTRY)

        self.subsystems = []
        for mod in _SUBSYSTEMS:
            self.subsystems.append(mod.setup_subsystem(context))

        for ss in self.subsystems:
            ss.setup()
            log.debug(f"{ss.name()} setup")

        rpc_ss = REGISTRY.get(glimmer.services.rpc.subsystem.RPCServerSubsystem)
        rpc_ss.register(*context.rpcs)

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
