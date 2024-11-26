# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import code
import contextlib
import time

from loglady.threading import thread_emoji

import glimmer.subsystems.project
import glimmer.subsystems.settings
from glimmer.common import logging
from glimmer.common.fura import Fura, create_thread_worker
from glimmer.common.fura.async_worker import create_async_worker
from glimmer.common.system_info import system_info
from glimmer.common.threading.base import active_threads

from . import cameraio_worker, machineio_worker, pnp_worker, rpc_worker

log = logging.bind(prefix="app")
_enabled_workers = {"persistence", "cameraio", "machineio", "rpc"}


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

        # NOTE: Project and settings share a single worker, and therefore a single thread.
        # This isn't as strictly necessary as the machine worker, but it does make sense that everything
        # that touches disk I/O lives together.
        if "persistence" in _enabled_workers:
            persistence_worker = create_thread_worker(self.fura, "persistence")
            # glimmer.subsystems.project.setup_subsystem(persistence_worker)
            glimmer.subsystems.settings.setup_subsystem(persistence_worker)

        # CameraIO runs in its own worker, as it manages long-running, I/O blocking tasks.
        if "cameraio" in _enabled_workers:
            cameraio_context = create_async_worker(self.fura, "cameraio")
            cameraio_worker.setup(cameraio_context)

        # NOTE: MachineIO, Motion, and Photon all share a single worker, and therefore a single thread.
        # While they could live in separate threads and communicate strictly though commands, sharing a single
        # thread makes using gcodeio/i2cio/etc. directly a bit easier.
        if "machineio" in _enabled_workers:
            machineio_context = create_thread_worker(self.fura, "machine")
            _, _, _, _, motion = machineio_worker.setup(machineio_context)

            # NOTE: Right now pnp shares the name worker as machineio. This is fine for the time being but if we want to
            # do fancier stuff we might need to separate them. Doing so would require implementing the IMotionController
            # interface over Fura.
            pnp_worker.setup(machineio_context, motion)

        # NOTE: The RPC worker needs the Fura instance so it can introspect available commands and tap into events
        # # to relay between the client and host.
        if "rpc" in _enabled_workers:
            rpc_context = create_async_worker(self.fura, "rpc")
            rpc_worker.setup(self.fura, rpc_context)

        # This is used for development purposes only. It enables an interactive REPL in the console. This is messy
        # since there's a lot of stuff going on in the background that logs to the console as well, but it's useful
        # for dropping in and debugging.
        if enable_repl:
            repl_worker = create_thread_worker(self.fura, "repl")
            repl_worker.listen("on_ready", lambda: self._start_repl(repl_worker))

        # Write any pending logs out immediately.
        logging.flush()

    def _start_repl(self, context):
        with contextlib.suppress(SystemExit):
            code.interact(local=dict(context=context, log=log))

    def start(self):
        log.info("starting all subsystems...")
        self.fura.start()
        log.debug("subsystem threads:")
        for thread in active_threads().values():
            emoji = thread_emoji(thread.id)
            log.debug(f"{emoji} - {thread.name} - {thread.id}")
        logging.flush()

        self.fura.fire_event("on_start")
        self.fura.fire_event("on_started")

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
