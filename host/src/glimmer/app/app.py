# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import code
import contextlib
import time

from loglady.threading import thread_emoji

import glimmer.subsystems.cameraio
import glimmer.subsystems.machineio
import glimmer.subsystems.motion
import glimmer.subsystems.photon
import glimmer.subsystems.pnp
import glimmer.subsystems.project
import glimmer.subsystems.rpc
import glimmer.subsystems.settings
from glimmer.common import logging
from glimmer.common.fura import Fura, create_threaded_service
from glimmer.common.fura.asyncio import create_asyncio_service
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

    def setup(self, *, enable_repl=False):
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

        # NOTE: MachineIO, Motion, and Photon all share a single context ("machine)", and therefore a single thread.
        # While they could live in separate threads and communicate strictly though commands, sharing a single
        # thread makes using gcodeio/i2cio/etc. directly a bit easier.
        machine_context = create_threaded_service(self.fura, "machine")
        machineio = glimmer.subsystems.machineio.setup_subsystem(machine_context)
        glimmer.subsystems.motion.setup_subsystem(machine_context, machineio)
        glimmer.subsystems.photon.setup_subsystem(machine_context, machineio)

        # NOTE: Project and settings share a single context ("persistence"), and therefore a single thread.
        # This isn't as strictly necessary as the "machine" context, but it does make sense that everything
        # that touches disk I/O lives together.
        persistence_context = create_threaded_service(self.fura, "persistence")
        glimmer.subsystems.project.setup_subsystem(persistence_context)
        glimmer.subsystems.settings.setup_subsystem(persistence_context)

        # Pick and Place service
        pnp_context = create_threaded_service(self.fura, "pnp")
        glimmer.subsystems.pnp.setup_subsystem(pnp_context)

        # NOTE: The Camera and RPC services is currently the only ones that uses asyncio, since both use aiohttp.
        cameraio_context = create_asyncio_service(self.fura, "cameraio")
        glimmer.subsystems.cameraio.setup_subsystem(cameraio_context)

        # NOTE: The RPC service also needs the Fura instance so it can introspect available commands
        # and tap into events to relay between the client and host.
        rpc_context = create_asyncio_service(self.fura, "rpc")
        glimmer.subsystems.rpc.setup_subsystem(self.fura, rpc_context)

        # This is used for development purposes only. It enables an interactive REPL in the console. This is messy
        # since there's a lot of stuff going on in the background that logs to the console as well, but it's useful
        # for dropping in and debugging.
        if enable_repl:
            repl_context = create_threaded_service(self.fura, "repl")
            repl_context.listen("on_ready", lambda: self._start_repl(repl_context))

        # Write any pending logs out immediately.
        logging.flush()

    def _start_repl(self, context):
        with contextlib.suppress(SystemExit):
            code.interact(local=dict(context=context, log=log))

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
        self.fura.fire_event("on_ready")

        while True:
            if err := self.fura.check_for_errors():
                raise err

            time.sleep(3)

    def stop(self):
        log.info("stopping all subsystems...")

        self.fura.fire_event("on_stop")
        self.fura.stop()

        log.success("all subsystems shutdown successfully")
