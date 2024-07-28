# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import time

import glimmer.subsystems.machineio
import glimmer.subsystems.motion
import glimmer.subsystems.photon
import glimmer.subsystems.project
import glimmer.subsystems.rpc
import glimmer.subsystems.settings
from glimmer.common import logging
from glimmer.common.fura import Fura, create_threaded_service
from glimmer.common.system_info import system_info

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

        glimmer.subsystems.rpc.setup_subsystem(self.fura, create_threaded_service(self.fura, "rpc"))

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
        # TODO: Wait for completion?
        self.fura.fire_event("on_started")

    def run(self):
        log.success("ready!")

        while True:
            # TODO: It might be worth considering a few alternatives here:
            # - Create a new event (on_status/on_check/whatever) and allow subsystems to communicate errors that way
            # - Create a new thread subsystem that watches critical threads for errors and triggers an event or something
            # - Since all of these use Glimmer's BaseThread, we could piggyback on that, however, it might not make
            #   sense to bail for *every* thread that throws an exception.
            # for thread in self.subsystem_context.threads:
            #     if thread.promise.error:
            #         thread.promise.result()

            time.sleep(5)

    def stop(self):
        log.info("stopping all subsystems...")

        self.fura.fire_event("on_stop")
        self.fura.stop()
        # TODO: Wait for completion

        log.success("all subsystems shutdown successfully")
