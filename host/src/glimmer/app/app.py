# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import time

from loglady.threading import thread_emoji

import glimmer.subsystems.machineio
import glimmer.subsystems.motion
import glimmer.subsystems.photon
import glimmer.subsystems.project
import glimmer.subsystems.rpc
import glimmer.subsystems.settings
from glimmer.common import logging
from glimmer.common.fura import Fura, create_threaded_service
from glimmer.common.system_info import system_info
from glimmer.common.threading.base import active_threads

log = logging.bind(prefix="app")


class App:
    """The top-level application class for Glimmer.

    This is the main task overseeing *all* of Glimmer's various subsystems. App
    is responsible for:
    - Configuring any application-wide settings, such as logging and data persistence
    - Starting the RPC server
    - Starting all other subsystems, including motion, vision, and persistence
    - Managing all background threads
    """

    def __init__(self):
        super().__init__()
        self.fura = Fura()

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

        glimmer.subsystems.rpc.setup_subsystem(self.fura)

        # TODO: MachineIO, Motion, and Photon all share a single context. Idk if this is where I want to leave it, but
        # it does make using gcodeio/i2cio/etc. directly a bit easier from within motion-related stuff.
        machine_context = create_threaded_service(self.fura, "machine")
        machineio = glimmer.subsystems.machineio.setup_subsystem(machine_context)
        glimmer.subsystems.motion.setup_subsystem(machine_context, machineio)
        glimmer.subsystems.photon.setup_subsystem(machine_context, machineio)

        # TODO: Project and settings share a single context, this might be where I want to keep it but I'm not sure yet.
        persistence_context = create_threaded_service(self.fura, "persistence")
        glimmer.subsystems.project.setup_subsystem(persistence_context)
        glimmer.subsystems.settings.setup_subsystem(persistence_context)

    def start(self):
        log.info("starting all subsystems...")
        self.fura.start()
        self.fura.fire_event("on_start")
        self.fura.fire_event("on_started")

        log.debug("subsystem threads:")
        for thread in active_threads().values():
            emoji = thread_emoji(thread.id)
            log.debug(f"{emoji} - {thread.name} - {thread.id}")

    def run(self):
        log.success("ready!")

        while True:
            if err := self.fura.check_for_errors():
                raise err

            time.sleep(3)

    def stop(self):
        log.info("stopping all subsystems...")

        self.fura.fire_event("on_stop")
        self.fura.stop()

        log.success("all subsystems shutdown successfully")
