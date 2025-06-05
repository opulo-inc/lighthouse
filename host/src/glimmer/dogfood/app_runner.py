# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import time
from dataclasses import dataclass, field

from loglady import Logger
from loglady.threading import thread_emoji

from glimmer.common import logging
from glimmer.common.fura import Fura, create_thread_worker
from glimmer.common.fura.async_worker import create_async_worker
from glimmer.common.system_info import system_info
from glimmer.common.threading.base import active_threads

from . import activity_worker, cameraio_worker, rpc_worker
from .settings import load_settings


@dataclass
class AppRunner:
    fura: Fura = field(default_factory=lambda: Fura(), init=False)
    log: Logger = field(default_factory=lambda: logging.bind(prefix="app"), init=False, repr=False)

    def main(self):
        try:
            self._setup()
            self._start()
            self._run()

        except KeyboardInterrupt:
            logging.info("interrupted")

        except Exception:  # noqa: BLE001
            logging.exception("unexpected, unhandled error while running app")

        finally:
            try:
                self._stop()
            except Exception:  # noqa: BLE001
                logging.exception("unexpected, unhandled error while stopping app")
            else:
                logging.success("app stopped cleanly")
            logging.flush()

        logging.flush()

    def _setup(self, *, enable_repl=False):
        sysinfo = system_info()

        self.log.debug(
            "system information:",
            hostname=sysinfo.hostname,
            platform=sysinfo.platform,
            python=sysinfo.python_version,
            cpu_cores=sysinfo.cpu_cores,
            memory=sysinfo.memory,
        )

        settings = load_settings()

        self.log.info("hang tight, setting up workers...")

        # CameraIO
        cameraio_context = create_async_worker(self.fura, "cameraio")
        cameraio = cameraio_worker.setup(cameraio_context, settings=settings.cameraio)

        # Main activity worker, which currently includes the everything down to serial communication.
        activity_context = create_thread_worker(self.fura, "activity")
        activity_worker.setup(activity_context, settings=settings, cameraio=cameraio)

        # RPC
        rpc_context = create_async_worker(self.fura, "rpc")
        rpc_worker.setup(self.fura, rpc_context)

        # Write any pending logs out immediately.
        logging.flush()

    def _start(self):
        self.log.info("starting workers...")
        self.fura.start()
        self.log.debug("worker threads:")
        for thread in active_threads().values():
            emoji = thread_emoji(thread.id)
            self.log.debug(f"{emoji} - {thread.name} - {thread.id}")
        logging.flush()

        self.fura.fire_event("on_start")
        self.fura.fire_event("on_started")

    def _run(self):
        self.log.success("ready!")
        self.fura.fire_event("on_ready")

        while True:
            if err := self.fura.check_for_errors():
                raise err

            time.sleep(3)

    def _stop(self):
        self.log.info("stopping all workers...")

        self.fura.fire_event("on_stop")
        self.fura.stop()

        self.log.success("all workers shutdown successfully")
