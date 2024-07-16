# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import time
from typing import Any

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
        self.threads = []

    def register_subsystem(self, key, service):
        self.registry.register_value(key, service)

    def register_rpc(self, rpc):
        self.rpcs.append(rpc)

    def register_thread(self, thread):
        self.threads.append(thread)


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

    subsystems: list[Any]

    def __init__(self):
        super().__init__()
        self.subsystems = []
        self.subsystem_context = SubsystemContext(REGISTRY)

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

        self.subsystems = []
        for mod in _SUBSYSTEMS:
            self.subsystems.append(mod.setup_subsystem(self.subsystem_context))

        # TODO: It might make sense to make this an event instead
        rpc_ss = REGISTRY.get(glimmer.services.rpc.subsystem.RPCServerSubsystem)
        rpc_ss.register(*self.subsystem_context.rpcs)

    def start(self):
        log.info("starting all subsystems...")
        _ = self.subsystem_context.on_start.send(self.subsystem_context)

    def run(self):
        log.success("ready!")

        while True:
            # TODO: It might be worth considering a few alternatives here:
            # - Create a new event (on_status/on_check/whatever) and allow subsystems to communicate errors that way
            # - Create a new thread subsystem that watches critical threads for errors and triggers an event or something
            # - Since all of these use Glimmer's BaseThread, we could piggyback on that, however, it might not make
            #   sense to bail for *every* thread that throws an exception.
            for thread in self.subsystem_context.threads:
                if thread.promise.error:
                    thread.promise.result()

            time.sleep(5)

    def stop(self):
        log.info("stopping all subsystems...")

        _ = self.subsystem_context.on_stop.send(self.subsystem_context)

        log.success("all subsystems shutdown successfully")
